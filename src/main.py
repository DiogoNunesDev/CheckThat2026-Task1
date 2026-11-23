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

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"


def load_json(name):
    with open(PROCESSED_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def run_experiment(experiment, claims, articles):
    if experiment == "A1":
        bm25.run(articles, claims)
    elif experiment == "A2":
        embeddings.search("e5-base", claims, articles)
    elif experiment == "A3":
        embeddings.search("e5-large", claims, articles)
    elif experiment == "A4":
        embeddings.search("bge-m3", claims, articles)
    elif experiment == "A5":
        bm25.run(articles, translation.translate(claims), "bm25_A5")
    elif experiment == "A6":
        embeddings.search("e5-large", translation.translate(claims), articles)
    elif experiment == "A7":
        embeddings.search("e5-large", translation.translate(claims), articles)
    elif experiment in metadata.FIELDS:
        built = metadata.build(articles, experiment)
        bm25.run(built, claims, f"bm25_{experiment}", metadata.FIELDS[experiment])
    elif experiment == "C3":
        semantic = embeddings.search("bge-m3", claims, articles)
        _, lexical = bm25.run(articles, claims, "bm25_dev")
        hybrid.combine(lexical, semantic)
    elif experiment == "C4":
        reranking.rerank(None, "C4")
    elif experiment == "C5":
        reranking.rerank(None, "C5")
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
