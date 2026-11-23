import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from embeddings import add_prefix, top_pubkeys


class TestEmbeddings(unittest.TestCase):
    def test_e5_prefixes(self):
        self.assertEqual(add_prefix("claim", "e5-base", "query"), "query: claim")
        self.assertEqual(add_prefix("paper", "e5-large", "passage"), "passage: paper")
        self.assertEqual(add_prefix("claim", "bge-m3", "query"), "claim")

    def test_tie_breaks_by_smaller_pubkey(self):
        scores = np.array([0.2, 0.9, 0.9, 0.1])
        self.assertEqual(top_pubkeys(scores, [30, 20, 10, 40], k=2), [10, 20])


if __name__ == "__main__":
    unittest.main()