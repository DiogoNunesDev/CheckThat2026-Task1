import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
K = 5
LANGUAGES = ("en", "de", "fr")
RANKINGS_PATH = ROOT / "results" / "rankings" / "bm25_dev_top5.jsonl"
EVALUATION_PATH = ROOT / "results" / "metrics" / "evaluation_dev.json"


def rank_of(pubkey, top, k=K):
    top = list(top)[:k]
    if pubkey in top:
        return top.index(pubkey) + 1
    return None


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


def save_metrics(result, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main():
    result = evaluate_rankings(read_jsonl(RANKINGS_PATH))
    result["split"] = "dev"
    save_metrics(result, EVALUATION_PATH)


if __name__ == "__main__":
    main()
