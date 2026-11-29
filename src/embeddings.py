import hashlib
import json
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from bm25 import article_text
from evaluate import evaluate_rankings, rank_of

ROOT = Path(__file__).resolve().parents[1]
RANKINGS_DIR = ROOT / "results" / "rankings"
METRICS_DIR = ROOT / "results" / "metrics"
CACHE_DIR = ROOT / "results" / "embeddings"

MODELS = {
    "e5-base": "intfloat/multilingual-e5-base",
    "e5-large": "intfloat/multilingual-e5-large",
    "bge-m3": "BAAI/bge-m3",
}
TOP_K = 5
MAX_LENGTH = 512
BATCH_SIZE = 32
BGE_BATCH_SIZE = 8


def add_prefix(text, model_name, role):
    if model_name.startswith("e5"):
        return f"{role}: {text}"
    return text


def top_pubkeys(scores, pubkeys, k=TOP_K):
    chosen = np.argpartition(-scores, k)[:k]
    chosen = sorted(chosen, key=lambda i: (-float(scores[i]), pubkeys[i]))
    return [pubkeys[i] for i in chosen]


def batch_size_for(model_name):
    if model_name == "bge-m3":
        return BGE_BATCH_SIZE
    return BATCH_SIZE


def encode(model, texts, batch_size):
    return model.encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        show_progress_bar=False,
    )


def cache_path(model_name, articles):
    if articles and "title" in articles[0]:
        return CACHE_DIR / f"{model_name}.npz"
    digest = hashlib.sha256()
    for article in articles:
        digest.update(str(article["pubkey"]).encode())
        digest.update(b"\0")
        digest.update(article_text(article).encode())
        digest.update(b"\0")
    return CACHE_DIR / f"{model_name}-{digest.hexdigest()[:12]}.npz"


def article_embeddings(model, model_name, articles):
    pubkeys = [article["pubkey"] for article in articles]
    path = cache_path(model_name, articles)
    if path.exists():
        saved = np.load(path)
        if saved["pubkey"].tolist() == pubkeys:
            return saved["embedding"]

    texts = [add_prefix(article_text(article), model_name, "passage") for article in articles]
    embeddings = encode(model, texts, batch_size_for(model_name))
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    np.savez(path, embedding=embeddings, pubkey=np.array(pubkeys))
    return embeddings


def search(model_name, claims, articles, name, fields=None, k=TOP_K, save=True):
    model = SentenceTransformer(MODELS[model_name])
    model.max_seq_length = MAX_LENGTH
    documents = article_embeddings(model, model_name, articles)
    dev_claims = [claim for claim in claims if claim["split"] == "dev"]
    queries = [add_prefix(claim["text"], model_name, "query") for claim in dev_claims]
    scores = encode(model, queries, batch_size_for(model_name)) @ documents.T
    pubkeys = [article["pubkey"] for article in articles]

    rows = []
    for claim, claim_scores in zip(dev_claims, scores):
        top = top_pubkeys(claim_scores, pubkeys, k)
        row = {
            "id": claim["id"],
            "language": claim["language"],
            "pubkey": claim["pubkey"],
            "rank": rank_of(claim["pubkey"], top),
            "top5": top[:TOP_K],
        }
        if k != TOP_K:
            row["top"] = top
        rows.append(row)

    totals = evaluate_rankings(rows)
    if save:
        save_results(model_name, totals, rows, name, fields)
    return rows


def save_results(model_name, totals, rows, name, fields=None):
    RANKINGS_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    summary = {
        "model": MODELS[model_name],
        "split": "dev",
        "fields": fields or ["title", "abstract"],
        "max_seq_length": MAX_LENGTH,
        "top_k": TOP_K,
        "by_language": totals["by_language"],
        "mean": totals["mean"],
    }
    with open(METRICS_DIR / f"{name}.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    with open(RANKINGS_DIR / f"{name}.jsonl", "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
