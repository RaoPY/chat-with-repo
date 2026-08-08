import ollama
from retrieval import retrieve_chunks

OLLAMA_MODEL = "qwen2.5-coder:1.5b"

def build_prompt(question: str, chunks: list[dict]) -> str:
    context_sections = []
    for chunk in chunks:
        section = f"File: {chunk['path']}\n{chunk['text']}"
        context_sections.append(section)

    context_text = "\n\n---\n\n".join(context_sections)

    prompt = f"""You are a helpful assistant answering questions about a codebase.
Use the following code context to answer the question. If the context doesn't contain the answer, say you don't know.

Context:
{context_text}

Question: {question}

Answer:"""

    return prompt


def ask_llm(prompt: str) -> str:
    response = ollama.generate(model=OLLAMA_MODEL, prompt=prompt)
    return response["response"] # response dict contains additional metadata, so returning only the LLM's generated text


def answer_question(question: str, collection_name: str) -> str:
    # run the full RAG pipeline
    chunks = retrieve_chunks(question, collection_name)
    prompt = build_prompt(question, chunks)
    answer = ask_llm(prompt)
    return answer

if __name__ == "__main__":
    question = "How does the login functionality work in this app?"
    answer = answer_question(question, collection_name="bookmarks-everywhere")

    print(f"Question: {question}\n")
    print(f"Answer:\n{answer}")

