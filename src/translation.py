import json
import os
from pathlib import Path

import torch
from transformers import MarianMTModel, MarianTokenizer

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "translations" / "claims.json"
MODELS = {
    "de": "Helsinki-NLP/opus-mt-de-en",
    "fr": "Helsinki-NLP/opus-mt-fr-en",
}
BATCH_SIZE = 16
MAX_LENGTH = 256


def load_cache():
    """Translations by claim id. Each entry keeps the source text and the model, so a
    translation is reused only for the same text and the same model."""
    if CACHE.exists():
        try:
            saved = json.loads(CACHE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return {}  # a file cut short when the machine stopped: translate again
        if isinstance(saved, dict):
            return saved
    return {}


def is_cached(cache, claim, model_name):
    entry = cache.get(claim["id"])
    return entry is not None and entry["source"] == claim["text"] and entry["model"] == model_name


def translate_texts(texts, model_name):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = MarianTokenizer.from_pretrained(model_name)
    model = MarianMTModel.from_pretrained(model_name).to(device)
    model.eval()
    results = []
    for start in range(0, len(texts), BATCH_SIZE):
        batch = texts[start : start + BATCH_SIZE]
        encoded = tokenizer(batch, return_tensors="pt", padding=True, truncation=True, max_length=MAX_LENGTH)
        encoded = {name: value.to(device) for name, value in encoded.items()}
        with torch.no_grad():
            generated = model.generate(**encoded, max_length=MAX_LENGTH)
        results.extend(tokenizer.batch_decode(generated, skip_special_tokens=True))
    return results


def translate(claims):
    """German and French claims in English. English claims are returned unchanged."""
    cache = load_cache()
    translated = [dict(claim) for claim in claims]
    changed = False
    for language, model_name in MODELS.items():
        indexes = [i for i, claim in enumerate(translated) if claim["language"] == language]
        missing = [i for i in indexes if not is_cached(cache, translated[i], model_name)]
        if missing:
            texts = translate_texts([translated[i]["text"] for i in missing], model_name)
            for i, text in zip(missing, texts):
                cache[translated[i]["id"]] = {"source": translated[i]["text"], "model": model_name, "text": text}
            changed = True
        for i in indexes:
            translated[i]["text"] = cache[translated[i]["id"]]["text"]
            translated[i]["query_language"] = "en"

    if changed:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        # Written beside the cache and then renamed, so the cache is never half written.
        temporary = CACHE.with_suffix(".tmp")
        temporary.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
        os.replace(temporary, CACHE)
    return translated


def join_original_and_translation(claims, translated):
    english = {claim["id"]: claim["text"] for claim in translated}
    combined = []
    for claim in claims:
        copy = dict(claim)
        if claim["language"] != "en":
            copy["text"] = f"{claim['text']} {english[claim['id']]}"
        combined.append(copy)
    return combined


def original_and_translation(claims):
    return join_original_and_translation(claims, translate(claims))
