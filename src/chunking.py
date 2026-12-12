import ast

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


def chunk_files_ast(files: list[dict]) -> list[dict]:
    all_chunks = []

    for file in files:
        if file["path"].endswith(".py"):
            # Python files use AST boundaries
            text_pieces = chunk_python_code(file["content"])
        else:
            # non-Python files keep the existing fixed chunking
            text_pieces = chunk_text(file["content"])

        for index, piece in enumerate(text_pieces):
            all_chunks.append({
                "path": file["path"],
                "chunk_index": index,
                "text": piece,
            })

    return all_chunks


# split one Python file into function/class chunks using AST
def chunk_python_code(source: str) -> list[str]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        # fixed-size chunking fallback for files Python cannot parse
        return chunk_text(source)

    lines = source.splitlines(keepends=True)
    chunks = []
    last_end = 0

    def node_start_line(node):
        # include decorators such as @property
        if getattr(node, "decorator_list", None):
            return min(decorator.lineno for decorator in node.decorator_list) # for every decorator in the list, return minimum (topmost) line number
        return node.lineno

    def code_for_lines(start, end):
        # line numbers are 1-based; slice end is exclusive
        return "".join(lines[start - 1:end])

    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue

        node_start = node_start_line(node)
        node_end = node.end_lineno

        # capture imports/constants before this definition
        if last_end + 1 <= node_start - 1:
            text = code_for_lines(last_end + 1, node_start - 1)
            if text.strip(): # empty string (false) if only whitespaces are present; skip such chunks
                chunks.append(text) # append original text, strip() was only a check

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # function: one chunk
            chunks.append(code_for_lines(node_start, node_end))
        else:
            # class: one header chunk, then one chunk per method
            methods = [
                child
                for child in node.body
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]

            if methods:
                first_method_start = node_start_line(methods[0])
                chunks.append(code_for_lines(node_start, first_method_start - 1)) # header chunk (top portion of the class before the first method)

                for method in methods:
                    method_start = node_start_line(method)
                    chunks.append(code_for_lines(method_start, method.end_lineno))
            else:
                # class with no methods: keep it whole
                chunks.append(code_for_lines(node_start, node_end))

        last_end = node_end

    # capture code after the last definition
    if last_end + 1 <= len(lines):
        text = code_for_lines(last_end + 1, len(lines))
        if text.strip():
            chunks.append(text)

    return chunks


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

