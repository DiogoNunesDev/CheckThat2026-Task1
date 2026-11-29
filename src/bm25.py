import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from evaluate import evaluate_rankings, rank_of

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
RANKINGS_DIR = ROOT / "results" / "rankings"
METRICS_DIR = ROOT / "results" / "metrics"

K1 = 1.5
B = 0.75
TOP_K = 5

WORD = re.compile(r"[^\W_]+", re.UNICODE)

STOPWORDS = {
    "en": set(
        """
        a an the and or of to in on for with by from at as is are was were be
        been being it this that these those we our they their you your not but
        if than then so into over after before about between its his her which
        who what when where how there have has had do does did can may will
        just also such other
        """.split()
    ),
    "de": set(
        """
        der die das den dem des ein eine einer einem einen und oder aber mit
        von zu zum zur auf fur für im in an aus bei nach uber über ist sind
        war waren wird werden nicht auch sich dass wie als nur noch schon wir
        sie ihr ihre einem
        """.split()
    ),
    "fr": set(
        """
        le la les un une des de du et ou mais avec dans sur pour par au aux en
        est sont ete été a ont ne pas plus que qui quoi dont ce cet cette ces
        il elle nous vous ils elles je tu se son sa ses leur leurs on y au
        """.split()
    ),
}


def tokenize(text, language):
    words = WORD.findall(text.lower())
    return [word for word in words if len(word) > 1 and word not in STOPWORDS[language]]


def article_text(article):
    if "text" in article and "title" not in article:
        return article["text"]
    return " ".join(part for part in (article["title"], article["abstract"]) if part)


class BM25:
    def __init__(self, articles):
        self.pubkeys = []
        self.doc_lengths = []
        self.inverted_index = defaultdict(list)
        doc_frequency = Counter()

        for article in articles:
            counts = Counter(tokenize(article_text(article), "en"))
            doc_id = len(self.pubkeys)
            self.pubkeys.append(article["pubkey"])
            self.doc_lengths.append(sum(counts.values()))
            doc_frequency.update(counts.keys())
            for term, freq in counts.items():
                self.inverted_index[term].append((doc_id, freq))

        self.num_docs = len(articles)
        self.avg_doc_length = sum(self.doc_lengths) / self.num_docs
        self.idf = {
            term: math.log((self.num_docs - freq + 0.5) / (freq + 0.5) + 1)
            for term, freq in doc_frequency.items()
        }

    def search(self, text, language, k=TOP_K):
        scores = {}
        for term in set(tokenize(text, language)):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for doc_id, freq in self.inverted_index[term]:
                length = self.doc_lengths[doc_id]
                denominator = freq + K1 * (1 - B + B * length / self.avg_doc_length)
                scores[doc_id] = scores.get(doc_id, 0.0) + idf * (freq * (K1 + 1) / denominator)

        best = sorted(
            scores,
            key=lambda doc_id: (-scores[doc_id], self.pubkeys[doc_id]),
        )[:k]
        return [self.pubkeys[doc_id] for doc_id in best]


def evaluate(index, claims, k=TOP_K):
    rows = []
    for claim in claims:
        query_language = claim.get("query_language", claim["language"])
        top = index.search(claim["text"], query_language, k)
        row = {
            "id": claim["id"],
            "language": claim["language"],
            "pubkey": claim["pubkey"],
            "rank": rank_of(claim["pubkey"], top),
            "top5": top[:TOP_K],
        }
        if k != TOP_K:
            row["top"] = top
        rows.append(row)
    return evaluate_rankings(rows), rows


def save_results(totals, rows, name="A1", fields=None):
    RANKINGS_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    summary = {
        "k1": K1,
        "b": B,
        "top_k": TOP_K,
        "split": "dev",
        "fields": fields or ["title", "abstract"],
        "tokenization": {
            "pattern": WORD.pattern,
            "lowercase": True,
            "min_length": 2,
            "query_terms": "unique",
            "article_stopwords": "en",
            "claim_stopwords": "query_language if set, otherwise the claim language",
            "tie_break": "higher score, then smaller pubkey",
        },
        "stopwords": {language: sorted(words) for language, words in STOPWORDS.items()},
        "by_language": totals["by_language"],
        "mean": totals["mean"],
    }
    with open(METRICS_DIR / f"{name}.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    with open(RANKINGS_DIR / f"{name}.jsonl", "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def run(articles, claims, name="A1", fields=None, k=TOP_K, save=True):
    dev_claims = [claim for claim in claims if claim["split"] == "dev"]
    index = BM25(articles)
    totals, rows = evaluate(index, dev_claims, k)
    if save:
        save_results(totals, rows, name, fields)
    return totals, rows


def main():
    with open(PROCESSED_DIR / "colecao.json", encoding="utf-8") as f:
        articles = json.load(f)
    with open(PROCESSED_DIR / "afirmacoes.json", encoding="utf-8") as f:
        claims = json.load(f)
    run(articles, claims)


if __name__ == "__main__":
    main()
