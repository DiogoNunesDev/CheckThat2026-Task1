import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reranking import order_by_score, rank_candidates

ARTICLES = [
    {"pubkey": pubkey, "title": f"title {pubkey}", "abstract": f"abstract {pubkey}"}
    for pubkey in (1, 2, 3)
]


def candidates_row(claim_id, pubkey, top):
    return {"id": claim_id, "language": "en", "pubkey": pubkey, "top": top, "top5": top[:5]}


class CountingScorer:
    """Scores a pair by the paper's pubkey, and counts the pairs it was asked for."""

    def __init__(self):
        self.pairs = 0

    def __call__(self, pairs):
        self.pairs += len(pairs)
        return [float(document.split()[-1]) for _, document in pairs]


class TestReranking(unittest.TestCase):
    def test_higher_score_comes_first(self):
        self.assertEqual(order_by_score([1, 2, 3], {1: 0.1, 2: 0.9, 3: 0.4}), [2, 3, 1])

    def test_a_tie_keeps_the_candidate_order(self):
        self.assertEqual(order_by_score([20, 10], {20: 0.5, 10: 0.5}), [20, 10])
        self.assertEqual(order_by_score([10, 20], {20: 0.5, 10: 0.5}), [10, 20])

    def test_checkpoint_is_reused_only_for_the_same_input(self):
        claims = [{"id": "en_dev_0", "text": "a claim"}]
        rows = [candidates_row("en_dev_0", 3, [1, 2, 3])]
        with tempfile.TemporaryDirectory() as folder:
            checkpoint = Path(folder) / "dev-C5.jsonl"
            scorer = CountingScorer()
            first = rank_candidates(rows, ARTICLES, claims, scorer, checkpoint, "model v1")
            self.assertEqual(first[0]["top5"], [3, 2, 1])
            self.assertEqual(first[0]["rank"], 1)
            self.assertNotIn("key", first[0])
            self.assertEqual(scorer.pairs, 3)

            # The same input is read back from the checkpoint.
            again = rank_candidates(rows, ARTICLES, claims, scorer, checkpoint, "model v1")
            self.assertEqual(again, first)
            self.assertEqual(scorer.pairs, 3)

            # Another scorer, query or candidate list is computed again.
            rank_candidates(rows, ARTICLES, claims, scorer, checkpoint, "model v2")
            self.assertEqual(scorer.pairs, 6)
            other_query = [{"id": "en_dev_0", "text": "another claim"}]
            rank_candidates(rows, ARTICLES, other_query, scorer, checkpoint, "model v2")
            self.assertEqual(scorer.pairs, 9)
            fewer = [candidates_row("en_dev_0", 3, [1, 3])]
            result = rank_candidates(fewer, ARTICLES, other_query, scorer, checkpoint, "model v2")
            self.assertEqual(scorer.pairs, 11)
            self.assertEqual(result[0]["top5"], [3, 1])

    def test_a_checkpoint_line_cut_short_does_not_swallow_the_next_row(self):
        claims = [{"id": f"en_dev_{i}", "text": f"claim {i}"} for i in range(2)]
        rows = [candidates_row(f"en_dev_{i}", 3, [1, 2, 3]) for i in range(2)]
        with tempfile.TemporaryDirectory() as folder:
            checkpoint = Path(folder) / "dev-C5.jsonl"
            scorer = CountingScorer()
            rank_candidates(rows[:1], ARTICLES, claims, scorer, checkpoint, "model")
            with open(checkpoint, "a", encoding="utf-8") as f:
                f.write('{"id": "en_dev_1", "lang')  # the machine stopped while writing
            rank_candidates(rows, ARTICLES, claims, scorer, checkpoint, "model")
            self.assertEqual(scorer.pairs, 6)
            rank_candidates(rows, ARTICLES, claims, scorer, checkpoint, "model")
            self.assertEqual(scorer.pairs, 6)


if __name__ == "__main__":
    unittest.main()
