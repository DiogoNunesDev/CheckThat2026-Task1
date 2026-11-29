import json
from pathlib import Path

from evaluate import evaluate_rankings, predictions, rank_of

ROOT = Path(__file__).resolve().parents[1]
RANKINGS_DIR = ROOT / "results" / "rankings"
METRICS_DIR = ROOT / "results" / "metrics"

RRF_K = 60
DEPTH = 100
TOP_K = 5


def rrf(left, right):
    scores = {}
    for ranking in (left, right):
        for rank, pubkey in enumerate(ranking, start=1):
            scores[pubkey] = scores.get(pubkey, 0.0) + 1 / (RRF_K + rank)
    return sorted(scores, key=lambda pubkey: (-scores[pubkey], pubkey))


def combine(lexical, semantic, name="C3", k=TOP_K, save=True):
    semantic_by_id = {row["id"]: row for row in semantic}
    rows = []
    for left in lexical:
        right = semantic_by_id[left["id"]]
        top = rrf(predictions(left), predictions(right))[:k]
        row = {
            "id": left["id"],
            "language": left["language"],
            "pubkey": left["pubkey"],
            "rank": rank_of(left["pubkey"], top),
            "top5": top[:TOP_K],
        }
        if k != TOP_K:
            row["top"] = top
        rows.append(row)
    if save:
        save_results(evaluate_rankings(rows), rows, name)
    return rows


def save_results(totals, rows, name):
    RANKINGS_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    summary = {
        "method": "rrf",
        "rrf_k": RRF_K,
        "depth": DEPTH,
        "top_k": TOP_K,
        "split": "dev",
        "lexical": "C1",
        "semantic": "C2",
        "by_language": totals["by_language"],
        "mean": totals["mean"],
    }
    with open(METRICS_DIR / f"{name}.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    with open(RANKINGS_DIR / f"{name}.jsonl", "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
