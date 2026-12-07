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
# Only real markup counts as a tag. A bare "<[^>]+>" also matched text such as
# "p<0.001 ... OR>2", which deleted everything between the two signs: 283 spans
# (89 528 characters) in 168 abstracts. Tags are namespaced (mml:math, ns4:italic)
# or have one of the names found in the collection.
TAG_NAMES = (
    "a|abstract|b|bold|br|div|em|h[1-6]|i|inf|italic|li|ol|p|sc|scp|span|strong"
    "|sub|sup|title|titre|u|ul"
)
HTML_TAG = re.compile(
    rf"</?(?:[A-Za-z][\w.-]*:[A-Za-z][\w.-]*|(?:{TAG_NAMES}))(?:\s[^<>]*)?/?>",
    re.IGNORECASE,
)
# Subscripts are joined to the word they belong to: CO<sub>2</sub> becomes CO2, as
# claims write it, and not "CO 2", whose "2" BM25 drops.
SUBSCRIPT = re.compile(r"<sub>\s*([^<>]*?)\s*</sub>", re.IGNORECASE)
CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")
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


def mention_words(match):
    handle = match.group(0)[1:]
    if handle.lower() == "user":
        return " "
    return " " + CAMEL.sub(" ", handle).replace("_", " ") + " "


def clean_text(text, keep_mentions=False):
    """Clean a claim or a field of an article.

    With keep_mentions, an @handle becomes its words (@TheLancet becomes "The Lancet")
    instead of being removed. The anonymised @user is removed in both cases.
    """
    if text is None:
        return ""
    text = html.unescape(str(text))
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(HYPHENS)
    text = INVISIBLE.sub("", text)
    text = SUBSCRIPT.sub(r"\1", text)
    text = HTML_TAG.sub(" ", text)
    text = URL.sub(" ", text)
    text = MENTION.sub(mention_words if keep_mentions else " ", text)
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
                        "text_mentions": clean_text(raw["text"], keep_mentions=True),
                    }
                )
    write_json("afirmacoes.json", claims)
    return claims


def main():
    preprocess_collection()
    preprocess_claims()


if __name__ == "__main__":
    main()
