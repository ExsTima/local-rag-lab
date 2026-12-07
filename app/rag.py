from pathlib import Path

import chromadb
from docx import Document
from openai import OpenAI

from app import config

COLLECTION_NAME = "docs_kb"


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    """Разбивает текст на фрагменты заданного размера с перекрытием overlap."""
    # Защита от бесконечного цикла: шаг (chunk_size - overlap) должен быть > 0
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")
    chunks: list[str] = []
    start = 0
    while start < len(text):
        chunks.append(text[start : start + chunk_size])
        # Перекрытие overlap сохраняет контекст на стыке соседних фрагментов
        start += chunk_size - overlap
    return chunks


def load_document(path: Path) -> str | None:
    """Читает текст из .docx, .txt или .md файла; для остальных расширений возвращает None."""
    suffix = path.suffix.lower()
    if suffix == ".docx":
        doc = Document(path)
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    if suffix in (".txt", ".md"):
        return path.read_text(encoding="utf-8")
    return None


def index_docs(docs_dir: str | Path | None = None) -> int:
    """Index new .docx/.txt/.md files from docs_dir into ChromaDB. Returns added chunks count."""
    target_dir = Path(docs_dir or config.DOCS_DIR)
    if not target_dir.exists():
        return 0

    chroma = chromadb.PersistentClient(path=config.CHROMA_PATH)
    collection = chroma.get_or_create_collection(name=COLLECTION_NAME)
    existing_meta = collection.get(include=["metadatas"])["metadatas"] or []
    # Идемпотентность: пропускаем уже проиндексированные файлы, чтобы не плодить дубли
    indexed_sources = {m["source"] for m in existing_meta if m and "source" in m}

    ids, documents, metadatas = [], [], []
    for file_path in sorted(target_dir.iterdir()):
        if not file_path.is_file() or file_path.name in indexed_sources:
            continue
        text = load_document(file_path)
        if not text:
            continue
        for i, chunk in enumerate(chunk_text(text)):
            ids.append(f"{file_path.name}__chunk_{i}")
            documents.append(chunk)
            metadatas.append({"source": file_path.name, "chunk": i})

    if documents:
        collection.add(ids=ids, documents=documents, metadatas=metadatas)
    return len(documents)


def run_rag(question: str) -> tuple[str, list[str]]:
    """Находит 3 релевантных фрагмента в ChromaDB и запрашивает ответ у LLM."""
    chroma = chromadb.PersistentClient(path=config.CHROMA_PATH)
    collection = chroma.get_or_create_collection(name=COLLECTION_NAME)
    results = collection.query(query_texts=[question], n_results=3)

    chunks = results["documents"][0] if results["documents"] else []
    if not chunks:
        return "В документах нет информации.", []

    sources = sorted({m["source"] for m in results["metadatas"][0]})
    context = "\n---\n".join(chunks)
    prompt = (
        "Ответь на вопрос, опираясь ТОЛЬКО на <context>. "
        "Если ответа нет, скажи: 'В документах нет информации'.\n\n"
        f"<context>\n{context}\n</context>\n\nВопрос: {question}"
    )

    # base_url направляет стандартный OpenAI-клиент на локальный LM Studio из .env
    llm = OpenAI(base_url=config.LLM_BASE_URL, api_key=config.LLM_API_KEY)
    resp = llm.chat.completions.create(
        model=config.LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
        # temperature=0.0 минимизирует фантазии модели при ответе по документам
        temperature=0.0,
    )
    return resp.choices[0].message.content or "", sources
