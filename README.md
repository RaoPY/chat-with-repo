# Chat with GitHub Repo

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![uv](https://img.shields.io/badge/uv-package%20manager-DE5FE9?logo=uv&logoColor=white)](https://docs.astral.sh/uv/)
[![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-vector%20store-FF6F00?logo=chromatic&logoColor=white)](https://www.trychroma.com/)
[![Sentence%20Transformers](https://img.shields.io/badge/Sentence%20Transformers-embeddings-FFD21E?logo=huggingface&logoColor=black)](https://www.sbert.net/)
[![Ollama](https://img.shields.io/badge/Ollama-local%20LLM-000000?logo=ollama&logoColor=white)](https://ollama.com/)
[![Gemini](https://img.shields.io/badge/Gemini-cloud%20LLM-4285F4?logo=google&logoColor=white)](https://ai.google.dev/)

A RAG (Retrieval-Augmented Generation) application that lets users chat with any public GitHub repository using natural-language questions. It retrieves relevant source-code chunks and uses them as context to generate answers, along with the source files used for each response.

Built with free, local-first tools, the application can work offline once the required models are downloaded and a repository is indexed. It uses Streamlit for the UI and supports both a local LLM through Ollama and Google Gemini through a simple configuration change.

<p align="center">
  <img src="https://github.com/user-attachments/assets/cae19d85-4cbd-4cc7-8f14-4c5d2c835951" width="800" alt="chat-with-github-repo-1">
</p>

<p align="center">
  <img src="https://github.com/user-attachments/assets/ce94f732-cb33-4d7e-b971-1665d1db378a" width="800" alt="chat-with-github-repo-2">
</p>

## How It Works

1. **Ingestion** — clones the target repo and filters files by supported extensions while skipping dependency directories, build artifacts, virtual environments, caches, lockfiles, etc.
2. **Chunking** — splits each file into 800-character chunks with 100-character overlap, allowing retrieval to be more precise about which part of a file is relevant.
3. **Embedding** — converts each chunk into a vector using a local sentence-transformer model, capturing its semantic meaning.
4. **Storage** — stores vectors + metadata (file path, chunk index) in a local ChromaDB collection, one collection per repo.
5. **Retrieval** — embeds the user's question in the same way and uses ChromaDB to retrieve the five most semantically similar chunks.
6. **Generation** — inserts the retrieved chunks into a prompt template as context along with the user's question, then sends it to an LLM (Ollama or Gemini) to generate the answer.

## Tech Stack

| Component | Choice | Why |
|---|---|---|
| Embeddings | `sentence-transformers` (`all-MiniLM-L6-v2`) | Free, local, and fast (a code-specific model may improve retrieval quality at a higher resource cost) |
| Vector store | ChromaDB | Embedded/local vector database — zero infrastructure, no account, and no Docker required |
| LLM (local) | Ollama (`qwen2.5-coder:1.5b`) | Free, runs locally on modest hardware, no API limits |
| LLM (cloud, optional) | Google Gemini (`gemini-3.6-flash`) | Optional cloud alternative with a generous free tier (subject to Google's current terms and limits) |
| UI | Streamlit | Simple and fast way to build an interactive chat interface |
| Package management | `uv` | Fast, modern dependency and virtual environment management |

## Setup

### Requirements

- Python 3.11+
- [uv](https://docs.astral.sh/uv/getting-started/installation/) (package management)
- [Ollama](https://ollama.com/download) (local LLM)
- Git (repository cloning)

### Installation

1. Clone this repository and navigate to the project directory:
   ```bash
   git clone https://github.com/RaoPY/chat-with-repo.git
   cd chat-with-repo
   ```

2. Install dependencies:
   ```bash
   uv sync
   ```

3. Pull the local LLM model:
   ```bash
   ollama pull qwen2.5-coder:1.5b
   ```

4. Copy the example environment file and configure the required variables:
   ```bash
   cp .env.example .env
   ```
   By default, `LLM_PROVIDER=ollama`, so no additional configuration is required to run locally. To use Gemini instead, get an API key from [Google AI Studio](https://aistudio.google.com/apikey), set `LLM_PROVIDER=gemini` in `.env`, and set `GEMINI_API_KEY` to your API key.

   The Gemini API currently offers a free usage tier without requiring a credit card (subject to Google's current terms and usage limits). You can also change the Gemini model through the `GEMINI_MODEL` environment variable.

5. Run the app:
   ```bash
   uv run streamlit run src/app.py
   ```

   **Note:** If you change `.env` while the app is running, fully restart Streamlit (`Ctrl+C` and run the command again). Changes to `.env` are not automatically picked up by a browser refresh.

## Usage

1. Paste a public GitHub repo URL in the sidebar and click **Index Repository**.
2. Wait for cloning, chunking, and embedding to complete (previously indexed repositories are cached locally, avoiding unnecessary re-indexing).
3. Ask questions about the codebase in the chat box.
4. Expand **Sources used** under an answer to see which files were used to generate the response.

## Design Decisions & Tradeoffs

- **Fixed-size chunking over AST-aware chunking** — simpler and language-independent, works consistently across `.py`, `.js`, `.md`, and other supported files. The tradeoff is some loss of precision because a chunk can cut a function or class in half (overlap helps partially mitigate this).
- **Local-first, cloud-optional LLM** — the app defaults to Ollama (fully private, zero cost, no rate limits) but supports swapping to Gemini through a simple environment configuration. This keeps the LLM provider abstracted rather than hardcoded to a single provider.
- **`sentence-transformers` (Hugging Face) for embeddings, Ollama for generation** — rather than using Ollama for both, embeddings use a dedicated library for fast local batch processing and remain independent of whether Ollama is running. Ollama embedding models such as `nomic-embed-text` are also a reasonable alternative.
- **ChromaDB over hosted vector DBs** (e.g. Pinecone) — for a local, single-user, zero-cost project, an embedded database avoids unnecessary infrastructure. A hosted vector database would be worth reconsidering for a multi-user deployment.

## Future Improvements

- **Conversation memory** — pass recent chat history into the prompt (or use query rewriting) so follow-up questions work naturally.
- **AST-aware chunking** — split code along function/class boundaries instead of fixed character counts for more coherent chunks.
- **Cross-file awareness** — understand imports and function calls across files rather than relying only on per-chunk similarity.
- **"Explain this PR/diff" mode** — a second use case beyond repository Q&A.
- **Incremental re-indexing** — detect new commits and re-embed only changed files, instead of performing a full re-index.
