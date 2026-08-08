# chunk size and overlap in number of characters
# last 100 characters of the previous chunk get repeated at the start of the next one
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += chunk_size - overlap

    return chunks


def chunk_files(files: list[dict]) -> list[dict]:
    all_chunks = []

    for file in files:
        text_pieces = chunk_text(file["content"])

        for index, piece in enumerate(text_pieces): # iterate with both index and value using enumerate()
            all_chunks.append({
                "path": file["path"],
                "chunk_index": index,
                "text": piece,
            })

    return all_chunks


if __name__ == "__main__":
    from ingestion import clone_repo, load_files

    repo_url = "https://github.com/RaoPY/bookmarks-everywhere"
    local_path = clone_repo(repo_url, "data/bookmarks-everywhere")
    files = load_files(local_path)

    chunks = chunk_files(files)

    print(f"\n{len(files)} files produced {len(chunks)} chunks\n")
    for c in chunks[:5]:
        print(f" - {c['path']} [chunk {c['chunk_index']}]  ({len(c['text'])} chars)")
        print(f"   preview: {c['text'][:80]!r}\n") # !r displays the string's repr(), making quotation marks and newline characters visible

