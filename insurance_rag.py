
import os
import glob

from langchain_community.document_loaders import PyPDFLoader
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

PDF_FOLDER = os.path.join(BASE_DIR, "insurance_documents")
TEXT_FILE = os.path.join(
    BASE_DIR, "Documents", "hospital_insurence.txt"
)
DB_FOLDER = os.path.join(BASE_DIR, "insurance_chroma_db")

COLLECTION_NAME = "hospital_insurance"

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)


def build_insurance_database():
    documents = []

    pdf_files = glob.glob(
        os.path.join(PDF_FOLDER, "*.pdf")
    )

    if os.path.isfile(TEXT_FILE):
        text_documents = TextLoader(
            TEXT_FILE,
            encoding="utf-8"
        ).load()
        for document in text_documents:
            document.metadata["source"] = TEXT_FILE
            document.metadata["page"] = 0
        documents.extend(text_documents)
        print(
            f"Loaded {os.path.basename(TEXT_FILE)}: "
            f"{len(text_documents)} text document"
        )

    if not pdf_files and not documents:
        raise FileNotFoundError(
            "No insurance text or PDF knowledge found."
        )

    for pdf_path in pdf_files:
        loader = PyPDFLoader(pdf_path)
        pages = loader.load()

        documents.extend(pages)

        print(
            f"Loaded {os.path.basename(pdf_path)}: "
            f"{len(pages)} pages"
        )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=150
    )

    chunks = splitter.split_documents(documents)

    # Rebuild only this insurance collection.
    import chromadb

    client = chromadb.PersistentClient(path=DB_FOLDER)

    try:
        client.delete_collection(COLLECTION_NAME)
    except (ValueError, chromadb.errors.NotFoundError):
        pass

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=DB_FOLDER,
        collection_name=COLLECTION_NAME
    )

    print("Insurance database created!")
    print("Total chunks:", len(chunks))

    return vectorstore


def search_insurance_info(question: str):
    """Return relevant insurance text or PDF information."""

    vectorstore = Chroma(
        persist_directory=DB_FOLDER,
        embedding_function=embeddings,
        collection_name=COLLECTION_NAME
    )
    documents = vectorstore.similarity_search(question, k=5)

    if not documents:
        return "No relevant insurance information found."

    results = []

    for doc in documents:
        source = os.path.basename(
            doc.metadata.get("source", "Unknown PDF")
        )

        page = doc.metadata.get("page", 0) + 1

        results.append(
            f"Source: {source}, page {page}\n"
            f"{doc.page_content}"
        )

    return "\n\n---\n\n".join(results)


if __name__ == "__main__":
    build_insurance_database()
