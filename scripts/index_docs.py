from app import config, rag


def main() -> None:
    """CLI-точка входа для индексации новых документов из папки docs в ChromaDB."""
    added = rag.index_docs()
    if added:
        print(f"Проиндексировано новых фрагментов: {added}")
    else:
        print(f"Новых файлов (.docx, .txt, .md) в папке '{config.DOCS_DIR}' не найдено.")


if __name__ == "__main__":
    main()
