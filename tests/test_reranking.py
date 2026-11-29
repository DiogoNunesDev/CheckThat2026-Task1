import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reranking import order_by_score


class TestReranking(unittest.TestCase):
    def test_higher_score_comes_first(self):
        self.assertEqual(order_by_score([1, 2, 3], {1: 0.1, 2: 0.9, 3: 0.4}), [2, 3, 1])

    def test_tie_breaks_by_smaller_pubkey(self):
        self.assertEqual(order_by_score([20, 10], {20: 0.5, 10: 0.5}), [10, 20])


if __name__ == "__main__":
    unittest.main()
