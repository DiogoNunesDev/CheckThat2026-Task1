FIELDS = {
    "B1": ["title", "abstract"],
    "B2": ["title", "abstract", "authors"],
    "B3": ["title", "abstract", "venue"],
    "B4": ["title", "abstract", "authors", "venue"],
}


def build(articles, experiment):
    fields = FIELDS[experiment]
    built = []
    for article in articles:
        text = " ".join(article[field] for field in fields if article[field])
        built.append({"pubkey": article["pubkey"], "text": text})
    return built


def author_names(authors):
    """Names only. The affiliation after the first comma is what made author text
    noisy for BM25, and a note such as "these authors contributed equally" is not a name."""
    names = []
    for piece in (authors or "").split(";"):
        name = piece.split(",")[0].split("&")[0].strip()
        if name and not name.lower().startswith("these authors"):
            names.append(name)
    return "; ".join(names)


def reranker_document(article):
    """Title, venue and author names before the abstract, each with a label.

    The reranker cuts the end of the text, so a field written after the abstract is
    dropped on a long paper. Written first, the same field is still there at 1024 tokens.
    """
    parts = [
        ("Title", article.get("title") or ""),
        ("Venue", article.get("venue") or ""),
        ("Authors", author_names(article.get("authors") or "")),
        ("Abstract", article.get("abstract") or ""),
    ]
    return "\n".join(f"{label}: {text}" for label, text in parts if text)
