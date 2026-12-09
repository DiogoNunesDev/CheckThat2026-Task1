"""C9: a fixed weighted sum of BM25, BGE-M3 and Qwen3-Reranker-0.6B.

The three scores live on different scales, so each claim is min-max normalised over
its own C3 candidates. The weights are chosen on dev, on a 0.1 grid, and the test
split reuses that choice.
"""

import json

from evaluate import DEPTH, evaluate_rankings, predictions, ranking_row
from evaluate import result_paths
from evaluate import save_results as write_results

WEIGHT_STEP = 0.1
CHANNELS = ("bm25", "bge-m3", "qwen")


def weight_grid(step=WEIGHT_STEP):
    parts = int(round(1 / step))
    grid = []
    for bm25 in range(parts + 1):
        for dense in range(parts + 1 - bm25):
            qwen = parts - bm25 - dense
            grid.append((bm25 / parts, dense / parts, qwen / parts))
    return grid


def normalize(scores, pubkeys):
    """Min-max over this claim's candidates. A flat channel carries no order, so it
    becomes 0 and cannot break a tie in another channel."""
    values = [float(scores[pubkey]) for pubkey in pubkeys]
    low, high = min(values), max(values)
    if high == low:
        return {pubkey: 0.0 for pubkey in pubkeys}
    width = high - low
    return {pubkey: (float(scores[pubkey]) - low) / width for pubkey in pubkeys}


def prepare(fused, raw_channels):
    prepared = []
    for raw in raw_channels:
        prepared.append(
            {row["id"]: normalize(raw[row["id"]], predictions(row)) for row in fused}
        )
    return prepared


def fuse(pubkeys, channels, weights):
    """Higher weighted sum first. A tie keeps the candidate order, which is C3."""
    combined = [
        sum(weight * channel[pubkey] for weight, channel in zip(weights, channels))
        for pubkey in pubkeys
    ]
    order = sorted(range(len(pubkeys)), key=lambda index: -combined[index])
    return [pubkeys[index] for index in order]


def rank_rows(fused, channels, weights):
    rows = []
    for row in fused:
        pubkeys = predictions(row)
        claim_channels = [channel[row["id"]] for channel in channels]
        rows.append(ranking_row(row, fuse(pubkeys, claim_channels, weights), DEPTH))
    return rows


def preferred(weights, mean, other_weights, other_mean):
    """Higher MRR@5, then recall, then nDCG. A remaining tie keeps more of the
    reranker, then more of the dense score: those are the stronger channels in C5."""
    key = (mean["mrr"], mean["recall"], mean["ndcg"], weights[2], weights[1], weights[0])
    other = (
        other_mean["mrr"],
        other_mean["recall"],
        other_mean["ndcg"],
        other_weights[2],
        other_weights[1],
        other_weights[0],
    )
    return key > other


def choose_weights(fused, channels):
    best = None
    for weights in weight_grid():
        mean = evaluate_rankings(rank_rows(fused, channels, weights))["mean"]
        if best is None or preferred(weights, mean, best[0], best[1]):
            best = (weights, mean)
    return best


def stored_weights(weights):
    return {name: round(weight, 1) for name, weight in zip(CHANNELS, weights)}


def loaded_weights(saved):
    return tuple(saved[name] for name in CHANNELS)


def read_dev_weights():
    path = result_paths("C9", "dev")[0]
    if not path.exists():
        raise SystemExit("C9 on the test split needs the dev run first: python src/main.py C9")
    saved = json.loads(path.read_text(encoding="utf-8")).get("weights")
    if not isinstance(saved, dict) or any(name not in saved for name in CHANNELS):
        raise SystemExit(f"{path} has no C9 weights; run python src/main.py C9")
    return loaded_weights(saved)


def summary_for(weights, split):
    stored = stored_weights(weights)
    return {
        "method": "weighted sum of min-max scores",
        "weights": stored,
        "weight_source": "dev search" if split == "dev" else "dev",
        "grid_step": WEIGHT_STEP,
        "normalization": "min-max within the C3 candidates of each claim",
        "tie_break": "C3 order",
        "channels": {
            "bm25": "C1, translated claim, title + abstract",
            "bge-m3": "C2, original + English translation, title + abstract",
            "qwen": "Qwen/Qwen3-Reranker-0.6B, 512 tokens, title + abstract",
        },
        "top_k": 5,
    }


def corner_report(fused, channels):
    corners = (("bm25", (1.0, 0.0, 0.0)), ("bge-m3", (0.0, 1.0, 0.0)), ("qwen", (0.0, 0.0, 1.0)))
    for name, weights in corners:
        mean = evaluate_rankings(rank_rows(fused, channels, weights))["mean"]["mrr"]
        print(f"  {name} alone: MRR@5 {mean:.4f}", flush=True)


def run(fused, articles, bm25_claims, dense_claims, split):
    import bm25
    import embeddings
    import reranking

    bm25_by_id = {claim["id"]: claim for claim in bm25_claims}
    dense_by_id = {claim["id"]: claim for claim in dense_claims}
    index = bm25.BM25(articles)
    lexical = {}
    for row in fused:
        claim = bm25_by_id[row["id"]]
        language = claim.get("query_language", claim["language"])
        lexical[row["id"]] = index.scores_for(claim["text"], language, predictions(row))

    ordered = [dense_by_id[row["id"]] for row in fused]
    candidates = {row["id"]: predictions(row) for row in fused}
    print(f"  BGE-M3 scores for {len(ordered)} claims", flush=True)
    dense = embeddings.score_candidates("bge-m3", ordered, articles, candidates)
    print("  Qwen3-Reranker-0.6B scores", flush=True)
    ranked = reranking.rerank_qwen(
        fused,
        articles,
        ordered,
        "C9-qwen",
        split,
        "original + English translation",
        save=False,
        keep_scores=True,
    )
    qwen = {row["id"]: row["scores"] for row in ranked}
    channels = prepare(fused, [lexical, dense, qwen])
    if split == "dev":
        corner_report(fused, channels)
        weights, _ = choose_weights(fused, channels)
        weights = loaded_weights(stored_weights(weights))
        origin = "chosen on dev"
    else:
        weights = read_dev_weights()
        origin = "weights from dev"
    rows = rank_rows(fused, channels, weights)
    totals = write_results(summary_for(weights, split), rows, "C9", split)
    stored = stored_weights(weights)
    print(
        f"  {origin}: bm25={stored['bm25']:.1f} bge-m3={stored['bge-m3']:.1f} "
        f"qwen={stored['qwen']:.1f}  MRR@5 {totals['mean']['mrr']:.4f}",
        flush=True,
    )
    return totals
