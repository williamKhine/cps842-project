import json
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent / "data" / "CPS842_Prototype_Common_Data"


def load_data(split: str = "development") -> tuple[list[dict], list[dict]]:
    """Load the PA3 query records and relevance judgments for one split."""
    if split not in ("development", "evaluation"):
        raise ValueError("split must be 'development' or 'evaluation'")

    with (DATA_DIR / f"{split}.jsonl").open(encoding="utf-8") as file:
        queries = [json.loads(line) for line in file if line.strip()]

    with (DATA_DIR / f"{split}_qrels.jsonl").open(encoding="utf-8") as file:
        judgments = [json.loads(line) for line in file if line.strip()]

    return queries, judgments


def main():
    queries, judgments = load_data()
    print(f"Loaded {len(queries)} development queries and {len(judgments)} judgments.")


if __name__ == "__main__":
    main()
