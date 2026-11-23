import html
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

URL = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
MENTION = re.compile(r"@\w+")
HASHTAG = re.compile(r"#(\w+)")
HTML_TAG = re.compile(r"<[^>]+>")
THREAD = re.compile(r"\b\d+\s*/\s*n\b", re.IGNORECASE)
EMOJI = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0001F1E6-\U0001F1FF"
    "]",
    flags=re.UNICODE,
)
WHITESPACE = re.compile(r"\s+")
INVISIBLE = re.compile(r"[\u200b\u200c\u200d\ufeff]")
HYPHENS = str.maketrans(
    {
        "‐": "-",
        "‑": "-",
        "–": "-",
        "—": "-",
        "−": "-",
    }
)

FILES = {
    "en": [
        ("train", "en_train.json"),
        ("dev", "en_dev.json"),
        ("test", "final_en_test.json"),
    ],
    "de": [
        ("train", "de_train.json"),
        ("dev", "de_dev.json"),
        ("test", "final_de_test.json"),
    ],
    "fr": [
        ("train", "fr_train.json"),
        ("dev", "fr_dev.json"),
        ("test", "final_fr_test.json"),
    ],
}


def read_json(name):
    with open(RAW_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def write_json(name, records):
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    with open(PROCESSED_DIR / name, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)


def clean_text(text):
    if text is None:
        return ""
    text = html.unescape(str(text))
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(HYPHENS)
    text = INVISIBLE.sub("", text)
    text = HTML_TAG.sub(" ", text)
    text = URL.sub(" ", text)
    text = MENTION.sub(" ", text)
    text = HASHTAG.sub(r"\1", text)
    text = THREAD.sub(" ", text)
    text = EMOJI.sub(" ", text)
    text = WHITESPACE.sub(" ", text).strip()
    text = re.sub(r"(?<=\w) -(?=\w)", "-", text)
    return text


def join_article(article, include_authors=False, include_venue=False):
    parts = [article["title"], article["abstract"]]
    if include_authors:
        parts.append(article["authors"])
    if include_venue:
        parts.append(article["venue"])
    return " ".join(part for part in parts if part)


def write_representations(articles):
    base = []
    enriched = []
    for article in articles:
        base.append(
            {
                "pubkey": article["pubkey"],
                "text": join_article(article),
            }
        )
        enriched.append(
            {
                "pubkey": article["pubkey"],
                "text": join_article(
                    article, include_authors=True, include_venue=True
                ),
            }
        )
    write_json("colecao_base.json", base)
    write_json("colecao_enriquecida.json", enriched)
    return base, enriched


def preprocess_collection():
    articles = []
    for raw in read_json("collection_data.json"):
        articles.append(
            {
                "pubkey": raw["pubkey"],
                "title": clean_text(raw["title"]),
                "abstract": clean_text(raw["abstract"]),
                "venue": clean_text(raw["venue"]),
                "authors": clean_text(raw["authors"]),
            }
        )
    write_json("colecao.json", articles)
    base, enriched = write_representations(articles)
    return articles, base, enriched


def preprocess_claims():
    claims = []
    for language, splits in FILES.items():
        for split, name in splits:
            for raw in read_json(name):
                claims.append(
                    {
                        "id": f"{language}_{split}_{raw['index']}",
                        "index": raw["index"],
                        "language": language,
                        "split": split,
                        "pubkey": raw["pubkey"],
                        "text": clean_text(raw["text"]),
                    }
                )
    write_json("afirmacoes.json", claims)
    return claims


def main():
    preprocess_collection()
    preprocess_claims()


if __name__ == "__main__":
    main()
