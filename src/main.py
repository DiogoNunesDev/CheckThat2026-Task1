"""Run experiments by id.

    python src/main.py A1 A2              # dev split
    python src/main.py --split test C5    # test split, written to results/*/test/

Experiments beyond the plan:
    B1m..B4m  B1..B4 with the claim's @handles kept as words (@TheLancet -> The Lancet)
    B2t..B4t  B2..B4 with the claims of C1 and C2: translated for BM25, original plus
              translation for BGE-M3 (B1t would be C1 and C2 themselves)
    C4-en     C4 with the English translation as the reranker query (no original text)
    C5-en     C5 with the English translation as the reranker query

Zero-shot follow-ups. On dev, run one at a time, in this order:
    C9        fixed weights of BM25, BGE-M3 and Qwen3-0.6B, tuned on dev
    C7        C5 with the reranker context raised from 512 to 1024 tokens
    C8        C7 with venue and author names placed before the abstract
    C6        C5 with Qwen3-Reranker-4B at 512 tokens
"""

import argparse
import json
from pathlib import Path

import bm25
import embeddings
import evaluate
import hybrid
import metadata
import reranking
import score_fusion
import translation
from evaluate import DEPTH

EXPERIMENT = "A1"
BEST_EMBEDDING = "bge-m3"
EXPERIMENTS = (
    "A1 A2 A3 A4 A5 A6 A7 B1 B2 B3 B4 B1m B2m B3m B4m B2t B3t B4t "
    "C1 C2 C3 C4 C4-en C5 C5-en C6 C7 C8 C9".split()
)

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"

_first_stage = {}


def load_json(name):
    with open(PROCESSED_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def with_mentions(claims):
    return [dict(claim, text=claim["text_mentions"]) for claim in claims]


def first_stage(claims, articles, split):
    """C1 and C2 at depth 100, computed once per split and reused by C3 and the rerankers."""
    if split not in _first_stage:
        lexical = bm25.run(articles, translation.translate(claims), k=DEPTH, save=False, split=split)
        semantic = embeddings.search(
            BEST_EMBEDDING,
            translation.original_and_translation(claims),
            articles,
            k=DEPTH,
            save=False,
            split=split,
        )
        _first_stage[split] = hybrid.combine(lexical, semantic, k=DEPTH, save=False, split=split)
    return _first_stage[split]


def run_experiment(experiment, claims, articles, split="dev"):
    if experiment == "A1":
        bm25.run(articles, claims, "A1", split=split)
    elif experiment == "A2":
        embeddings.search("e5-base", claims, articles, "A2", split=split)
    elif experiment == "A3":
        embeddings.search("e5-large", claims, articles, "A3", split=split)
    elif experiment == "A4":
        embeddings.search("bge-m3", claims, articles, "A4", split=split)
    elif experiment == "A5":
        bm25.run(articles, translation.translate(claims), "A5", split=split)
    elif experiment == "A6":
        embeddings.search(BEST_EMBEDDING, translation.translate(claims), articles, "A6", split=split)
    elif experiment == "A7":
        embeddings.search(
            BEST_EMBEDDING, translation.original_and_translation(claims), articles, "A7", split=split
        )
    elif experiment.rstrip("m") in metadata.FIELDS:
        block = experiment.rstrip("m")
        fields = metadata.FIELDS[block]
        built = metadata.build(articles, block)
        queries = with_mentions(claims) if experiment.endswith("m") else claims
        bm25.run(built, queries, experiment, fields, split=split)
        embeddings.search(BEST_EMBEDDING, queries, built, f"{experiment}-bge", fields, split=split)
    elif experiment.endswith("t") and experiment[:-1] in metadata.FIELDS:
        block = experiment[:-1]
        fields = metadata.FIELDS[block]
        built = metadata.build(articles, block)
        bm25.run(built, translation.translate(claims), experiment, fields, split=split)
        embeddings.search(
            BEST_EMBEDDING,
            translation.original_and_translation(claims),
            built,
            f"{experiment}-bge",
            fields,
            split=split,
        )
    elif experiment == "C1":
        bm25.run(articles, translation.translate(claims), "C1", split=split)
    elif experiment == "C2":
        embeddings.search(
            BEST_EMBEDDING, translation.original_and_translation(claims), articles, "C2", split=split
        )
    elif experiment == "C3":
        fused = first_stage(claims, articles, split)
        hybrid.save_results(fused, "C3", split)
    elif experiment in ("C4", "C5"):
        fused = first_stage(claims, articles, split)
        queries = translation.original_and_translation(claims)
        rerank = reranking.rerank if experiment == "C4" else reranking.rerank_qwen
        rerank(fused, articles, queries, experiment, split, "original + English translation")
    elif experiment in ("C4-en", "C5-en"):
        # Only German and French change: an English claim has no translation, so its
        # query is the same as in C4 or C5, whose English rows are reused.
        base = experiment[:2]
        path = evaluate.result_paths(base, split)[1]
        reference = evaluate.read_jsonl(path) if path.exists() else []
        english = {row["id"]: row for row in reference if row["language"] == "en"}
        needed = {claim["id"] for claim in claims if claim["language"] == "en"}
        if not needed <= set(english) or not all("rank_100" in row for row in english.values()):
            # Checked before any GPU work: an old or partial file would mix runs.
            raise SystemExit(f"{experiment} needs a complete {base} run of this code first: run {base}")
        fused = first_stage(claims, articles, split)
        others = [row for row in fused if row["language"] != "en"]
        queries = translation.translate(claims)
        rerank = reranking.rerank if base == "C4" else reranking.rerank_qwen
        ranked = rerank(others, articles, queries, experiment, split, save=False)
        ranked = {row["id"]: row for row in ranked}
        rows = [english.get(row["id"]) or ranked[row["id"]] for row in fused]
        model = reranking.BGE_MODEL if base == "C4" else reranking.QWEN_MODEL
        instruction = None if base == "C4" else reranking.INSTRUCTION
        reranking.finish(rows, experiment, model, split, "English translation", instruction, True)
    elif experiment == "C9":
        score_fusion.run(
            first_stage(claims, articles, split),
            articles,
            translation.translate(claims),
            translation.original_and_translation(claims),
            split,
        )
    elif experiment == "C7":
        reranking.rerank_qwen(
            first_stage(claims, articles, split),
            articles,
            translation.original_and_translation(claims),
            "C7",
            split,
            "original + English translation",
            max_length=1024,
        )
    elif experiment == "C8":
        reranking.rerank_qwen(
            first_stage(claims, articles, split),
            articles,
            translation.original_and_translation(claims),
            "C8",
            split,
            "original + English translation",
            max_length=1024,
            document_of=metadata.reranker_document,
            document="Title, Venue and author names before the abstract",
        )
    elif experiment == "C6":
        reranking.rerank_qwen(
            first_stage(claims, articles, split),
            articles,
            translation.original_and_translation(claims),
            "C6",
            split,
            "original + English translation",
            model_name=reranking.QWEN_4B_MODEL,
            max_length=512,
            batch_tokens=reranking.QWEN_4B_BATCH_TOKENS,
            gpu_share=reranking.QWEN_4B_GPU_SHARE,
            shrink_on_oom=True,
        )
    else:
        raise ValueError(f"unknown experiment: {experiment}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("experiments", nargs="*", choices=EXPERIMENTS, metavar="EXPERIMENT")
    parser.add_argument("--split", default="dev", choices=["dev", "test"])
    parser.add_argument(
        "--limit",
        type=int,
        help="smoke test: the first N claims of each language, written to results/*/smoke/",
    )
    args = parser.parse_args()
    claims = [claim for claim in load_json("afirmacoes.json") if claim["split"] == args.split]
    if args.limit:
        evaluate.OUTPUT_FOLDER = "smoke"
        claims = [
            claim
            for language in evaluate.LANGUAGES
            for claim in [claim for claim in claims if claim["language"] == language][: args.limit]
        ]
    articles = load_json("colecao.json")
    for experiment in args.experiments or [EXPERIMENT]:
        print(f"[{args.split}] {experiment}", flush=True)
        run_experiment(experiment, claims, articles, args.split)


if __name__ == "__main__":
    main()
