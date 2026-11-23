FIELDS = {
    "B1": ["title"],
    "B2": ["title", "abstract"],
    "B3": ["title", "abstract", "venue"],
    "B4": ["title", "abstract", "venue", "authors"],
}


def build(articles, experiment):
    fields = FIELDS[experiment]
    built = []
    for article in articles:
        text = " ".join(article[field] for field in fields if article[field])
        built.append({"pubkey": article["pubkey"], "text": text})
    return built
