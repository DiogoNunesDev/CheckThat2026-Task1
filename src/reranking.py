import gc
import json
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoModelForSequenceClassification, AutoTokenizer

from bm25 import article_text
from evaluate import evaluate_rankings, predictions, rank_of

ROOT = Path(__file__).resolve().parents[1]
RANKINGS_DIR = ROOT / "results" / "rankings"
METRICS_DIR = ROOT / "results" / "metrics"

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
BGE_BATCH_SIZE = 32
QWEN_BATCH_SIZE = 4
TOP_K = 5


def order_by_score(pubkeys, scores):
    return sorted(pubkeys, key=lambda pubkey: (-scores[pubkey], pubkey))


def pair_scores(model, tokenizer, pairs, device):
    scores = []
    for start in range(0, len(pairs), BGE_BATCH_SIZE):
        queries = [pair[0] for pair in pairs[start : start + BGE_BATCH_SIZE]]
        passages = [pair[1] for pair in pairs[start : start + BGE_BATCH_SIZE]]
        encoded = tokenizer(
            queries,
            passages,
            padding=True,
            truncation=True,
            max_length=MAX_LENGTH,
            return_tensors="pt",
        )
        encoded = {key: value.to(device) for key, value in encoded.items()}
        with torch.inference_mode():
            logits = model(**encoded).logits.view(-1)
        scores.extend(float(score) for score in logits.detach().cpu())
    return scores


def prepare_device():
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32
    return device, dtype


def rank_candidates(rows, articles, claims, score_pairs):
    documents = {article["pubkey"]: article_text(article) for article in articles}
    queries = {claim["id"]: claim["text"] for claim in claims}
    ranked = []
    for row in rows:
        candidates = predictions(row)
        pairs = [[queries[row["id"]], documents[pubkey]] for pubkey in candidates]
        scores = score_pairs(pairs)
        scored = dict(zip(candidates, scores))
        top = order_by_score(candidates, scored)[:TOP_K]
        ranked.append(
            {
                "id": row["id"],
                "language": row["language"],
                "pubkey": row["pubkey"],
                "rank": rank_of(row["pubkey"], top),
                "top5": top,
            }
        )
    return ranked


def rerank(rows, articles, claims, name):
    device, dtype = prepare_device()
    tokenizer = AutoTokenizer.from_pretrained(BGE_MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(BGE_MODEL, dtype=dtype).to(device)
    model.eval()
    ranked = rank_candidates(
        rows,
        articles,
        claims,
        lambda pairs: pair_scores(model, tokenizer, pairs, device),
    )
    save_results(evaluate_rankings(ranked), ranked, name, BGE_MODEL, BGE_BATCH_SIZE)
    return ranked


def qwen_scores(model, tokenizer, pairs, device, prefix_tokens, suffix_tokens, yes_id, no_id):
    body_limit = MAX_LENGTH - len(prefix_tokens) - len(suffix_tokens)
    scores = []
    for start in range(0, len(pairs), QWEN_BATCH_SIZE):
        batch = pairs[start : start + QWEN_BATCH_SIZE]
        texts = [
            f"<Instruct>: {INSTRUCTION}\n<Query>: {query}\n<Document>: {document}"
            for query, document in batch
        ]
        encoded = tokenizer(
            texts,
            padding=False,
            truncation=True,
            max_length=body_limit,
            return_attention_mask=False,
        )
        encoded["input_ids"] = [prefix_tokens + ids + suffix_tokens for ids in encoded["input_ids"]]
        padded = tokenizer.pad(encoded, padding=True, return_tensors="pt")
        padded = {key: value.to(device) for key, value in padded.items()}
        with torch.inference_mode():
            hidden = model.model(**padded).last_hidden_state[:, -1, :]
            selected = model.lm_head.weight[[no_id, yes_id]]
            choice = torch.nn.functional.linear(hidden, selected)
            probs = torch.nn.functional.log_softmax(choice, dim=1)[:, 1].exp()
        scores.extend(float(score) for score in probs.detach().cpu())
    return scores


def rerank_qwen(rows, articles, claims, name):
    device, dtype = prepare_device()
    tokenizer = AutoTokenizer.from_pretrained(QWEN_MODEL, padding_side="left")
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(QWEN_MODEL, dtype=dtype).to(device)
    model.eval()
    prefix_tokens = tokenizer.encode(PREFIX, add_special_tokens=False)
    suffix_tokens = tokenizer.encode(SUFFIX, add_special_tokens=False)
    yes_id = tokenizer.convert_tokens_to_ids("yes")
    no_id = tokenizer.convert_tokens_to_ids("no")
    ranked = rank_candidates(
        rows,
        articles,
        claims,
        lambda pairs: qwen_scores(
            model, tokenizer, pairs, device, prefix_tokens, suffix_tokens, yes_id, no_id
        ),
    )
    save_results(
        evaluate_rankings(ranked),
        ranked,
        name,
        QWEN_MODEL,
        QWEN_BATCH_SIZE,
        INSTRUCTION,
    )
    return ranked


def save_results(totals, rows, name, model_name, batch_size, instruction=None):
    RANKINGS_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    summary = {
        "model": model_name,
        "candidates": "C3",
        "depth": 100,
        "max_length": MAX_LENGTH,
        "batch_size": batch_size,
        "top_k": TOP_K,
        "split": "dev",
        "by_language": totals["by_language"],
        "mean": totals["mean"],
    }
    if instruction:
        summary["instruction"] = instruction
    with open(METRICS_DIR / f"{name}.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    with open(RANKINGS_DIR / f"{name}.jsonl", "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
