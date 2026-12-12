"""Analysis of retrieval errors.

    python src/error_analysis.py                # dev split
    python src/error_analysis.py --split test

Reads the rankings in results/rankings (and the cleaned data), and writes
results/analysis/<split>/summary.md (every table), results/analysis/<split>/*.json and
the figures in results/figures/<split>/. The examples file quotes claims and papers:
it is ignored by git, because the dataset may not be shared.

Statistics. Claims about the same paper are not independent (the English dev set has
about five claims per paper), so the unit of resampling is the gold paper inside each
language: confidence intervals come from a cluster bootstrap, and paired differences are
tested with a cluster sign-flip permutation test, both on the unweighted mean of the
three languages, as in the official score. p-values are Holm-corrected within each block.
"""

import argparse
import json
import math
import random
import re
from collections import Counter
from pathlib import Path

import numpy as np

from bm25 import tokenize
from evaluate import LANGUAGES, RANKINGS_DIR, read_jsonl

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
TRANSLATIONS = ROOT / "data" / "translations" / "claims.json"
ANALYSIS_DIR = ROOT / "results" / "analysis"
FIGURES_DIR = ROOT / "results" / "figures"

BOOTSTRAP = 2000
PERMUTATIONS = 10000
SEED = 13
DEPTHS = (1, 2, 3, 5, 10, 20, 30, 50, 100)
# Where the gold paper is in a ranking of the 100 candidates; ">100" is outside them.
BUCKETS = ("1", "2-5", "6-20", "21-100", ">100")

NAMES = {
    "A1": "BM25",
    "A2": "mE5-base",
    "A3": "mE5-large",
    "A4": "BGE-M3",
    "A5": "BM25 + MT",
    "A6": "BGE-M3 + MT",
    "A7": "BGE-M3 orig.+MT",
    "B1": "BM25 T+A",
    "B2": "BM25 +autores",
    "B3": "BM25 +revista",
    "B4": "BM25 +autores+revista",
    "B1m": "BM25 T+A, @ mantidas",
    "B2m": "BM25 +autores, @ mantidas",
    "B3m": "BM25 +revista, @ mantidas",
    "B4m": "BM25 +autores+revista, @ mantidas",
    "B2t": "BM25 + MT +autores",
    "B3t": "BM25 + MT +revista",
    "B4t": "BM25 + MT +autores+revista",
    "C1": "BM25 + MT",
    "C2": "BGE-M3 orig.+MT",
    "C3": "RRF (C1+C2)",
    "C4": "C3 + bge-reranker",
    "C4-en": "C3 + bge-reranker (consulta EN)",
    "C5": "C3 + Qwen3-Reranker",
    "C5-en": "C3 + Qwen3-Reranker (consulta EN)",
    "C6": "C3 + Qwen3-Reranker-4B",
    "C7": "C3 + Qwen3-Reranker, 1024 tokens",
    "C8": "C7 + revista e autores",
    "C9": "soma ponderada de C1, C2 e Qwen3",
}
for block in ("B1", "B2", "B3", "B4", "B1m", "B2m", "B3m", "B4m"):
    NAMES[f"{block}-bge"] = NAMES[block].replace("BM25", "BGE-M3")
for block in ("B2t", "B3t", "B4t"):
    NAMES[f"{block}-bge"] = NAMES[block].replace("BM25 + MT", "BGE-M3 orig.+MT")

COMPARISONS = {
    "PI1": [
        ("A2", "A1"), ("A3", "A1"), ("A4", "A1"), ("A3", "A2"), ("A4", "A3"),
        ("A5", "A1"), ("A6", "A4"), ("A7", "A4"), ("A7", "A6"), ("A7", "A5"),
    ],
    "PI2": [
        ("B2", "B1"), ("B3", "B1"), ("B4", "B1"),
        ("B2-bge", "B1-bge"), ("B3-bge", "B1-bge"), ("B4-bge", "B1-bge"),
    ],
    # The same field sets with the @handles kept, each against the same set without them.
    "PI2 @": [
        ("B1m", "B1"), ("B2m", "B2"), ("B3m", "B3"), ("B4m", "B4"),
        ("B1m-bge", "B1-bge"), ("B2m-bge", "B2-bge"), ("B3m-bge", "B3-bge"), ("B4m-bge", "B4-bge"),
    ],
    # The field sets with the claims of C1 and C2 (B1t would be C1 and C2 themselves).
    "PI2 MT": [
        ("B2t", "C1"), ("B3t", "C1"), ("B4t", "C1"),
        ("B2t-bge", "C2"), ("B3t-bge", "C2"), ("B4t-bge", "C2"),
    ],
    # C4-en against C3 and C5 against C4-en: does bge-reranker help once its query is
    # English only, and is Qwen3 still better than bge-reranker with that query?
    "PI3": [
        ("C3", "C1"), ("C3", "C2"), ("C4", "C3"), ("C5", "C3"), ("C5", "C4"),
        ("C4-en", "C4"), ("C5-en", "C5"), ("C4-en", "C3"), ("C5", "C4-en"),
    ],
    # The variants run after C1-C5 had been analysed: a longer reranker context (C7), venue and
    # author names in the reranker's text (C8), a weighted sum of the three scores (C9) and the
    # 4B reranker (C6). Only C9 was run on test, so there the family has one comparison.
    "Variantes": [
        ("C7", "C5"), ("C8", "C7"), ("C8", "C5"), ("C9", "C5"), ("C6", "C5"), ("C6", "C9"),
    ],
}

# Series colours and markers, and the greys for text, grid lines and axes.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
MARKERS = ["o", "s", "^", "D", "v"]
# A system keeps its colour and marker in every figure; an -en variant has the colour of its
# reranker, hatched. Systems drawn side by side never get a pair that colour-blind readers
# confuse (orange-pink, green-pink, yellow-orange). C5 is blue, which stands apart from all four.
SYSTEM_STYLE = {"C5": 0, "C5-en": 0, "A5": 1, "C1": 1, "A7": 2, "C2": 2, "C3": 3, "C4": 4, "C4-en": 4}
INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"


# ----------------------------------------------------------------------------- data


def load_claims(split):
    with open(PROCESSED_DIR / "afirmacoes.json", encoding="utf-8") as f:
        return {claim["id"]: claim for claim in json.load(f) if claim["split"] == split}


def load_articles():
    with open(PROCESSED_DIR / "colecao.json", encoding="utf-8") as f:
        return {article["pubkey"]: article for article in json.load(f)}


def english_texts(claims):
    """The English text of every claim: the claim itself, or its machine translation."""
    cache = {}
    if TRANSLATIONS.exists():
        cache = json.loads(TRANSLATIONS.read_text(encoding="utf-8"))
        if not isinstance(cache, dict):  # the old cache format, a list without sources
            cache = {}
    texts = {}
    for claim_id, claim in claims.items():
        if claim["language"] == "en":
            texts[claim_id] = claim["text"]
        else:
            entry = cache.get(claim_id)
            if entry and entry["source"] == claim["text"]:
                texts[claim_id] = entry["text"]
    return texts


def load_runs(split, ids):
    folder = RANKINGS_DIR if split == "dev" else RANKINGS_DIR / split
    runs = {}
    # Each system before its variants: B1, B1-bge, B1m, ..., C4, C4-en (a plain sort of the
    # file names puts "B1-bge.jsonl" before "B1.jsonl").
    for path in sorted(folder.glob("*.jsonl"), key=lambda path: (path.stem.split("-")[0], path.stem)):
        rows = {row["id"]: row for row in read_jsonl(path)}
        if set(rows) == ids:
            runs[path.stem] = rows
    return runs


def reciprocal_ranks(run, order):
    return np.array([1 / run[i]["rank"] if run[i]["rank"] else 0.0 for i in order])


# ----------------------------------------------------------------------- statistics


class Clusters:
    """Claims grouped by language and by gold paper, for resampling."""

    def __init__(self, claims, order):
        self.order = order
        self.languages = {}
        for language in LANGUAGES:
            members = [i for i, claim_id in enumerate(order) if claims[claim_id]["language"] == language]
            if not members:
                continue
            papers = sorted({claims[order[i]]["pubkey"] for i in members})
            index = {pubkey: k for k, pubkey in enumerate(papers)}
            cluster = np.array([index[claims[order[i]]["pubkey"]] for i in members])
            self.languages[language] = (np.array(members), cluster, len(papers))

    def sums(self, values, language):
        members, cluster, count = self.languages[language]
        return np.bincount(cluster, weights=values[members], minlength=count), np.bincount(
            cluster, minlength=count
        )

    def bootstrap(self, values, seed=SEED):
        """Mean by language and their unweighted mean, each with a 95% interval."""
        rng = np.random.default_rng(seed)
        result, samples = {}, []
        for language in self.languages:
            sums, counts = self.sums(values, language)
            draw = rng.integers(0, len(sums), size=(BOOTSTRAP, len(sums)))
            means = sums[draw].sum(axis=1) / counts[draw].sum(axis=1)
            samples.append(means)
            result[language] = interval(sums.sum() / counts.sum(), means)
        macro = np.mean(samples, axis=0)
        point = np.mean([result[language]["mean"] for language in self.languages])
        result["macro"] = interval(point, macro)
        return result

    def permutation_test(self, first, second, seed=SEED):
        """Two-sided paired test of the difference of the unweighted language mean.

        Under the null hypothesis the two systems are exchangeable for every paper, so
        the sign of a paper's summed difference is flipped at random.
        """
        rng = np.random.default_rng(seed)
        difference = first - second
        observed, permuted = [], []
        for language in self.languages:
            sums, counts = self.sums(difference, language)
            total = counts.sum()
            observed.append(sums.sum() / total)
            signs = rng.choice((-1.0, 1.0), size=(PERMUTATIONS, len(sums)))
            permuted.append(signs @ sums / total)
        observed = float(np.mean(observed))
        permuted = np.mean(permuted, axis=0)
        p = (1 + np.sum(np.abs(permuted) >= abs(observed) - 1e-12)) / (PERMUTATIONS + 1)
        return observed, float(p)


def interval(point, samples):
    low, high = np.percentile(samples, [2.5, 97.5])
    return {"mean": float(point), "low": float(low), "high": float(high)}


def holm(pvalues):
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted, running = [0.0] * len(pvalues), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvalues) - rank) * pvalues[i]))
        adjusted[i] = running
    return adjusted


# ------------------------------------------------------------------------- analyses


def metric_table(runs, order, clusters, claims):
    table = {}
    for name, run in runs.items():
        rr = reciprocal_ranks(run, order)
        by_language = {}
        for language in clusters.languages:
            rows = [run[i] for i in order if claims[i]["language"] == language]
            ranks = [row["rank"] for row in rows]
            by_language[language] = {
                "mrr": float(np.mean([1 / r if r else 0.0 for r in ranks])),
                "recall": float(np.mean([1.0 if r else 0.0 for r in ranks])),
                "ndcg": float(np.mean([1 / math.log2(r + 1) if r else 0.0 for r in ranks])),
            }
        table[name] = {"by_language": by_language, "ci": clusters.bootstrap(rr)}
    return table


def significance(runs, order, clusters):
    results = {}
    for block, pairs in COMPARISONS.items():
        rows = []
        for first, second in pairs:
            if first in runs and second in runs:
                delta, p = clusters.permutation_test(
                    reciprocal_ranks(runs[first], order), reciprocal_ranks(runs[second], order)
                )
                rows.append({"system": first, "baseline": second, "delta": delta, "p": p})
        for row, adjusted in zip(rows, holm([row["p"] for row in rows])):
            row["p_holm"] = adjusted
        results[block] = rows
    return results


def lexical_overlap(claims, articles, english):
    """Share of the claim's content words (in English) that occur in the gold paper."""
    overlap = {}
    for claim_id, claim in claims.items():
        text = english.get(claim_id)
        if text is None:
            continue
        words = set(tokenize(text, "en"))
        article = articles[claim["pubkey"]]
        paper = set(tokenize(f"{article['title']} {article['abstract']}", "en"))
        overlap[claim_id] = len(words & paper) / len(words) if words else 0.0
    return overlap


def overlap_analysis(runs, claims, overlap, systems=("A1", "A5", "A4", "A7", "C3", "C5")):
    """MRR@5 by quartile of lexical overlap, inside each language."""
    result = {"quartiles": {}, "mrr": {}, "spearman": {}}
    from scipy.stats import spearmanr

    for language in LANGUAGES:
        ids = [i for i in overlap if claims[i]["language"] == language]
        if not ids:
            continue
        values = np.array([overlap[i] for i in ids])
        edges = np.quantile(values, [0.25, 0.5, 0.75])
        # "left": a value equal to an edge goes to the lower quartile, so the many claims
        # with no word in common stay in Q1 even when they are a quarter or more.
        bucket = np.searchsorted(edges, values, side="left")
        result["quartiles"][language] = {
            "edges": [float(edge) for edge in edges],
            "sizes": [int(np.sum(bucket == q)) for q in range(4)],
            "median_overlap": float(np.median(values)),
        }
        for name in systems:
            if name not in runs:
                continue
            rr = reciprocal_ranks(runs[name], ids)
            result["mrr"].setdefault(name, {})[language] = [
                float(rr[bucket == q].mean()) if np.any(bucket == q) else None for q in range(4)
            ]
            # A system that gets no claim of a language right has no correlation to report.
            rho = None if np.all(rr == rr[0]) else float(spearmanr(values, rr).statistic)
            result["spearman"].setdefault(name, {})[language] = rho
    return result


def complementarity(runs, order, claims, pairs=(("C1", "C2"), ("A1", "A4"), ("C3", "C5"))):
    result = {}
    for first, second in pairs:
        if first not in runs or second not in runs:
            continue
        rows = {}
        for language in LANGUAGES:
            ids = [i for i in order if claims[i]["language"] == language]
            if not ids:
                continue
            a, b = reciprocal_ranks(runs[first], ids), reciprocal_ranks(runs[second], ids)
            hit_a, hit_b = a > 0, b > 0
            rows[language] = {
                "both": int(np.sum(hit_a & hit_b)),
                f"only_{first}": int(np.sum(hit_a & ~hit_b)),
                f"only_{second}": int(np.sum(~hit_a & hit_b)),
                "neither": int(np.sum(~hit_a & ~hit_b)),
                "oracle_mrr": float(np.maximum(a, b).mean()),
                f"mrr_{first}": float(a.mean()),
                f"mrr_{second}": float(b.mean()),
            }
        result[f"{first} vs {second}"] = rows
    return result


LINK_WORDS = {"of", "the", "and", "in", "on", "for", "&"}
NOT_ACRONYMS = {"ONE", "USA", "WHO", "THE", "AND", "NEW"}


def venue_patterns(venue):
    """How a claim can name a venue: its full name (any case), the acronym of its words
    (New England Journal of Medicine -> NEJM, Proceedings of the National Academy of
    Sciences -> PNAS), an acronym inside the name (MMWR, BMJ, JAMA, PLOS), or a one-word
    name as written (Science, Nature, medRxiv). Acronyms and one-word names are matched
    with their case, between non-letters, so "ONE" never matches "hormone"."""
    venue = re.sub(r"\(.*?\)", " ", venue)
    words = re.findall(r"[A-Za-z]+", venue)
    patterns = []
    if len(words) >= 2:
        patterns.append(re.compile(r"(?<![A-Za-z])" + r"\s+".join(map(re.escape, words)) + r"(?![A-Za-z])", re.I))
        if words[0].lower() == "the" and len(words) == 2:
            patterns.append(re.compile(rf"(?<![A-Za-z]){re.escape(words[1])}(?![A-Za-z])"))
        initials = "".join(word[0] for word in words if word.lower() not in LINK_WORDS).upper()
        if len(initials) >= 3 and initials not in NOT_ACRONYMS:
            patterns.append(re.compile(rf"(?<![A-Za-z]){initials}(?![A-Za-z])"))
    for word in words:
        if word.isupper() and len(word) >= 3 and word not in NOT_ACRONYMS:
            # A long acronym may follow other capitals, as in the handle @CDCMMWR.
            before = "(?<![a-z])" if len(word) >= 4 else "(?<![A-Za-z])"
            patterns.append(re.compile(rf"{before}{word}(?![A-Za-z])"))
    if len(words) == 1:
        flags = re.I if "rxiv" in words[0].lower() else 0
        patterns.append(re.compile(rf"(?<![A-Za-z]){re.escape(words[0])}(?![A-Za-z])", flags))
    return patterns


def mentions_venue(text, venue):
    return any(pattern.search(text) for pattern in venue_patterns(venue))


def word_filters(articles):
    """A capitalised word of the claim found in the gold paper's authors field is a cue
    only if it is rare in titles and abstracts (< 0.5% of papers) and not a word that most
    affiliations share, such as Department or University (< 5% of authors fields)."""
    in_text, in_authors = Counter(), Counter()
    for article in articles.values():
        in_text.update(set(tokenize(f"{article['title']} {article['abstract']}", "en")))
        in_authors.update(set(re.findall(r"[^\W\d_]{4,}", article["authors"])))
    text_limit, authors_limit = 0.005 * len(articles), 0.05 * len(articles)
    return lambda word: in_text[word.lower()] < text_limit and in_authors[word] < authors_limit


def mentions_authors(text, authors, is_cue_word):
    author_words = set(re.findall(r"[^\W\d_]{4,}", authors))
    for word in re.findall(r"(?<![^\W\d_])[A-Z][^\W\d_]{3,}(?![^\W\d_])", text):
        if word in author_words and is_cue_word(word):
            return True
    return False


def metadata_analysis(runs, claims, articles):
    """For claims that name the gold venue or one of its authors (or institutions), how
    much do the metadata fields help, compared with the claims that do not?"""
    is_cue_word = word_filters(articles)
    cues = {}
    for claim_id, claim in claims.items():
        article = articles[claim["pubkey"]]
        cues[claim_id] = {
            "venue": mentions_venue(claim["text"], article["venue"]),
            "venue_with_mentions": mentions_venue(claim["text_mentions"], article["venue"]),
            "authors": mentions_authors(claim["text"], article["authors"], is_cue_word),
            "authors_with_mentions": mentions_authors(claim["text_mentions"], article["authors"], is_cue_word),
        }
    counts = {}
    for language in LANGUAGES:
        ids = [i for i in cues if claims[i]["language"] == language]
        if ids:
            counts[language] = {key: int(sum(cues[i][key] for i in ids)) for key in cues[ids[0]]}
            counts[language]["n"] = len(ids)

    def mean(run, ids):
        return float(reciprocal_ranks(run, ids).mean()) if ids else None

    # "with" and "without" pool the languages, so they mostly describe English; the
    # comparison that holds the language fixed is the one inside "by_language".
    subsets = {}
    for cue, systems in (
        ("venue", ("B1", "B3", "C1", "B3t", "B1-bge", "B3-bge", "C2", "B3t-bge")),
        ("venue_with_mentions", ("B1", "B3", "B1m", "B3m", "B1-bge", "B3-bge", "B1m-bge", "B3m-bge")),
        ("authors", ("B1", "B2", "C1", "B2t", "B1-bge", "B2-bge", "C2", "B2t-bge")),
        ("authors_with_mentions", ("B1", "B2", "B1m", "B2m", "B1-bge", "B2-bge", "B1m-bge", "B2m-bge")),
    ):
        groups = {}
        for language in LANGUAGES:
            ids = [i for i in cues if claims[i]["language"] == language]
            groups[language] = (
                [i for i in ids if cues[i][cue]],
                [i for i in ids if not cues[i][cue]],
            )
        with_cue = [i for language in LANGUAGES for i in groups[language][0]]
        without = [i for language in LANGUAGES for i in groups[language][1]]
        subsets[cue] = {
            "n_with": len(with_cue),
            "n_without": len(without),
            "n_with_by_language": {language: len(groups[language][0]) for language in LANGUAGES},
            "mrr": {},
        }
        for name in systems:
            if name in runs:
                subsets[cue]["mrr"][name] = {
                    "with": mean(runs[name], with_cue),
                    "without": mean(runs[name], without),
                    "by_language": {
                        language: {"with": mean(runs[name], yes), "without": mean(runs[name], no)}
                        for language, (yes, no) in groups.items()
                    },
                }
    return {"counts": counts, "subsets": subsets}, cues


def truncation(articles):
    """Share of papers longer than BGE-M3's 512 tokens for each field set, and share of
    B4 papers whose venue starts after token 512 and is therefore never read."""
    from transformers import AutoTokenizer

    from metadata import FIELDS, build

    tokenizer = AutoTokenizer.from_pretrained("BAAI/bge-m3")
    listed = list(articles.values())
    limit = 510  # 512 minus the two special tokens
    result = {}
    for block in FIELDS:
        texts = [article["text"] for article in build(listed, block)]
        lengths = [len(ids) for ids in tokenizer(texts, add_special_tokens=False)["input_ids"]]
        result[block] = {
            "over_512": float(np.mean([length > limit for length in lengths])),
            "median_tokens": float(np.median(lengths)),
        }
    before_venue = [
        len(ids)
        for ids in tokenizer(
            [article["text"] for article in build(listed, "B2")], add_special_tokens=False
        )["input_ids"]
    ]
    result["B4"]["venue_cut"] = float(np.mean([length >= limit for length in before_venue]))
    authors_start = [
        len(ids)
        for ids in tokenizer(
            [article["text"] for article in build(listed, "B1")], add_special_tokens=False
        )["input_ids"]
    ]
    result["B2"]["authors_cut"] = float(np.mean([length >= limit for length in authors_start]))
    return result


def reranking_analysis(runs, order, claims):
    result = {"recall_at": {}, "transitions": {}, "failures": {}}
    for name in ("C1", "C2", "C3", "C4", "C4-en", "C5", "C5-en"):
        if name not in runs or "rank_100" not in next(iter(runs[name].values())):
            continue
        per_language = {}
        for language in LANGUAGES:
            ids = [i for i in order if claims[i]["language"] == language]
            if ids:
                ranks = [runs[name][i]["rank_100"] for i in ids]
                per_language[language] = {
                    str(depth): float(np.mean([bool(r) and r <= depth for r in ranks])) for depth in DEPTHS
                }
        per_language["macro"] = {
            str(depth): float(np.mean([per_language[lang][str(depth)] for lang in per_language]))
            for depth in DEPTHS
        }
        result["recall_at"][name] = per_language

    def bucket(rank):
        if not rank:
            return ">100"
        if rank == 1:
            return "1"
        if rank <= 5:
            return "2-5"
        if rank <= 20:
            return "6-20"
        return "21-100"

    def has_depth(name):
        return name in runs and all("rank_100" in row for row in runs[name].values())

    if has_depth("C3"):
        for name in ("C4", "C4-en", "C5", "C5-en"):
            if not has_depth(name):
                continue
            matrix = Counter()
            wins = Counter()
            for i in order:
                before, after = runs["C3"][i], runs[name][i]
                matrix[(bucket(before["rank_100"]), bucket(after["rank_100"]))] += 1
                old = 1 / before["rank"] if before["rank"] else 0.0
                new = 1 / after["rank"] if after["rank"] else 0.0
                key = "better" if new > old else "worse" if new < old else "same"
                wins[(claims[i]["language"], key)] += 1
            # Nested and in reading order: the position in C3, then the position after reranking.
            result["transitions"][name] = {
                "matrix": {a: {b: matrix[(a, b)] for b in BUCKETS} for a in BUCKETS},
                "wins": {
                    language: {key: wins[(language, key)] for key in ("better", "same", "worse")}
                    for language in LANGUAGES
                    if any((language, key) in wins for key in ("better", "same", "worse"))
                },
            }
            misses = [i for i in order if not runs[name][i]["rank"]]
            first_stage = sum(1 for i in misses if not runs["C3"][i]["rank_100"])
            result["failures"][name] = {
                "misses": len(misses),
                "gold_not_in_candidates": first_stage,
                "gold_in_candidates_ranked_below_5": len(misses) - first_stage,
            }
    return result


def examples(runs, claims, articles, english, overlap, cues, count_by_language=None, seed=SEED):
    """Failures of the best system, for reading: claim, gold paper and the paper put first."""
    count_by_language = count_by_language or {"en": 20, "de": 10, "fr": 10}
    system = "C5" if "C5" in runs else max(runs, key=lambda name: name)
    rng = random.Random(seed)
    lines = [
        f"# Falhas de {system} (amostra aleatória, semente {seed})",
        "",
        "Categorias (uma principal por falha):",
        "",
        "1. **Tema certo, artigo errado**: o 1.º devolvido trata do mesmo assunto (outro estudo, revisão, comentário).",
        "2. **Afirmação vaga**: sem pormenores que identifiquem um artigo em particular.",
        "3. **Pista de metadados ignorada**: a afirmação nomeia a revista, um autor ou uma instituição do artigo certo.",
        "4. **Números ou entidades**: a afirmação cita valores, doses ou nomes que estão no resumo certo.",
        "5. **Tradução**: a tradução perdeu ou trocou o termo que decidia (só DE/FR).",
        "6. **Fora dos candidatos**: o artigo certo não está nos 100 de C3 (falha da primeira fase).",
        "7. **Descida na reordenação**: estava no top 5 de C3 e o reranker desceu-o.",
        "8. **Anotação duvidosa**: o artigo certo não parece corresponder à afirmação.",
        "",
    ]
    for language, count in count_by_language.items():
        misses = sorted(i for i in runs[system] if claims[i]["language"] == language and not runs[system][i]["rank"])
        for claim_id in rng.sample(misses, min(count, len(misses))):
            claim, row = claims[claim_id], runs[system][claim_id]
            gold, first = articles[claim["pubkey"]], articles[row["top5"][0]]
            c3 = runs.get("C3", {}).get(claim_id, {})
            lines += [
                f"## {claim_id}",
                f"- **Afirmação:** {claim['text']}",
            ]
            if language != "en" and english.get(claim_id):
                lines.append(f"- **Tradução:** {english[claim_id]}")
            lines += [
                f"- **Artigo certo** ({gold['venue']}): {gold['title']}",
                f"- **1.º devolvido** ({first['venue']}): {first['title']}",
                f"- Posição do certo: C3 {c3.get('rank_100')}, {system} {row.get('rank_100')}; "
                f"sobreposição lexical {overlap.get(claim_id, float('nan')):.2f}; "
                f"pistas {', '.join(key for key, value in cues[claim_id].items() if value) or 'nenhuma'}",
                "- **Categoria:** ",
                "",
            ]
    return "\n".join(lines)


# -------------------------------------------------------------------------- figures


def style(ax):
    ax.set_facecolor("white")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=INK_2, labelsize=8, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def save_figure(fig, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(path.with_suffix(".pdf"), bbox_inches="tight", facecolor="white")


def grouped_bars(ax, groups, series, values, labels=None, colours=None, hatches=None):
    """values[s][g]: one bar per series inside each group, with a white gap between bars."""
    width = 0.8 / len(series)
    colours = colours or SERIES[: len(series)]
    hatches = hatches or [None] * len(series)
    for s, name in enumerate(series):
        x = np.arange(len(groups)) + (s - (len(series) - 1) / 2) * width
        ax.bar(
            x, values[s], width, color=colours[s], edgecolor="white", linewidth=1.2,
            hatch=hatches[s], label=name,
        )
    ax.set_xticks(np.arange(len(groups)), labels or groups, color=INK)


def colour(name):
    return SERIES[SYSTEM_STYLE[name]]


def marker(name):
    return MARKERS[SYSTEM_STYLE[name]]


def two_lines(text):
    """A long system name on two lines, so that neighbouring bar groups do not collide."""
    if len(text) <= 8:
        return text
    if " orig." in text:
        return text.replace(" orig.", "\norig.", 1)
    return text.replace(" + ", "\n+ ", 1)


def figures(split, table, overlap_result, metadata_deltas, rerank_result, runs):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    plt.rcParams.update({"font.family": "sans-serif", "font.size": 8, "text.color": INK})
    folder = FIGURES_DIR / split

    # 1. Block A: MRR@5 by language.
    systems = [name for name in ("A1", "A2", "A3", "A4", "A5", "A6", "A7") if name in table]
    if systems:
        fig, ax = plt.subplots(figsize=(6.3, 2.6))
        style(ax)
        values = [[table[name]["by_language"][language]["mrr"] for name in systems] for language in LANGUAGES]
        grouped_bars(ax, systems, ["EN", "DE", "FR"], values, [f"{n}\n{two_lines(NAMES[n])}" for n in systems])
        for i, name in enumerate(systems):
            macro = table[name]["ci"]["macro"]["mean"]
            ax.plot([i - 0.42, i + 0.42], [macro, macro], color=INK, linewidth=1.2)
        ax.plot([], [], color=INK, linewidth=1.2, label="média das línguas")
        ax.set_ylabel("MRR@5", color=INK_2)
        ax.set_ylim(0, max(max(v) for v in values) * 1.12)
        ax.legend(frameon=False, ncol=4, loc="upper left", fontsize=7)
        save_figure(fig, folder / "bloco_a_mrr_por_lingua.png")
        plt.close(fig)

    # 2. PI1: MRR@5 by quartile of lexical overlap, one panel per language.
    lines = [name for name in ("A5", "A7", "C5") if name in overlap_result["mrr"]]
    if lines:
        fig, axes = plt.subplots(1, 3, figsize=(6.3, 2.2), sharey=True)
        for ax, language in zip(axes, LANGUAGES):
            style(ax)
            for name in lines:
                ys = overlap_result["mrr"][name].get(language)
                if ys:
                    ax.plot(
                        range(1, 5), ys, color=colour(name), linewidth=1.8, marker=marker(name),
                        markersize=5.5, markeredgecolor="white", markeredgewidth=1.2,
                        label=f"{name} {NAMES[name]}",
                    )
            ax.set_title(language.upper(), color=INK, fontsize=8)
            ax.set_xticks(range(1, 5), ["Q1", "Q2", "Q3", "Q4"])
        axes[0].set_ylabel("MRR@5", color=INK_2)
        axes[1].set_xlabel("Quartil de sobreposição lexical afirmação–artigo (Q1 = menor)", color=INK_2)
        # Above the panels: inside one, the legend covered the lines.
        handles, labels = axes[0].get_legend_handles_labels()
        fig.legend(
            handles, labels, frameon=False, fontsize=7, ncol=len(labels),
            loc="lower center", bbox_to_anchor=(0.5, 0.98),
        )
        save_figure(fig, folder / "pi1_sobreposicao_lexical.png")
        plt.close(fig)

    # 3. PI2: change in MRR@5 against title + abstract, with 95% intervals.
    if metadata_deltas:
        # One x scale for both panels, so that the small changes of BGE-M3 look small; one
        # set of row labels when both panels have the same rows.
        same_rows = len({tuple(row["label"] for row in rows) for rows in metadata_deltas.values()}) == 1
        fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.9), sharex=True, sharey=same_rows)
        fig.subplots_adjust(wspace=0.08 if same_rows else 0.95)
        for ax, (title, rows) in zip(axes, metadata_deltas.items()):
            style(ax)
            ax.grid(axis="y", visible=False)
            ax.grid(axis="x", color=GRID, linewidth=0.6)
            ax.axvline(0, color=AXIS, linewidth=0.8)
            for y, row in enumerate(rows):
                ax.plot([row["low"], row["high"]], [y, y], color=SERIES[0], linewidth=1.8)
                ax.plot(row["delta"], y, "o", color=SERIES[0], markersize=5.5, markeredgecolor="white", markeredgewidth=1.2)
            ax.set_yticks(range(len(rows)), [row["label"] for row in rows])
            # First row on top. Set rather than inverted: a shared axis inverted twice is not.
            ax.set_ylim(len(rows) - 0.5, -0.5)
            ax.set_title(title, color=INK, fontsize=8)
            ax.set_xlabel("Δ MRR@5 (média das línguas)", color=INK_2)
        save_figure(fig, folder / "pi2_metadados_delta.png")
        plt.close(fig)

    # 4. PI3: first-stage recall by depth, and the rerankers at depth 5.
    recall = rerank_result["recall_at"]
    stages = [name for name in ("C1", "C2", "C3") if name in recall]
    if stages:
        fig, ax = plt.subplots(figsize=(4.2, 2.6))
        style(ax)
        for name in stages:
            ax.plot(
                DEPTHS, [recall[name]["macro"][str(d)] for d in DEPTHS], color=colour(name), linewidth=1.8,
                marker=marker(name), markersize=4.5, markeredgecolor="white", markeredgewidth=1.0,
                label=f"{name} {NAMES[name]}",
            )
        # C5-en is left out: its point would nearly cover that of C5.
        for name in ("C4", "C4-en", "C5"):
            if name in recall:
                value = recall[name]["macro"]["5"]
                # An -en variant is the hollow marker of its reranker.
                hollow = name.endswith("-en")
                ax.plot(5, value, marker(name), color=colour(name), markersize=7,
                        markerfacecolor="white" if hollow else colour(name),
                        markeredgecolor=colour(name) if hollow else "white", markeredgewidth=1.2,
                        label=f"{name} {NAMES[name]}")
                # Named beside the point: C4 can sit on the line of C1, whose colour is close.
                # The white box keeps the name readable where a line passes behind it.
                ax.annotate(name, (5, value), xytext=(-7, 0), textcoords="offset points",
                            ha="right", va="center", fontsize=6.5, color=INK, zorder=5,
                            bbox={"boxstyle": "round,pad=0.15", "facecolor": "white", "edgecolor": "none"})
        ax.set_xscale("log")
        ax.set_xticks(DEPTHS, [str(d) for d in DEPTHS])
        ax.minorticks_off()
        ax.set_xlabel("Profundidade k", color=INK_2)
        ax.set_ylabel("Recall@k (média das línguas)", color=INK_2)
        # Beside the plot: inside, six entries would cover the line of C1.
        ax.legend(frameon=False, fontsize=6.5, loc="center left", bbox_to_anchor=(1.02, 0.5))
        save_figure(fig, folder / "pi3_recall_por_profundidade.png")
        plt.close(fig)

    # 5. PI3: rerankers by language.
    systems = [name for name in ("C3", "C4", "C4-en", "C5", "C5-en") if name in table]
    if len(systems) > 1:
        fig, ax = plt.subplots(figsize=(6.3, 2.3))
        style(ax)
        values = [[table[name]["by_language"][language]["mrr"] for language in LANGUAGES] for name in systems]
        grouped_bars(
            ax, ["EN", "DE", "FR"], [f"{n} {NAMES[n]}" for n in systems], values,
            colours=[colour(n) for n in systems],
            hatches=["////" if n.endswith("-en") else None for n in systems],
        )
        ax.set_ylabel("MRR@5", color=INK_2)
        # One column per reranker, its -en variant below it. Anchored by its lower edge above
        # the plot, so that two rows of systems never cover a bar.
        entries = dict(zip(systems, zip(*ax.get_legend_handles_labels())))
        columns = [[entries[n] for n in (root, f"{root}-en") if n in entries] for root in ("C3", "C4", "C5")]
        columns = [column for column in columns if column]
        rows = max(len(column) for column in columns)
        blank = (Patch(visible=False), "")
        ordered = [entry for column in columns for entry in column + [blank] * (rows - len(column))]
        ax.legend(
            *zip(*ordered), frameon=False, fontsize=6.5, ncol=len(columns),
            loc="lower center", bbox_to_anchor=(0.5, 1.02),
        )
        save_figure(fig, folder / "pi3_reordenacao_por_lingua.png")
        plt.close(fig)


# ------------------------------------------------------------------------- reporting


def fmt(value, digits=4):
    return "-" if value is None else f"{value:.{digits}f}"


def summary_markdown(split, table, tests, overlap_result, comp, meta, trunc, rerank_result):
    out = [f"# Análise de erros ({split})", ""]
    out += ["## Resultados com intervalos de confiança (bootstrap por artigo, 95%)", ""]
    out += ["| ID | Sistema | EN | DE | FR | Média | IC 95% | R@5 média | nDCG@5 média |", "|---|---|---:|---:|---:|---:|---|---:|---:|"]
    for name, row in table.items():
        by = row["by_language"]
        ci = row["ci"]["macro"]
        recall = np.mean([by[lang]["recall"] for lang in by])
        ndcg = np.mean([by[lang]["ndcg"] for lang in by])
        out.append(
            f"| {name} | {NAMES.get(name, name)} | {fmt(by['en']['mrr'])} | {fmt(by['de']['mrr'])} | "
            f"{fmt(by['fr']['mrr'])} | **{fmt(ci['mean'])}** | [{fmt(ci['low'], 3)}, {fmt(ci['high'], 3)}] | "
            f"{fmt(recall)} | {fmt(ndcg)} |"
        )
    out += ["", "## Testes de significância (permutação emparelhada por artigo; Holm por bloco)", ""]
    for block, rows in tests.items():
        out += [f"### {block}", "", "| Sistema | vs | Δ MRR@5 | p | p (Holm) |", "|---|---|---:|---:|---:|"]
        for row in rows:
            mark = " *" if row["p_holm"] < 0.05 else ""
            out.append(
                f"| {row['system']} | {row['baseline']} | {row['delta']:+.4f} | {row['p']:.4f} | {row['p_holm']:.4f}{mark} |"
            )
        out.append("")
    if overlap_result["mrr"]:
        out += ["## PI1: MRR@5 por quartil de sobreposição lexical (dentro de cada língua)", ""]
        for language, info in overlap_result["quartiles"].items():
            edges = ", ".join(f"{edge:.2f}" for edge in info["edges"])
            out += [f"### {language.upper()} (limites {edges}; mediana {info['median_overlap']:.2f})", ""]
            out += ["| Sistema | Q1 (menor) | Q2 | Q3 | Q4 (maior) | Spearman ρ |", "|---|---:|---:|---:|---:|---:|"]
            for name, values in overlap_result["mrr"].items():
                if language in values:
                    cells = " | ".join(fmt(value, 3) for value in values[language])
                    rho = overlap_result["spearman"][name][language]
                    out.append(f"| {name} {NAMES[name]} | {cells} | {'-' if rho is None else f'{rho:+.3f}'} |")
            out.append("")
    if comp:
        out += ["## Complementaridade (acertos no top 5)", ""]
        for pair, rows in comp.items():
            first, second = pair.split(" vs ")
            out += [f"### {pair}", "", f"| Língua | ambos | só {first} | só {second} | nenhum | MRR {first} | MRR {second} | MRR oráculo |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
            for language, row in rows.items():
                out.append(
                    f"| {language} | {row['both']} | {row[f'only_{first}']} | {row[f'only_{second}']} | {row['neither']} | "
                    f"{fmt(row[f'mrr_{first}'])} | {fmt(row[f'mrr_{second}'])} | {fmt(row['oracle_mrr'])} |"
                )
            out.append("")
    out += ["## PI2: pistas de revista e de autores nas afirmações", ""]
    out += ["| Língua | n | revista | revista (@ mantidas) | autores/instituição | autores (@ mantidas) |", "|---|---:|---:|---:|---:|---:|"]
    for language, row in meta["counts"].items():
        out.append(
            f"| {language} | {row['n']} | {row['venue']} | {row['venue_with_mentions']} | {row['authors']} | {row['authors_with_mentions']} |"
        )
    out.append("")
    for cue, info in meta["subsets"].items():
        n_by = ", ".join(f"{language} {count}" for language, count in info["n_with_by_language"].items())
        out += [
            f"### Pista `{cue}`: {info['n_with']} com ({n_by}), {info['n_without']} sem",
            "",
            "MRR@5 com e sem a pista. As colunas \"todas\" juntam as línguas e refletem sobretudo o inglês.",
            "",
            "| Sistema | todas: com | todas: sem | EN com | EN sem | DE com | DE sem | FR com | FR sem |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for name, values in info["mrr"].items():
            by = values["by_language"]
            cells = " | ".join(f"{fmt(by[language]['with'])} | {fmt(by[language]['without'])}" for language in LANGUAGES)
            out.append(f"| {name} {NAMES.get(name, name)} | {fmt(values['with'])} | {fmt(values['without'])} | {cells} |")
        out.append("")
    if trunc:
        out += ["## Truncagem a 512 tokens no BGE-M3", "", "| Representação | mediana de tokens | > 512 tokens | autores cortados | revista nunca lida |", "|---|---:|---:|---:|---:|"]
        for block, row in trunc.items():
            out.append(
                f"| {block} | {row['median_tokens']:.0f} | {100 * row['over_512']:.1f}% | "
                f"{fmt(100 * row['authors_cut'], 1) + '%' if 'authors_cut' in row else '-'} | "
                f"{fmt(100 * row['venue_cut'], 1) + '%' if 'venue_cut' in row else '-'} |"
            )
        out.append("")
    if rerank_result["recall_at"]:
        out += [
            "## PI3: Recall@k (média das línguas)",
            "",
            "C1-C3 são a primeira fase. C4 e C5 só reordenam os 100 candidatos de C3, e o seu Recall@100 é o de C3.",
            "",
            "| Sistema | " + " | ".join(f"@{d}" for d in DEPTHS) + " |",
            "|---|" + "---:|" * len(DEPTHS),
        ]
        for name, rows in rerank_result["recall_at"].items():
            out.append(f"| {name} | " + " | ".join(fmt(rows["macro"][str(d)], 3) for d in DEPTHS) + " |")
        out.append("")
    for name, info in rerank_result["transitions"].items():
        out += [
            f"### Transições de C3 para {name} (posição do artigo certo)",
            "",
            "Linhas: posição em C3; colunas: posição depois da reordenação.",
            "",
            "| C3 \\ " + name + " | " + " | ".join(BUCKETS) + " |",
            "|---|" + "---:|" * len(BUCKETS),
        ]
        out += [f"| {a} | " + " | ".join(str(row[b]) for b in BUCKETS) + " |" for a, row in info["matrix"].items()]
        out += ["", f"Efeito no RR de cada afirmação, {name} contra C3:", "", "| Língua | melhor | igual | pior |", "|---|---:|---:|---:|"]
        out += [
            f"| {language} | {row['better']} | {row['same']} | {row['worse']} |"
            for language, row in info["wins"].items()
        ]
        failure = rerank_result["failures"][name]
        out += [
            "",
            f"Falhas de {name} (certo fora do top 5): {failure['misses']}; "
            f"fora dos 100 candidatos: {failure['gold_not_in_candidates']}; "
            f"nos candidatos mas abaixo da 5.ª posição: {failure['gold_in_candidates_ranked_below_5']}.",
            "",
        ]
    return "\n".join(out)


def metadata_delta_rows(runs, order, clusters):
    """Δ MRR@5 of each change of the paper or of the claim, against the same system
    without it, with a bootstrap interval of the paired difference."""
    panels = {}
    for title, suffix, translated in (("BM25", "", "C1"), ("BGE-M3", "-bge", "C2")):
        rows = []
        for name, base, label in (
            ("B2", "B1", "+ autores"),
            ("B3", "B1", "+ revista"),
            ("B4", "B1", "+ autores + revista"),
            ("B2t", None, "+ autores (com MT)"),
            ("B3t", None, "+ revista (com MT)"),
            ("B4t", None, "+ aut. + rev. (com MT)"),
            ("B1m", "B1", "@ mantidas"),
            ("B4m", "B4", "@ mantidas (+ aut. + rev.)"),
        ):
            name = f"{name}{suffix}"
            base = f"{base}{suffix}" if base else translated
            if name in runs and base in runs:
                difference = reciprocal_ranks(runs[name], order) - reciprocal_ranks(runs[base], order)
                ci = clusters.bootstrap(difference)["macro"]
                rows.append(
                    {"label": label, "system": name, "baseline": base, "delta": ci["mean"], "low": ci["low"], "high": ci["high"]}
                )
        if rows:
            panels[title] = rows
    return panels


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", default="dev", choices=["dev", "test"])
    parser.add_argument("--no-truncation", action="store_true", help="skip the tokenizer-based analysis")
    args = parser.parse_args()

    claims = load_claims(args.split)
    articles = load_articles()
    runs = load_runs(args.split, set(claims))
    if not runs:
        raise SystemExit(f"no complete rankings for the {args.split} split")
    order = sorted(claims)
    clusters = Clusters(claims, order)
    english = english_texts(claims)

    table = metric_table(runs, order, clusters, claims)
    tests = significance(runs, order, clusters)
    overlap = lexical_overlap(claims, articles, english)
    overlap_result = overlap_analysis(runs, claims, overlap)
    comp = complementarity(runs, order, claims)
    meta, cues = metadata_analysis(runs, claims, articles)
    trunc = None if args.no_truncation else truncation(articles)
    rerank_result = reranking_analysis(runs, order, claims)
    deltas = metadata_delta_rows(runs, order, clusters)

    folder = ANALYSIS_DIR / args.split
    folder.mkdir(parents=True, exist_ok=True)
    report = {
        "systems": table,
        "significance": tests,
        "overlap": overlap_result,
        "complementarity": comp,
        "metadata": meta,
        "metadata_deltas": deltas,
        "truncation": trunc,
        "reranking": rerank_result,
    }
    with open(folder / "analysis.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    (folder / "summary.md").write_text(
        summary_markdown(args.split, table, tests, overlap_result, comp, meta, trunc, rerank_result),
        encoding="utf-8",
    )
    (folder / "examples.md").write_text(
        examples(runs, claims, articles, english, overlap, cues), encoding="utf-8"
    )
    figures(args.split, table, overlap_result, deltas, rerank_result, runs)
    print(f"wrote {folder / 'summary.md'} and the figures in {FIGURES_DIR / args.split}")


if __name__ == "__main__":
    main()
