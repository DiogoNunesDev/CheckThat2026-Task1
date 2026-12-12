import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from hybrid import rrf


class TestRRF(unittest.TestCase):
    def test_agreement(self):
        self.assertEqual(rrf([1, 2], [3, 2])[0], 2)

    def test_ties_dense_first(self):
        # 5 is first in BM25 and 9 first in the dense list: both score 1/61 + 1/62.
        self.assertEqual(rrf([5, 9], [9, 5]), [9, 5])
        # Each list's only paper scores 1/61; the dense one comes first.
        self.assertEqual(rrf([10], [20]), [20, 10])

    def test_single_list(self):
        self.assertEqual(rrf([], [20, 10]), [20, 10])
        self.assertEqual(rrf([40, 30], []), [40, 30])

    def test_depth(self):
        self.assertEqual(rrf([1, 2, 3], [4, 5, 6], depth=1), [4, 1])


if __name__ == "__main__":
    unittest.main()
