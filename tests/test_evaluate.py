import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from evaluate import (
    evaluate_rankings,
    mrr_at,
    ndcg_at,
    official_mrr,
    official_mrr_by_language,
    rank_of,
    recall_at,
    score_ranking,
)


class TestEvaluation(unittest.TestCase):
    def test_rank_of(self):
        self.assertEqual(rank_of(4, [4, 1, 2, 3, 9]), 1)
        self.assertEqual(rank_of(9, [4, 1, 2, 3, 9]), 5)
        self.assertIsNone(rank_of(8, [4, 1, 2, 3, 9]))
        self.assertIsNone(rank_of(7, [1, 2, 3, 4, 5, 7]))
        self.assertEqual(rank_of(7, [7, 7, 1]), 1)

    def test_metrics_at_each_rank(self):
        for rank in range(1, 6):
            self.assertEqual(mrr_at(rank), 1 / rank)
            self.assertEqual(recall_at(rank), 1.0)
            self.assertEqual(ndcg_at(rank), 1 / math.log2(rank + 1))
        for rank in (None, 6):
            self.assertEqual(mrr_at(rank), 0.0)
            self.assertEqual(recall_at(rank), 0.0)
            self.assertEqual(ndcg_at(rank), 0.0)

    def test_mean_of_two_claims(self):
        queries = [
            {"language": "en", "pubkey": 1, "top": [1, 2, 3, 4, 5]},
            {"language": "en", "pubkey": 9, "top": [1, 2, 3, 4, 5]},
        ]
        group = evaluate_rankings(queries)["by_language"]["en"]
        self.assertEqual(group["n"], 2)
        self.assertEqual(group["mrr"], 0.5)
        self.assertEqual(group["recall"], 0.5)
        self.assertEqual(group["ndcg"], 0.5)

    def test_unweighted_mean_across_languages(self):
        queries = [
            {"language": "en", "pubkey": 1, "top": [1, 2, 3, 4, 5]},
            {"language": "de", "pubkey": 8, "top": [1, 2, 3, 4, 5]},
            {"language": "de", "pubkey": 9, "top": [1, 2, 3, 4, 5]},
            {"language": "fr", "pubkey": 2, "top": [1, 2, 3, 4, 5]},
        ]
        result = evaluate_rankings(queries)
        self.assertEqual(result["by_language"]["en"]["mrr"], 1.0)
        self.assertEqual(result["by_language"]["de"]["mrr"], 0.0)
        self.assertEqual(result["by_language"]["fr"]["mrr"], 0.5)
        self.assertAlmostEqual(result["mean"]["mrr"], (1.0 + 0.0 + 0.5) / 3)
        self.assertNotAlmostEqual(result["mean"]["mrr"], (1.0 + 0.0 + 0.0 + 0.5) / 4)

    def test_mrr_matches_official_scorer(self):
        preds = [
            [10, 20, 30, 40, 50],
            [50, 40, 30, 20, 10],
            [1, 2, 3, 4, 5],
            [5, 4, 3, 2, 1],
            [7, 8, 9, 10, 11],
        ]
        labels = [10, 10, 9, 1, 1]
        queries = [
            {"language": "en", "pubkey": label, "top": top}
            for label, top in list(zip(labels, preds))[:3]
        ]
        queries += [
            {"language": "fr", "pubkey": label, "top": top}
            for label, top in list(zip(labels, preds))[3:]
        ]
        expected = official_mrr(preds[:3], labels[:3])
        self.assertEqual(evaluate_rankings(queries)["by_language"]["en"]["mrr"], expected)
        self.assertEqual(
            official_mrr_by_language(queries)["fr"],
            official_mrr(preds[3:], labels[3:]),
        )
        self.assertEqual(expected, (1 + 1 / 5 + 0) / 3)

    def test_short_list_keeps_the_rank(self):
        query = {"language": "de", "pubkey": 3, "top": [1, 3]}
        self.assertEqual(score_ranking(3, query["top"])["mrr"], 0.5)
        self.assertEqual(
            official_mrr_by_language([query])["de"],
            official_mrr([[1, 3, None, None, None]], [3]),
        )

    def test_official_scorer_rejects_a_short_list(self):
        with self.assertRaises(ValueError):
            official_mrr([[1, 2, 3]], [1])

    def test_rejects_empty_input_and_unknown_language(self):
        with self.assertRaises(ValueError):
            evaluate_rankings([])
        with self.assertRaises(ValueError):
            evaluate_rankings([{"language": "es", "pubkey": 1, "top": [1]}])


if __name__ == "__main__":
    unittest.main()
