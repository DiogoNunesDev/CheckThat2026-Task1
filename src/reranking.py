import gc
import hashlib
import json
import os
import time
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoModelForSequenceClassification, AutoTokenizer

import evaluate
from bm25 import article_text
from evaluate import DEPTH, predictions, ranking_row
from evaluate import save_results as write_results

ROOT = Path(__file__).resolve().parents[1]
CHECKPOINT_DIR = ROOT / "results" / "checkpoints"

BGE_MODEL = "BAAI/bge-reranker-v2-m3"
QWEN_MODEL = "Qwen/Qwen3-Reranker-0.6B"
INSTRUCTION = "Given a social-media claim, retrieve the scientific paper it refers to."
PREFIX = (
    "<|im_start|>system\n"
    "Judge whether the Document meets the requirements based on the Query and the Instruct provided. "
    'Note that the answer can only be "yes" or "no".'
    "<|im_end|>\n<|im_start|>user\n"
)
SUFFIX = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
MAX_LENGTH = 512
QUERY_MAX_LENGTH = 256
TOP_K = 5
CLAIMS_PER_CHUNK = 64
# Pairs are sorted by length and grouped so that a batch holds about this many tokens.
BGE_BATCH_TOKENS = 16384
QWEN_BATCH_TOKENS = 8192
MAX_BATCH = 64
# What a score depends on, besides the query and the paper. A checkpoint row made with
# another scorer is computed again; change SCORING_VERSION when the scoring code changes.
SCORING_VERSION = 2
BGE_SCORER = f"{BGE_MODEL} v{SCORING_VERSION} {MAX_LENGTH}/{QUERY_MAX_LENGTH} logit"
QWEN_SCORER = (
    f"{QWEN_MODEL} v{SCORING_VERSION} {MAX_LENGTH}/{QUERY_MAX_LENGTH} {INSTRUCTION} log-odds float32"
)


def order_by_score(pubkeys, scores):
    """Higher score first. A tie keeps the order of the candidates, which is the C3
    ranking, rather than favouring smaller pubkeys."""
    return sorted(pubkeys, key=lambda pubkey: -scores[pubkey])


def collection_digest(documents):
    text = "\0".join(f"{pubkey}\t{documents[pubkey]}" for pubkey in sorted(documents))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def fingerprint(scorer, collection, query, candidates):
    """What a reranked row depends on: the scorer, the papers, the query and the
    candidates. A checkpoint row is reused only when all four are the same."""
    text = "\0".join((scorer, collection, query, ",".join(str(pubkey) for pubkey in candidates)))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def prepare_device():
    # The first stage leaves BGE-M3 loaded; it must leave the GPU before a reranker comes.
    import embeddings

    embeddings.unload()
    embeddings.limit_gpu_memory()
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32
    return device, dtype


def run_batches(tokenizer, features, forward, device, batch_tokens):
    """Score tokenised pairs, longest first, in batches of about batch_tokens tokens.

    Sorting by length removes most of the padding. The scores come back in the order of
    the pairs.
    """
    count = len(features["input_ids"])
    order = sorted(range(count), key=lambda i: len(features["input_ids"][i]), reverse=True)
    scores = [0.0] * count
    start = 0
    while start < count:
        longest = len(features["input_ids"][order[start]])
        size = max(1, min(MAX_BATCH, batch_tokens // longest))
        chosen = order[start : start + size]
        batch = tokenizer.pad(
            {key: [features[key][i] for i in chosen] for key in features},
            padding=True,
            return_tensors="pt",
        )
        batch = {key: value.to(device) for key, value in batch.items()}
        with torch.inference_mode():
            values = forward(batch).float().cpu().tolist()
        for i, value in zip(chosen, values):
            scores[i] = value
        start += size
    return scores


def read_checkpoint(path):
    """Rows already reranked. A line cut short by a stopped process is skipped."""
    done = {}
    if path is not None and path.exists():
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                done[row["id"]] = row
    return done


def rank_candidates(rows, articles, claims, score_pairs, checkpoint=None, scorer=""):
    """Rerank the candidate list of every row. The new order is kept up to DEPTH, so
    rank_100 says where the reranker put the gold paper among the candidates.

    Every chunk of claims is appended to the checkpoint file as it is finished, so a
    run that stops (a long test run takes hours) continues where it was, and a finished
    run is read back instead of being computed again. A checkpoint row is reused only
    if its fingerprint (scorer, papers, query, candidates) is that of the row now.
    """
    documents = {article["pubkey"]: article_text(article) for article in articles}
    queries = {claim["id"]: claim["text"] for claim in claims}
    collection = collection_digest(documents)
    keys = {
        row["id"]: fingerprint(scorer, collection, queries[row["id"]], predictions(row)) for row in rows
    }
    done = {
        claim_id: row
        for claim_id, row in read_checkpoint(checkpoint).items()
        if claim_id in keys and row.get("key") == keys[claim_id]
    }
    todo = [row for row in rows if row["id"] not in done]
    if done:
        print(f"  checkpoint: {len(done)} claims already reranked, {len(todo)} left", flush=True)
    if checkpoint is not None:
        checkpoint.parent.mkdir(parents=True, exist_ok=True)
        # A line cut short when the machine stopped must not swallow the next row.
        if checkpoint.exists() and checkpoint.stat().st_size:
            with open(checkpoint, "rb") as f:
                f.seek(-1, os.SEEK_END)
                ends_with_newline = f.read(1) == b"\n"
            if not ends_with_newline:
                with open(checkpoint, "a", encoding="utf-8") as f:
                    f.write("\n")
    started = time.time()
    for start in range(0, len(todo), CLAIMS_PER_CHUNK):
        chunk = todo[start : start + CLAIMS_PER_CHUNK]
        pairs = [
            (queries[row["id"]], documents[pubkey]) for row in chunk for pubkey in predictions(row)
        ]
        scores = score_pairs(pairs)
        position = 0
        finished = []
        for row in chunk:
            candidates = predictions(row)
            scored = dict(zip(candidates, scores[position : position + len(candidates)]))
            position += len(candidates)
            reranked = ranking_row(row, order_by_score(candidates, scored))
            reranked["key"] = keys[row["id"]]
            finished.append(reranked)
        for row in finished:
            done[row["id"]] = row
        # Hours of batches of every length fragment the cache; keep it from growing.
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        if checkpoint is not None:
            with open(checkpoint, "a", encoding="utf-8") as f:
                for row in finished:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
        count = start + len(chunk)
        elapsed = time.time() - started
        print(
            f"  {count}/{len(todo)} claims, {elapsed / 60:.1f} min, "
            f"{(len(todo) - count) * elapsed / count / 60:.0f} min left",
            flush=True,
        )
    return [{key: value for key, value in done[row["id"]].items() if key != "key"} for row in rows]


def shorten_queries(tokenizer, pairs):
    """Cut a claim longer than QUERY_MAX_LENGTH tokens, so the paper always keeps the
    rest of the 512 tokens; shorter claims are left exactly as they are."""
    queries = [query for query, _ in pairs]
    tokens = tokenizer(queries, add_special_tokens=False)["input_ids"]
    return [
        tokenizer.decode(ids[:QUERY_MAX_LENGTH]) if len(ids) > QUERY_MAX_LENGTH else query
        for query, ids in zip(queries, tokens)
    ]


def bge_scorer(model, tokenizer, device):
    def score(pairs):
        # Truncation then only ever cuts the paper ("only_second").
        queries = shorten_queries(tokenizer, pairs)
        features = tokenizer(
            queries,
            [document for _, document in pairs],
            truncation="only_second",
            max_length=MAX_LENGTH,
        )
        return run_batches(
            tokenizer,
            dict(features),
            lambda batch: model(**batch).logits.view(-1),
            device,
            BGE_BATCH_TOKENS,
        )

    return score


def qwen_scorer(model, tokenizer, device):
    prefix_tokens = tokenizer.encode(PREFIX, add_special_tokens=False)
    suffix_tokens = tokenizer.encode(SUFFIX, add_special_tokens=False)
    body_limit = MAX_LENGTH - len(prefix_tokens) - len(suffix_tokens)
    yes_id = tokenizer.convert_tokens_to_ids("yes")
    no_id = tokenizer.convert_tokens_to_ids("no")
    # The two rows of the output layer, in float32. The score is the log-odds of "yes",
    # log P(yes) - log P(no), which orders papers like P(yes). In float16, P(yes) rounds
    # to exactly 1.0 above 0.99976, and the many papers tied at 1.0 were then ordered by
    # pubkey.
    choice = model.lm_head.weight[[no_id, yes_id]].float()

    def forward(batch):
        hidden = model.model(**batch).last_hidden_state[:, -1, :].float()
        logits = hidden @ choice.T
        return logits[:, 1] - logits[:, 0]

    def score(pairs):
        queries = shorten_queries(tokenizer, pairs)
        texts = [
            f"<Instruct>: {INSTRUCTION}\n<Query>: {query}\n<Document>: {document}"
            for query, (_, document) in zip(queries, pairs)
        ]
        encoded = tokenizer(
            texts,
            padding=False,
            truncation=True,
            max_length=body_limit,
            return_attention_mask=False,
        )
        features = {"input_ids": [prefix_tokens + ids + suffix_tokens for ids in encoded["input_ids"]]}
        return run_batches(tokenizer, features, forward, device, QWEN_BATCH_TOKENS)

    return score


def checkpoint_path(name, split):
    folder = f"{evaluate.OUTPUT_FOLDER}-" if evaluate.OUTPUT_FOLDER else ""
    return CHECKPOINT_DIR / f"{folder}{split}-{name}.jsonl"


def finish(ranked, name, model_name, split, queries, instruction, save):
    # The checkpoint is kept: running the experiment again reads it back.
    if save:
        save_results(ranked, name, model_name, split, queries, instruction)
    return ranked


def rerank(rows, articles, claims, name, split="dev", queries="original + English translation", save=True):
    device, dtype = prepare_device()
    tokenizer = AutoTokenizer.from_pretrained(BGE_MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(BGE_MODEL, dtype=dtype).to(device)
    model.eval()
    scorer = bge_scorer(model, tokenizer, device)
    ranked = rank_candidates(rows, articles, claims, scorer, checkpoint_path(name, split), BGE_SCORER)
    del model
    return finish(ranked, name, BGE_MODEL, split, queries, None, save)


def rerank_qwen(rows, articles, claims, name, split="dev", queries="original + English translation", save=True):
    device, dtype = prepare_device()
    tokenizer = AutoTokenizer.from_pretrained(QWEN_MODEL, padding_side="left")
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(QWEN_MODEL, dtype=dtype).to(device)
    model.eval()
    scorer = qwen_scorer(model, tokenizer, device)
    ranked = rank_candidates(rows, articles, claims, scorer, checkpoint_path(name, split), QWEN_SCORER)
    del model
    return finish(ranked, name, QWEN_MODEL, split, queries, INSTRUCTION, save)


def save_results(rows, name, model_name, split="dev", queries=None, instruction=None):
    summary = {
        "model": model_name,
        "candidates": "C3",
        "depth": DEPTH,
        "max_length": MAX_LENGTH,
        "queries": queries,
        "top_k": TOP_K,
    }
    if instruction:
        summary["instruction"] = instruction
        summary["score"] = "log P(yes) - log P(no), float32"
    return write_results(summary, rows, name, split)
