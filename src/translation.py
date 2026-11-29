import json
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


def same_ids(saved, claims):
    if len(saved) != len(claims):
        return False
    return all(left["id"] == right["id"] for left, right in zip(saved, claims))


def translate_texts(texts, model_name):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = MarianTokenizer.from_pretrained(model_name)
    model = MarianMTModel.from_pretrained(model_name).to(device)
    model.eval()
    results = []
    for start in range(0, len(texts), BATCH_SIZE):
        batch = texts[start : start + BATCH_SIZE]
        encoded = tokenizer(batch, return_tensors="pt", padding=True, truncation=True, max_length=256)
        encoded = {name: value.to(device) for name, value in encoded.items()}
        with torch.no_grad():
            generated = model.generate(**encoded, max_length=256)
        results.extend(tokenizer.batch_decode(generated, skip_special_tokens=True))
    return results


def translate(claims):
    if CACHE.exists():
        saved = json.loads(CACHE.read_text(encoding="utf-8"))
        if same_ids(saved, claims):
            return saved

    translated = [dict(claim) for claim in claims]
    for language, model_name in MODELS.items():
        indexes = [i for i, claim in enumerate(translated) if claim["language"] == language]
        texts = translate_texts([translated[i]["text"] for i in indexes], model_name)
        for i, text in zip(indexes, texts):
            translated[i]["text"] = text
            translated[i]["query_language"] = "en"

    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(translated, ensure_ascii=False), encoding="utf-8")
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
