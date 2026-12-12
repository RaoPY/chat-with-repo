import streamlit as st
from ingestion import clone_repo, load_files
from chunking import chunk_files
# from chunking import chunk_files_ast
from embeddings import embed_and_store, get_chroma_collection, is_already_indexed
from llm import answer_question

st.set_page_config(page_title="Chat with GitHub Repo", page_icon="💬")

st.title("💬 Chat with a GitHub Repo")

# store values across reruns using session state
if "collection_name" not in st.session_state:
    st.session_state.collection_name = None

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# extract the repo name from GitHub URL to use as the folder/collection name
def get_repo_name(repo_url: str) -> str:
    return repo_url.rstrip("/").split("/")[-1]


# sidebar - index a repository
with st.sidebar:
    st.header("Index a Repository")
    repo_url = st.text_input("GitHub repo URL", placeholder="https://github.com/user/repo")

    if st.button("Index Repository"):
        if not repo_url:
            st.warning("Please enter a repo URL first.")
        else:
            repo_name = get_repo_name(repo_url)
            local_path = f"data/{repo_name}"

            try:
                with st.spinner("Cloning repository..."):
                    clone_repo(repo_url, local_path)
            except Exception as e:
                st.error(f"Couldn't clone that repository. Please check that the URL is correct and public.\n\nDetails: {e}")
                st.stop()

            collection = get_chroma_collection(repo_name)

            if is_already_indexed(collection):
                st.info(f"'{repo_name}' is already indexed. Ready to chat!")
            else:
                with st.spinner("Reading files..."):
                    files = load_files(local_path)

                if not files:
                    st.error("No supported source files found in this repository. It may be empty or contain file types this app doesn't index yet.")
                    st.stop()

                with st.spinner("Chunking files..."):
                    chunks = chunk_files(files)
                    # chunks = chunk_files_ast(files)

                with st.spinner(f"Embedding {len(chunks)} chunks (this may take a minute)..."):
                    embed_and_store(chunks, collection_name=repo_name)

                st.success(f"Indexed '{repo_name}' successfully!")

            st.session_state.collection_name = repo_name
            st.session_state.chat_history = []  # reset chat when a new repo is loaded


# main area - chat interface
if st.session_state.collection_name is None:
    st.info("👈 Enter a GitHub repo URL in the sidebar and click 'Index Repository' to get started.")
else:
    st.caption(f"Chatting with: **{st.session_state.collection_name}**")

    # display past messages
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # get user question
    user_question = st.chat_input("Ask a question about this repo...")

    if user_question:
        # show user input message
        st.session_state.chat_history.append({"role": "user", "content": user_question})
        with st.chat_message("user"):
            st.markdown(user_question)

        # generate and show the answer
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    result = answer_question(user_question, st.session_state.collection_name, history=st.session_state.chat_history[:-1]) # [:-1] to exclude the current question as it's passed separately
                except Exception as e:
                    st.error(f"Something went wrong while generating the answer.\n\nDetails: {e}")
                    st.caption("If you're using Ollama, make sure it's running (`ollama serve`). If using Gemini, check your API key in `.env`. Then ask your question again.")
                    st.stop()

                st.markdown(result["answer"])

                with st.expander("📄 Sources used"):
                    # store the source file paths in a set to remove duplicates
                    source_paths = set()
                    for chunk in result["sources"]:
                        source_paths.add(chunk["path"])
                    # sort the paths so the order is consistent every time
                    unique_files = sorted(source_paths)

                    # unique_files = sorted(set(chunk["path"] for chunk in result["sources"]))

                    for file_path in unique_files:
                        st.caption(f"**{file_path}**")

                st.session_state.chat_history.append({"role": "assistant", "content": result["answer"]})

