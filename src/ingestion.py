import os
from pathlib import Path
from git import Repo

# using sets for faster lookups and to avoid duplicates
RELEVANT_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rb", ".php", ".c", ".cpp", ".h", ".md", ".json",
}
IGNORED_DIRS = {
    "node_modules", ".git", "dist", "build", "venv", ".venv", "__pycache__", ".next", "coverage",
}
IGNORED_FILES = {
    "package-lock.json", "yarn.lock", "poetry.lock", "uv.lock",
}


def clone_repo(repo_url: str, dest_folder: str) -> str:
    dest_path = Path(dest_folder)
    if dest_path.exists():
        print(f"{dest_folder} already exists, skipping clone.")
        return dest_folder

    print(f"Cloning {repo_url} into {dest_folder}...")
    Repo.clone_from(repo_url, dest_folder)
    print("Clone complete.")
    return dest_folder


def is_relevant_file(filepath: Path) -> bool:
    if filepath.name in IGNORED_FILES:
        return False
    return filepath.suffix in RELEVANT_EXTENSIONS


def load_files(repo_path: str) -> list[dict]: # dict contains: relative path, file content
    repo_root = Path(repo_path)
    results = []

    for root, dirs, files in os.walk(repo_root):
        filtered_dirs = []
        for d in dirs:
            if d not in IGNORED_DIRS:
                filtered_dirs.append(d)
        dirs[:] = filtered_dirs # update dirs in-place so os.walk() skips ignored directories

        # dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]

        for filename in files:
            filepath = Path(root) / filename # combine directory and filename into an OS-independent path
            if not is_relevant_file(filepath):
                continue

            try:
                content = filepath.read_text(encoding="utf-8")
            except (UnicodeDecodeError, PermissionError):
                # skip non-text (binary) files and files without read permission
                continue

            relative_path = filepath.relative_to(repo_root)
            results.append({
                "path": str(relative_path),
                "content": content,
            })

    return results


if __name__ == "__main__":
    """ Quick test of the ingestion module for repository cloning and file loading.
    Since this code is inside the if __name__ == "__main__" block, it will run
    only when ingestion.py is executed directly, because Python sets __name__
    to "__main__" in that case. If the ingestion module is imported somewhere
    else, __name__ will be set to the module's name (for example, "ingestion"),
    so this block will not run. This allows us to keep quick testing code in
    each module, test modules individually, and import them elsewhere without
    having to comment out or remove the testing code. """

    repo_url = "https://github.com/RaoPY/bookmarks-everywhere"
    local_path = clone_repo(repo_url, "data/bookmarks-everywhere")
    files = load_files(local_path)

    print(f"\nFound {len(files)} relevant files:\n")
    for f in files:
        print(f" - {f['path']}  ({len(f['content'])} chars)")

