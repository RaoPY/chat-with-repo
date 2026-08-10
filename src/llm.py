import os
from dotenv import load_dotenv
import ollama
from google import genai
from retrieval import retrieve_chunks

load_dotenv()  # load variables from .env file into the environment

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:1.5b")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")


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


def ask_ollama(prompt: str) -> str:
    response = ollama.generate(model=OLLAMA_MODEL, prompt=prompt)
    return response["response"] # response dict contains additional metadata, so returning only the LLM's generated text


def ask_gemini(prompt: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
    )
    return response.text


def ask_llm(prompt: str) -> str:
    if LLM_PROVIDER == "gemini": # based on .env configuration
        return ask_gemini(prompt)
    else:
        return ask_ollama(prompt)


def answer_question(question: str, collection_name: str) -> dict:
    # run the full RAG pipeline
    chunks = retrieve_chunks(question, collection_name)
    prompt = build_prompt(question, chunks)
    answer = ask_llm(prompt)
    # return both the answer and the chunks used so the UI can show the sources
    return {
        "answer": answer,
        "sources": chunks,
    }


if __name__ == "__main__":
    question = "How does the login functionality work in this app?"
    result = answer_question(question, collection_name="bookmarks-everywhere")

    print(f"Using provider: {LLM_PROVIDER}")
    print(f"Question: {question}\n")
    print(f"Answer:\n{result['answer']}")
    print(f"\nSources used:")
    for chunk in result["sources"]:
        print(f" - {chunk['path']} [chunk {chunk['chunk_index']}]")

