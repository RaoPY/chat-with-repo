from embeddings import get_embedding_model, get_chroma_collection

TOP_K = 5  # number of top matching chunks to retrieve for the question


def retrieve_chunks(question: str, collection_name: str, top_k: int = TOP_K) -> list[dict]:
    model = get_embedding_model()
    collection = get_chroma_collection(collection_name)

    question_embedding = model.encode([question]).tolist() # embed the question to find similar chunk embeddings

    results = collection.query(
        query_embeddings=question_embedding,
        n_results=top_k,
    )

    retrieved_chunks = []
    # ChromaDB supports multiple queries, so [0] is used as we have only one question
    documents = results["documents"][0]
    metadatas = results["metadatas"][0]

    for text, metadata in zip(documents, metadatas): # zip() to iterate over documents and their corresponding metadata together
        retrieved_chunks.append({
            "text": text,
            "path": metadata["path"],
            "chunk_index": metadata["chunk_index"],
        })

    return retrieved_chunks


if __name__ == "__main__":
    question = "How does the login functionality work in this app?"
    chunks = retrieve_chunks(question, collection_name="bookmarks-everywhere")

    print(f"Question: {question}\n")
    print(f"Retrieved {len(chunks)} chunks:\n")

    for chunk in chunks:
        print(f" - {chunk['path']} [chunk {chunk['chunk_index']}]")
        print(f"   preview: {chunk['text'][:150]!r}\n")

