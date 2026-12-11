from evaluate import DEPTH, predictions, ranking_row
from evaluate import save_results as write_results

RRF_K = 60
TOP_K = 5


def rrf(lexical, semantic, depth=DEPTH):
    """Reciprocal Rank Fusion of the first `depth` papers of each list.

    With two lists, equal RRF scores are common, not rare: a paper first in BM25 only
    and a paper first in the dense list only both score 1/61. Such ties go to the paper
    the dense retriever, the stronger of the two lists, ranks higher, then to the one BM25
    ranks higher, and only then to the smaller pubkey, which says nothing about relevance.
    """
    lexical, semantic = list(lexical)[:depth], list(semantic)[:depth]
    scores = {}
    lexical_rank = {pubkey: rank for rank, pubkey in enumerate(lexical, start=1)}
    semantic_rank = {pubkey: rank for rank, pubkey in enumerate(semantic, start=1)}
    for ranks in (lexical_rank, semantic_rank):
        for pubkey, rank in ranks.items():
            scores[pubkey] = scores.get(pubkey, 0.0) + 1 / (RRF_K + rank)
    absent = depth + 1
    return sorted(
        scores,
        key=lambda pubkey: (
            -scores[pubkey],
            semantic_rank.get(pubkey, absent),
            lexical_rank.get(pubkey, absent),
            pubkey,
        ),
    )


def combine(lexical, semantic, name="C3", k=TOP_K, save=True, split="dev", sources=("C1", "C2")):
    semantic_by_id = {row["id"]: row for row in semantic}
    rows = []
    for left in lexical:
        right = semantic_by_id[left["id"]]
        top = rrf(predictions(left), predictions(right))[: max(k, DEPTH)]
        rows.append(ranking_row(left, top, k))
    if save:
        save_results(rows, name, split, sources)
    return rows


def save_results(rows, name, split="dev", sources=("C1", "C2")):
    summary = {
        "method": "rrf",
        "rrf_k": RRF_K,
        "depth": DEPTH,
        "tie_break": "dense rank, then BM25 rank, then smaller pubkey",
        "top_k": TOP_K,
        "lexical": sources[0],
        "semantic": sources[1],
    }
    return write_results(summary, rows, name, split)
