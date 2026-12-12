"""Estimate the test MRR@5 of the systems that were only run on dev (C6, C7, C8).

    python experiments/estimate_test.py

C6, C7 and C8 reorder the same 100 C3 candidates as C5, and C5 was run on both splits. The
estimate carries each system's dev behaviour over to the test claims through C5, the anchor:

1. On dev, for each language and each bucket of C5's rank of the gold paper (1, 2-5, 6-20,
   21-100, outside the candidates), take the system's mean reciprocal rank.
2. On test, weight those means by the share of test claims in each bucket.

If the test claims are harder for C5 than the dev claims, the estimate drops with them. The
assumption is that, given the language and C5's rank, a system does as well on test as on dev.
Outside the candidates the reciprocal rank is 0 for every system that reorders them, so that
bucket is exact.

The same estimate is made for systems whose test result is known (C9, C5-en, C4-en, C4, C3).
Their errors show how far the assumption holds. Two simpler estimates are kept for
comparison: the dev score itself, and the dev score plus C5's dev-to-test change per language.
The intervals come from a cluster bootstrap over the gold papers of both splits, as in
src/error_analysis.py. The placement is the rank among the 37 teams of paper/leaderboard.md.

Writes results/analysis/test/estimate.json.
"""

import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from error_analysis import BOOTSTRAP, SEED, Clusters, load_claims, load_runs, reciprocal_ranks  # noqa: E402

ANCHOR = "C5"
TARGETS = ("C6", "C7", "C8")
CHECKS = ("C9", "C5-en", "C4-en", "C4", "C3")
LANGS = ("en", "de", "fr")
# Upper edges of the buckets of the anchor's rank_100, as error_analysis.BUCKETS: 1, 2-5,
# 6-20, 21-100. A rank outside the 100 candidates is the last bucket.
EDGES = (1, 5, 20, 100)
BUCKETS = ("1", "2-5", "6-20", "21-100", ">100")
LEADERBOARD = ROOT / "paper" / "leaderboard.md"
OUT = ROOT / "results" / "analysis" / "test" / "estimate.json"


def bucket(rank_100):
    if rank_100 is None:
        return len(EDGES)
    return next(k for k, edge in enumerate(EDGES) if rank_100 <= edge)


class Split:
    """One split: its claims in a fixed order, their clusters and the anchor's buckets."""

    def __init__(self, name):
        self.claims = load_claims(name)
        self.order = sorted(self.claims)
        self.clusters = Clusters(self.claims, self.order)
        self.runs = load_runs(name, set(self.claims))
        anchor = self.runs[ANCHOR]
        self.buckets = np.array([bucket(anchor[i]["rank_100"]) for i in self.order])

    def cells(self, values, language):
        """Sums of `values` and claim counts, per gold paper (rows) and bucket (columns)."""
        members, cluster, count = self.clusters.languages[language]
        size = len(BUCKETS)
        index = cluster * size + self.buckets[members]
        sums = np.bincount(index, weights=values[members], minlength=count * size)
        counts = np.bincount(index, minlength=count * size)
        return sums.reshape(count, size), counts.reshape(count, size).astype(float)

    def mrr(self, name):
        rr = reciprocal_ranks(self.runs[name], self.order)
        by_language = {}
        for language in LANGS:
            members, _, _ = self.clusters.languages[language]
            by_language[language] = float(rr[members].mean())
        return by_language


def draws(count, rng):
    """Bootstrap weights: how many times each gold paper is drawn, BOOTSTRAP times."""
    return rng.multinomial(count, np.full(count, 1 / count), size=BOOTSTRAP).astype(float)


def transfer(dev, test, name, rng):
    """The estimate for each language and their mean, each with a 95% interval."""
    rr = reciprocal_ranks(dev.runs[name], dev.order)
    result, samples = {}, []
    for language in LANGS:
        sums, counts = dev.cells(rr, language)
        _, test_counts = test.cells(np.zeros(len(test.order)), language)
        means = sums.sum(axis=0) / np.maximum(counts.sum(axis=0), 1)
        shares = test_counts.sum(axis=0) / test_counts.sum()
        point = float(shares @ means)

        weights_dev, weights_test = draws(len(sums), rng), draws(len(test_counts), rng)
        boot_sums, boot_counts = weights_dev @ sums, weights_dev @ counts
        # A bucket with no draw keeps the full-sample mean of that bucket.
        boot_means = np.where(boot_counts > 0, boot_sums / np.maximum(boot_counts, 1), means)
        boot_shares = weights_test @ test_counts
        boot_shares /= boot_shares.sum(axis=1, keepdims=True)
        sample = (boot_shares * boot_means).sum(axis=1)
        samples.append(sample)
        low, high = np.percentile(sample, [2.5, 97.5])
        result[language] = {"mean": point, "low": float(low), "high": float(high)}
    macro = np.mean(samples, axis=0)
    low, high = np.percentile(macro, [2.5, 97.5])
    result["macro"] = {"mean": float(np.mean([result[x]["mean"] for x in LANGS])), "low": float(low), "high": float(high)}
    return result


def offset(dev_mrr, anchor_dev, anchor_test):
    """The dev score plus the anchor's dev-to-test change, per language."""
    by_language = {x: dev_mrr[x] + anchor_test[x] - anchor_dev[x] for x in LANGS}
    return by_language, float(np.mean(list(by_language.values())))


def leaderboard():
    teams = []
    for line in LEADERBOARD.read_text(encoding="utf-8").splitlines():
        match = re.match(r"\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|\s*([−-]?[\d.]+)\s*\|", line)
        if match:
            teams.append((int(match.group(1)), match.group(2), float(match.group(3).replace("−", "-"))))
    return teams


def place(score, teams):
    """Rank among the teams by mean: one more than the number of teams above."""
    return 1 + sum(1 for _, _, mean in teams if mean > score)


def main():
    rng = np.random.default_rng(SEED)
    dev, test = Split("dev"), Split("test")
    teams = leaderboard()
    anchor_dev, anchor_test = dev.mrr(ANCHOR), test.mrr(ANCHOR)

    def mean(by_language):
        return float(np.mean([by_language[x] for x in LANGS]))

    report = {
        "anchor": ANCHOR,
        "buckets": list(BUCKETS),
        "bootstrap": BOOTSTRAP,
        "seed": SEED,
        "test_shares": {},
        "dev_shares": {},
        "systems": {},
        "checks": {},
    }
    for split, key in ((dev, "dev_shares"), (test, "test_shares")):
        for language in LANGS:
            members, _, _ = split.clusters.languages[language]
            counts = np.bincount(split.buckets[members], minlength=len(BUCKETS))
            report[key][language] = [float(c / counts.sum()) for c in counts]

    for name in CHECKS + TARGETS:
        if name not in dev.runs:
            continue
        dev_mrr = dev.mrr(name)
        estimate = transfer(dev, test, name, rng)
        offset_by_language, offset_mean = offset(dev_mrr, anchor_dev, anchor_test)
        row = {
            "dev": {**dev_mrr, "macro": mean(dev_mrr)},
            "estimate": estimate,
            "offset": {**offset_by_language, "macro": offset_mean},
            "place": {
                "point": place(estimate["macro"]["mean"], teams),
                "best": place(estimate["macro"]["high"], teams),
                "worst": place(estimate["macro"]["low"], teams),
            },
        }
        if name in test.runs:
            actual = test.mrr(name)
            row["actual"] = {**actual, "macro": mean(actual)}
            row["error"] = {
                "transfer": estimate["macro"]["mean"] - row["actual"]["macro"],
                "offset": offset_mean - row["actual"]["macro"],
                "dev": row["dev"]["macro"] - row["actual"]["macro"],
            }
            report["checks"][name] = row
        else:
            report["systems"][name] = row

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"anchor {ANCHOR}; buckets {', '.join(BUCKETS)}")
    print("checks (test known): system | dev | transfer | offset | actual | errors: transfer, offset, dev")
    for name, row in report["checks"].items():
        e = row["error"]
        print(f"  {name:6} {row['dev']['macro']:.4f} {row['estimate']['macro']['mean']:.4f} "
              f"{row['offset']['macro']:.4f} {row['actual']['macro']:.4f} | "
              f"{e['transfer']:+.4f} {e['offset']:+.4f} {e['dev']:+.4f}")
    print("estimates: system | dev | transfer [95%] | offset | place (range)")
    for name, row in report["systems"].items():
        est = row["estimate"]["macro"]
        p = row["place"]
        print(f"  {name:6} {row['dev']['macro']:.4f} {est['mean']:.4f} [{est['low']:.4f}; {est['high']:.4f}] "
              f"{row['offset']['macro']:.4f} | {p['point']} ({p['best']}-{p['worst']})")
        print("         by language: " + ", ".join(
            f"{x} {row['estimate'][x]['mean']:.4f} [{row['estimate'][x]['low']:.4f}; {row['estimate'][x]['high']:.4f}]" for x in LANGS))
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
