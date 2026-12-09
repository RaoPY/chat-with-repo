# load .env before importing sentence_transformers, since HF_HUB_OFFLINE must be set before the library is imported to take effect
import os
from dotenv import load_dotenv

load_dotenv()
# skip Hugging Face's online update check when running in offline mode
# read HF_HUB_OFFLINE from .env and set it in os.environ, since Hugging Face libraries read environment variables from os.environ; a plain Python variable with the same name would have no effect
os.environ["HF_HUB_OFFLINE"] = os.getenv("HF_HUB_OFFLINE", "0")

import chromadb
from sentence_transformers import SentenceTransformer

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
CHROMA_PATH = "data/chroma_db"

# for caching embedding model and chroma client
_embedding_model = None
_chroma_client = None


def get_embedding_model() -> SentenceTransformer:
    # load the local embedding model once, then reuse it
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _embedding_model


def get_chroma_client():
    # create one ChromaDB client and reuse it
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
    return _chroma_client


def get_chroma_collection(collection_name: str):
    # connect to or create a local ChromaDB collection
    client = get_chroma_client()
    collection = client.get_or_create_collection(name=collection_name)
    return collection


def is_already_indexed(collection) -> bool:
    return collection.count() > 0


def embed_and_store(chunks: list[dict], collection_name: str) -> None:
    collection = get_chroma_collection(collection_name)

    if is_already_indexed(collection):
        print(f"Collection '{collection_name}' already indexed ({collection.count()} chunks). Skipping.")
        return

    model = get_embedding_model()

    texts = []
    ids = []
    metadatas = []

    for chunk in chunks:
        texts.append(chunk["text"])
        ids.append(f"{chunk['path']}::chunk{chunk['chunk_index']}")
        metadatas.append({"path": chunk["path"], "chunk_index": chunk["chunk_index"]})
        
    # texts = [chunk["text"] for chunk in chunks]
    # ids = [f"{chunk['path']}::chunk{chunk['chunk_index']}" for chunk in chunks]
    # metadatas = [{"path": chunk["path"], "chunk_index": chunk["chunk_index"]} for chunk in chunks]

    print(f"Embedding {len(texts)} chunks...")
    embeddings = model.encode(texts).tolist() # convert NumPy array to plain Python list for ChromaDB

    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=texts,
        metadatas=metadatas,
    )
    print(f"Stored {len(texts)} chunks in collection '{collection_name}'.")


if __name__ == "__main__":
    from ingestion import clone_repo, load_files
    from chunking import chunk_files

    repo_url = "https://github.com/RaoPY/bookmarks-everywhere"
    local_path = clone_repo(repo_url, "data/bookmarks-everywhere")
    files = load_files(local_path)
    chunks = chunk_files(files)

    embed_and_store(chunks, collection_name="bookmarks-everywhere")

