

import os

from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DOCUMENT_PATH = os.path.join(
    BASE_DIR, "documents", "hospital_info.txt"
)

DB_PATH = os.path.join(BASE_DIR, "chroma_db")

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)


def create_knowledge_base():

    loader = TextLoader(
        DOCUMENT_PATH,
        encoding="utf-8"
    )

    documents = loader.load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )

    chunks = splitter.split_documents(documents)

    vector_db = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=DB_PATH
    )

    print("Hospital knowledge base created!")

    return vector_db


def search_hospital_info(question):

    vector_db = Chroma(
        persist_directory=DB_PATH,
        embedding_function=embeddings
    )

    results = vector_db.similarity_search(
        question,
        k=3
    )

    context = "\n\n".join(
        doc.page_content for doc in results
    )

    return context


if __name__ == "__main__":
    create_knowledge_base()
