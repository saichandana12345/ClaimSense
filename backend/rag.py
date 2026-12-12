
import os
from pathlib import Path

import chromadb
import requests

from backend.config import (
    POLICY_DIR,
    VECTOR_STORE_DIR,
    EMBEDDING_MODEL
)


OLLAMA_EMBED_URL = os.getenv(
    "OLLAMA_EMBED_URL",
    "http://localhost:11434/api/embed"
)

COLLECTION_NAME = "claimsense_policies"

client = chromadb.PersistentClient(
    path=str(VECTOR_STORE_DIR / "chroma_db")
)

collection = client.get_or_create_collection(
    name=COLLECTION_NAME
)


def get_embedding(text):

    response = requests.post(
        OLLAMA_EMBED_URL,
        json={
            "model": EMBEDDING_MODEL,
            "input": text
        },
        timeout=120
    )

    response.raise_for_status()

    result = response.json()

    embeddings = result.get("embeddings")

    if not embeddings:
        raise ValueError("Embedding was not returned by Ollama.")

    return embeddings[0]


def split_text(text, chunk_size=1000, overlap=150):

    chunks = []

    start = 0

    while start < len(text):
        end = start + chunk_size

        chunks.append(text[start:end])

        start += chunk_size - overlap

    return chunks


def index_policy_documents():

    if collection.count() > 0:
        return collection.count()

    policy_files = list(Path(POLICY_DIR).glob("*.txt"))

    if not policy_files:
        return 0

    ids = []
    documents = []
    metadatas = []
    embeddings = []

    for file_path in policy_files:

        content = file_path.read_text(encoding="utf-8")

        chunks = split_text(content)

        for index, chunk in enumerate(chunks):

            ids.append(f"{file_path.stem}_{index}")

            documents.append(chunk)

            metadatas.append({
                "source": file_path.name
            })

            embeddings.append(get_embedding(chunk))

    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings
    )

    return collection.count()


def search_policy_documents(query, top_k=3):

    if not isinstance(query, str) or not query.strip():
        return []

    if collection.count() == 0:
        index_policy_documents()

    if collection.count() == 0:
        return []

    query_embedding = get_embedding(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count())
    )

    output = []

    for index, content in enumerate(results["documents"][0]):

        metadata = results["metadatas"][0][index]

        output.append({
            "content": content,
            "source": metadata["source"],
            "distance": results["distances"][0][index]
        })

    return output
