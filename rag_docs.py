from pathlib import Path
import chromadb
from docx import Document
from openai import OpenAI


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks


def load_docx(path: Path) -> str:
    doc = Document(path)
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


# 1. Инициализируем ChromaDB
chroma = chromadb.PersistentClient(path="./chroma_db")
collection = chroma.get_or_create_collection(name="docs_kb")

# 2. Индексируем только новые файлы из папки docs/
docs_dir = Path("./docs")
existing_meta = collection.get(include=["metadatas"])["metadatas"]
indexed_sources = {m["source"] for m in existing_meta if m and "source" in m}

ids, documents, metadatas = [], [], []
for file_path in docs_dir.iterdir():
    if file_path.name in indexed_sources:
        continue
    if file_path.suffix.lower() == ".docx":
        text = load_docx(file_path)
    elif file_path.suffix.lower() in (".txt", ".md"):
        text = file_path.read_text(encoding="utf-8")
    else:
        continue

    for i, chunk in enumerate(chunk_text(text)):
        ids.append(f"{file_path.name}__chunk_{i}")
        documents.append(chunk)
        metadatas.append({"source": file_path.name, "chunk": i})

if documents:
    collection.add(ids=ids, documents=documents, metadatas=metadatas)
    print(f"Доиндексировано новых чанков: {len(documents)}")
elif collection.count() == 0:
    print("В папке docs/ не найдено поддерживаемых файлов (.docx, .txt, .md).")
    raise SystemExit(1)

# 3. Запускаем цикл вопросов и ответов
client = OpenAI(base_url="http://localhost:1234/v1", api_key="lm-studio")
print("RAG-чат по папке docs/ запущен. Напиши 'exit' для выхода.\n")

while True:
    question = input("Вопрос: ").strip()
    if not question:
        continue
    if question.lower() in ("exit", "quit"):
        break

    results = collection.query(query_texts=[question], n_results=3)
    chunks = results["documents"][0]
    sources = {m["source"] for m in results["metadatas"][0]}
    context = "\n---\n".join(chunks)

    prompt = f"""Ответь на вопрос пользователя, опираясь ТОЛЬКО на текст внутри <context>.
Если ответа в контексте нет, так и скажи: "В документах нет информации".

<context>
{context}
</context>

Вопрос: {question}"""

    stream = client.chat.completions.create(
        model="local-model",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
        stream=True,
    )

    print("Gemma: ", end="", flush=True)
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            print(delta, end="", flush=True)
    print(f"\n[Источники: {', '.join(sources)}]\n")
