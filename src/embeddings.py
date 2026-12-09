import gc
import hashlib
import os
import zipfile
from pathlib import Path

import numpy as np
import torch
from sentence_transformers import SentenceTransformer

from bm25 import article_text
from evaluate import DEPTH, ranking_row
from evaluate import save_results as write_results

ROOT = Path(__file__).resolve().parents[1]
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
# Share of the card's memory one process may use; the rest stays for Windows and
# other programs (see limit_gpu_memory).
GPU_SHARE = 0.8

_loaded = {}


def add_prefix(text, model_name, role):
    if model_name.startswith("e5"):
        return f"{role}: {text}"
    return text


def top_pubkeys(scores, pubkeys, k=TOP_K):
    """The k best papers, higher score first and smaller pubkey on a tie.

    Every paper tied with the k-th score is kept before sorting, so a tie at the
    boundary is also decided by the pubkey and not by the order of argpartition.
    """
    k = min(k, len(scores))
    if k == 0:
        return []
    threshold = np.partition(scores, len(scores) - k)[len(scores) - k]
    candidates = np.flatnonzero(scores >= threshold)
    chosen = sorted(candidates, key=lambda i: (-float(scores[i]), pubkeys[i]))[:k]
    return [pubkeys[i] for i in chosen]


def batch_size_for(model_name):
    if model_name == "bge-m3":
        return BGE_BATCH_SIZE
    return BATCH_SIZE


def limit_gpu_memory(share=GPU_SHARE):
    """Cap this process at `share` of the card's memory.

    On Windows the NVIDIA driver lets an allocation spill into system memory instead of
    failing, which makes the GPU many times slower; PyTorch then never learns that the
    card is full and keeps growing its cache. Under a cap it frees its cache first.
    A later call replaces the fraction. If the runtime refuses the change, the
    fraction already chosen stays, except when the usual cap itself cannot be set.
    """
    if torch.cuda.is_available():
        try:
            torch.cuda.set_per_process_memory_fraction(share)
        except RuntimeError:
            if share == GPU_SHARE:
                raise


def unload():
    """Free the GPU memory of the loaded model, before another model is loaded.

    sentence-transformers 6 links a model and its model card both ways, and that pair
    was never freed: dropping our reference left every model on the GPU, so the third
    one spilled into shared memory and encoded about 40 times slower. The weights are
    therefore moved to the CPU and the link is broken before the model is dropped.
    """
    for model in _loaded.values():
        model.to("cpu")
        card = getattr(model, "model_card_data", None)
        if getattr(card, "model", None) is model:
            card.model = None
    _loaded.clear()
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def load_model(model_name):
    """Keep one model in memory: the GPU has room for one at a time."""
    if model_name not in _loaded:
        unload()
        limit_gpu_memory()
        model = SentenceTransformer(MODELS[model_name])
        model.max_seq_length = MAX_LENGTH
        _loaded[model_name] = model
    return _loaded[model_name]


def encode(model, texts, batch_size):
    vectors = model.encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    # Batches of different lengths leave the cache fragmented; start the next call clean.
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return vectors


def cache_path(model_name, pubkeys, texts):
    """The cache name depends on the model, the length limit and every text, so a
    change to the cleaning or to the fields can never reuse old vectors."""
    digest = hashlib.sha256(f"{MODELS[model_name]}\0{MAX_LENGTH}\0".encode())
    for pubkey, text in zip(pubkeys, texts):
        digest.update(f"{pubkey}\0{text}\0".encode())
    return CACHE_DIR / f"{model_name}-{digest.hexdigest()[:12]}.npz"


def article_embeddings(model, model_name, articles):
    pubkeys = [article["pubkey"] for article in articles]
    texts = [add_prefix(article_text(article), model_name, "passage") for article in articles]
    path = cache_path(model_name, pubkeys, texts)
    if path.exists():
        try:
            # Opened here so that the file is closed even when np.load fails, or Windows
            # could not replace it below.
            with open(path, "rb") as f, np.load(f) as saved:
                if saved["pubkey"].tolist() == pubkeys:
                    return saved["embedding"]
        except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile):
            pass  # a file cut short when the machine stopped: encode again

    embeddings = encode(model, texts, batch_size_for(model_name))
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    # Written beside the cache and then renamed, so the cache is never half written.
    temporary = path.with_suffix(".tmp.npz")
    np.savez(temporary, embedding=embeddings, pubkey=np.array(pubkeys))
    os.replace(temporary, path)
    return embeddings


def score_candidates(model_name, claims, articles, candidates):
    """Cosine similarity of each claim with its own candidate papers.

    The vectors are the ones search() uses, so a score here is the score that placed
    the paper in the full-collection ranking.
    """
    model = load_model(model_name)
    documents = article_embeddings(model, model_name, articles)
    pubkey_index = {article["pubkey"]: index for index, article in enumerate(articles)}
    queries = [add_prefix(claim["text"], model_name, "query") for claim in claims]
    vectors = encode(model, queries, batch_size_for(model_name))
    scored = {}
    for claim, vector in zip(claims, vectors):
        pubkeys = candidates[claim["id"]]
        columns = [pubkey_index[pubkey] for pubkey in pubkeys]
        values = documents[columns] @ vector
        scored[claim["id"]] = {pubkey: float(value) for pubkey, value in zip(pubkeys, values)}
    return scored


def search(model_name, claims, articles, name=None, fields=None, k=TOP_K, save=True, split="dev"):
    model = load_model(model_name)
    documents = article_embeddings(model, model_name, articles)
    split_claims = [claim for claim in claims if claim["split"] == split]
    queries = [add_prefix(claim["text"], model_name, "query") for claim in split_claims]
    scores = encode(model, queries, batch_size_for(model_name)) @ documents.T
    pubkeys = [article["pubkey"] for article in articles]

    rows = [
        ranking_row(claim, top_pubkeys(claim_scores, pubkeys, max(k, DEPTH)), k)
        for claim, claim_scores in zip(split_claims, scores)
    ]
    if save:
        save_results(model_name, rows, name, fields, split)
    return rows


def save_results(model_name, rows, name, fields=None, split="dev"):
    summary = {
        "model": MODELS[model_name],
        "fields": fields or ["title", "abstract"],
        "max_seq_length": MAX_LENGTH,
        "top_k": TOP_K,
    }
    return write_results(summary, rows, name, split)
