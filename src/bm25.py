import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from evaluate import DEPTH, rank_of, ranking_row
from evaluate import save_results as write_results

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"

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
        self.doc_id = {pubkey: doc_id for doc_id, pubkey in enumerate(self.pubkeys)}
        self.idf = {
            term: math.log((self.num_docs - freq + 0.5) / (freq + 0.5) + 1)
            for term, freq in doc_frequency.items()
        }

    def accumulate(self, text, language):
        scores = {}
        for term in set(tokenize(text, language)):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for doc_id, freq in self.inverted_index[term]:
                length = self.doc_lengths[doc_id]
                denominator = freq + K1 * (1 - B + B * length / self.avg_doc_length)
                scores[doc_id] = scores.get(doc_id, 0.0) + idf * (freq * (K1 + 1) / denominator)
        return scores

    def search(self, text, language, k=TOP_K):
        scores = self.accumulate(text, language)
        best = sorted(
            scores,
            key=lambda doc_id: (-scores[doc_id], self.pubkeys[doc_id]),
        )[:k]
        return [self.pubkeys[doc_id] for doc_id in best]

    def scores_for(self, text, language, pubkeys):
        """BM25 of these papers. A paper that shares no query term scores 0."""
        scores = self.accumulate(text, language)
        return {pubkey: scores.get(self.doc_id[pubkey], 0.0) for pubkey in pubkeys}

    def fill(self, top, k=TOP_K):
        """Complete a list that has fewer than k papers with unmatched papers, smaller
        pubkey first, so that every claim has the 5 answers the official scorer needs.
        Only the final top 5 is filled: a filled paper must not enter the fusion."""
        top = list(top)
        if len(top) >= k:
            return top
        chosen = set(top)
        for pubkey in sorted(self.pubkeys):
            if len(top) == k:
                break
            if pubkey not in chosen:
                top.append(pubkey)
        return top


def evaluate(index, claims, k=TOP_K):
    rows = []
    for claim in claims:
        query_language = claim.get("query_language", claim["language"])
        top = index.search(claim["text"], query_language, max(k, DEPTH))
        row = ranking_row(claim, top, k)
        if len(row["top5"]) < TOP_K:
            row["top5"] = index.fill(row["top5"])
            row["rank"] = rank_of(claim["pubkey"], row["top5"])
        rows.append(row)
    return rows


def save_results(rows, name="A1", fields=None, split="dev"):
    summary = {
        "k1": K1,
        "b": B,
        "top_k": TOP_K,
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
    }
    return write_results(summary, rows, name, split)


def run(articles, claims, name="A1", fields=None, k=TOP_K, save=True, split="dev"):
    split_claims = [claim for claim in claims if claim["split"] == split]
    index = BM25(articles)
    rows = evaluate(index, split_claims, k)
    if save:
        save_results(rows, name, fields, split)
    return rows


def main():
    with open(PROCESSED_DIR / "colecao.json", encoding="utf-8") as f:
        articles = json.load(f)
    with open(PROCESSED_DIR / "afirmacoes.json", encoding="utf-8") as f:
        claims = json.load(f)
    run(articles, claims)


if __name__ == "__main__":
    main()
