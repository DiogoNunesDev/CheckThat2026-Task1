import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
K = 5
DEPTH = 100
LANGUAGES = ("en", "de", "fr")
METRICS_DIR = ROOT / "results" / "metrics"
RANKINGS_DIR = ROOT / "results" / "rankings"
RANKINGS_PATH = RANKINGS_DIR / "A1.jsonl"


def rank_of(pubkey, top, k=K):
    top = list(top)[:k]
    if pubkey in top:
        return top.index(pubkey) + 1
    return None


def ranking_row(claim, top, k=K):
    """One line of a rankings file.

    rank is the rank of the gold paper in the top 5, and rank_100 its rank in the first
    100 papers of the list, or None. The full list is kept in "top" only when it is
    longer than 5, for the stages that come after (fusion and reranking).
    """
    top = list(top)
    row = {
        "id": claim["id"],
        "language": claim["language"],
        "pubkey": claim["pubkey"],
        "rank": rank_of(claim["pubkey"], top, K),
        "rank_100": rank_of(claim["pubkey"], top, DEPTH),
        "top5": top[:K],
    }
    if k > K:
        row["top"] = top[:k]
    return row


OUTPUT_FOLDER = None  # set by main.py --limit, so a smoke test never overwrites results


def result_paths(name, split="dev"):
    """Dev results keep their old place; another split gets its own folder."""
    folder = f"{OUTPUT_FOLDER}/{split}" if OUTPUT_FOLDER else ("" if split == "dev" else split)
    return METRICS_DIR / folder / f"{name}.json", RANKINGS_DIR / folder / f"{name}.jsonl"


def save_results(summary, rows, name, split="dev"):
    totals = evaluate_rankings(rows)
    summary = {**summary, "split": split, "by_language": totals["by_language"], "mean": totals["mean"]}
    metrics_path, rankings_path = result_paths(name, split)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    rankings_path.parent.mkdir(parents=True, exist_ok=True)
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    with open(rankings_path, "w", encoding="utf-8") as f:
        for row in rows:
            row = {key: value for key, value in row.items() if key != "top"}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return totals


def mrr_at(rank, k=K):
    if rank is None or rank > k:
        return 0.0
    return 1 / rank


def recall_at(rank, k=K):
    if rank is None or rank > k:
        return 0.0
    return 1.0


def ndcg_at(rank, k=K):
    if rank is None or rank > k:
        return 0.0
    return 1 / math.log2(rank + 1)


def score_ranking(pubkey, top, k=K):
    rank = rank_of(pubkey, top, k)
    return {
        "rank": rank,
        "mrr": mrr_at(rank, k),
        "recall": recall_at(rank, k),
        "ndcg": ndcg_at(rank, k),
    }


def pad_to_k(top, k=K):
    top = list(top)[:k]
    while len(top) < k:
        top.append(None)
    return top


def official_mrr(top5_preds, labels):
    if len(top5_preds) != len(labels):
        raise ValueError("predictions and labels have different lengths")
    if not labels:
        raise ValueError("there are no claims to evaluate")

    scores = []
    for preds, label in zip(top5_preds, labels):
        if len(preds) != K:
            raise ValueError("exactly 5 predictions per query should be provided")
        if label in preds:
            scores.append(1 / (preds.index(label) + 1))
        else:
            scores.append(0)
    return sum(scores) / len(scores)


def predictions(query):
    if "top" in query:
        return query["top"]
    return query["top5"]


def evaluate_rankings(queries, k=K):
    if not queries:
        raise ValueError("there are no claims to evaluate")

    totals = {
        language: {"n": 0, "mrr": 0.0, "recall": 0.0, "ndcg": 0.0}
        for language in LANGUAGES
    }
    for query in queries:
        language = query["language"]
        if language not in totals:
            raise ValueError(f"unknown language: {language}")
        scores = score_ranking(query["pubkey"], predictions(query), k)
        group = totals[language]
        group["n"] += 1
        group["mrr"] += scores["mrr"]
        group["recall"] += scores["recall"]
        group["ndcg"] += scores["ndcg"]

    by_language = {}
    for language, group in totals.items():
        n = group["n"]
        if n == 0:
            by_language[language] = {"n": 0, "mrr": 0.0, "recall": 0.0, "ndcg": 0.0}
        else:
            by_language[language] = {
                "n": n,
                "mrr": group["mrr"] / n,
                "recall": group["recall"] / n,
                "ndcg": group["ndcg"] / n,
            }

    present = [group for group in by_language.values() if group["n"]]
    mean = {
        metric: sum(group[metric] for group in present) / len(present)
        for metric in ("mrr", "recall", "ndcg")
    }
    return {"k": k, "by_language": by_language, "mean": mean}


def official_mrr_by_language(queries, k=K):
    groups = {language: {"preds": [], "labels": []} for language in LANGUAGES}
    for query in queries:
        language = query["language"]
        groups[language]["preds"].append(pad_to_k(predictions(query), k))
        groups[language]["labels"].append(query["pubkey"])
    return {
        language: official_mrr(group["preds"], group["labels"])
        for language, group in groups.items()
        if group["labels"]
    }


def read_jsonl(path):
    queries = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                queries.append(json.loads(line))
    return queries


def main():
    paths = [Path(path) for path in sys.argv[1:]] or [RANKINGS_PATH]
    for path in paths:
        totals = evaluate_rankings(read_jsonl(path))
        scores = " ".join(
            f"{language} {group['mrr']:.4f}" for language, group in totals["by_language"].items()
        )
        print(f"{path.stem}: MRR@5 mean {totals['mean']['mrr']:.4f} ({scores})")


if __name__ == "__main__":
    main()
