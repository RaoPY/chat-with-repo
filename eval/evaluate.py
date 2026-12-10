"""
Evaluate retrieval quality for a repository.

The questions file is tied to a specific repository and commit. Pass the name
of a Chroma collection built from that same repository.

Metrics:
- File Hit@k: the expected file appears in the top k retrieved chunks.
- File MRR@k: mean reciprocal rank of the first chunk from the expected file.
- Definition Hit@k: the expected def/class definition appears in any top-k chunk.
- Definition MRR@k: mean reciprocal rank of the first chunk containing that definition.

MRR is the average of 1/rank for the first correct result (rank 1 = 1.0,
rank 2 = 0.5, rank 5 = 0.2). A miss contributes 0.
"""

import argparse
import json
import sys
from pathlib import Path

# make imports work when this script is run from the project root
sys.path.insert(0, "src")

from retrieval import retrieve_chunks

TOP_K = 5
QUESTIONS_PATH = Path("eval/questions.json")


def normalize_path(path: str) -> str:
    # ChromaDB returns backslashes on Windows; questions use forward slashes
    return path.replace("\\", "/")


def load_questions() -> dict:
    return json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))


def evaluate(collection_name: str, questions: list[dict], top_k: int = TOP_K) -> None:
    file_hits = 0
    file_rr = 0.0
    definition_hits = 0
    definition_rr = 0.0

    print(f"\nCollection: {collection_name}")
    print(f"{'ID':<5} {'File Rank':<10} Definition Rank")

    for q in questions:
        chunks = retrieve_chunks(q["question"], collection_name, top_k=top_k)

        expected_files = {normalize_path(p) for p in q["relevant_files"]}
        expected_definitions = q.get("expected_definitions", [])

        # rank of the first chunk from the expected file
        file_rank = next(
            (
                position
                for position, chunk in enumerate(chunks, start=1)
                if normalize_path(chunk["path"]) in expected_files
            ),
            None,
        )

        # rank of the first chunk containing the expected function/class definition
        definition_rank = next(
            (
                position
                for position, chunk in enumerate(chunks, start=1)
                if any(definition in chunk["text"] for definition in expected_definitions)
            ),
            None,
        )

        file_hits += file_rank is not None
        file_rr += 1 / file_rank if file_rank else 0
        definition_hits += definition_rank is not None
        definition_rr += 1 / definition_rank if definition_rank else 0

        print(f"{q['id']:<5} {str(file_rank or '-'):<10} {definition_rank or '-'}")

    n = len(questions)
    print("-" * 60)
    print(f"Collection: {collection_name}")
    print(f"Questions:  {n}")
    print(f"File       Hit@{top_k}: {file_hits}/{n} = {file_hits / n:.3f}   MRR@{top_k}: {file_rr / n:.3f}")
    print(f"Definition Hit@{top_k}: {definition_hits}/{n} = {definition_hits / n:.3f}   MRR@{top_k}: {definition_rr / n:.3f}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate retrieval quality.")
    parser.add_argument("collections", nargs="+", help="Chroma collection name(s)")
    parser.add_argument("--label", default="", help="Optional description of the chunking strategy")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    data = load_questions()
    questions = data["questions"]

    if args.label:
        print(f"Evaluation: {args.label}")
    print(f"Repository: {data['repo']} @ {data.get('commit', 'unknown')}")
    print(f"Questions: {QUESTIONS_PATH.as_posix()}")
    print(f"Top-k: {TOP_K}")
    print("\nMetrics:")
    print(f"  File Hit@{TOP_K}       = expected file appears in the top {TOP_K} retrieved chunks")
    print(f"  Definition Hit@{TOP_K} = expected def/class definition appears in the top {TOP_K} chunks")
    print(f"  MRR@{TOP_K}            = mean reciprocal rank of the first correct result")

    for name in args.collections:
        evaluate(name, questions)

