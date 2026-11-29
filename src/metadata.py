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
