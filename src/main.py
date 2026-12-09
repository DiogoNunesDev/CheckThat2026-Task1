import json
import sys
from pathlib import Path

import bm25
import embeddings
import hybrid
import metadata
import reranking
import translation

EXPERIMENT = "A1"
BEST_EMBEDDING = "bge-m3"

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"


def load_json(name):
    with open(PROCESSED_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def first_stage(claims, articles):
    _, lexical = bm25.run(
        articles,
        translation.translate(claims),
        k=hybrid.DEPTH,
        save=False,
    )
    semantic = embeddings.search(
        BEST_EMBEDDING,
        translation.original_and_translation(claims),
        articles,
        "C3",
        k=hybrid.DEPTH,
        save=False,
    )
    return lexical, semantic


def run_experiment(experiment, claims, articles):
    if experiment == "A1":
        bm25.run(articles, claims, "A1")

    elif experiment == "A2":
        embeddings.search("e5-base", claims, articles, "A2")

    elif experiment == "A3":
        embeddings.search("e5-large", claims, articles, "A3")

    elif experiment == "A4":
        embeddings.search("bge-m3", claims, articles, "A4")

    elif experiment == "A5":
        bm25.run(articles, translation.translate(claims), "A5")

    elif experiment == "A6":
        embeddings.search(BEST_EMBEDDING, translation.translate(claims), articles, "A6")

    elif experiment == "A7":
        embeddings.search(BEST_EMBEDDING, translation.original_and_translation(claims), articles, "A7")

    elif experiment in metadata.FIELDS:
        fields = metadata.FIELDS[experiment]
        built = metadata.build(articles, experiment)
        bm25.run(built, claims, experiment, fields)
        source = articles if fields == ["title", "abstract"] else built
        embeddings.search(BEST_EMBEDDING, claims, source, f"{experiment}-bge", fields)

    elif experiment == "C1":
        bm25.run(articles, translation.translate(claims), "C1")

    elif experiment == "C2":
        embeddings.search(BEST_EMBEDDING, translation.original_and_translation(claims), articles, "C2")

    elif experiment == "C3":
        lexical, semantic = first_stage(claims, articles)
        hybrid.combine(lexical, semantic, "C3")

    elif experiment == "C4":
        lexical, semantic = first_stage(claims, articles)
        fused = hybrid.combine(lexical, semantic, k=hybrid.DEPTH, save=False)
        reranking.rerank(fused, articles, translation.original_and_translation(claims), "C4")

    elif experiment == "C5":
        lexical, semantic = first_stage(claims, articles)
        fused = hybrid.combine(lexical, semantic, k=hybrid.DEPTH, save=False)
        reranking.rerank_qwen(fused, articles, translation.original_and_translation(claims), "C5")
        
    else:
        raise ValueError(f"unknown experiment: {experiment}")


def main():
    experiments = sys.argv[1:] or [EXPERIMENT]
    claims = load_json("afirmacoes.json")
    articles = load_json("colecao.json")
    for experiment in experiments:
        run_experiment(experiment, claims, articles)


if __name__ == "__main__":
    main()
