import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from hybrid import rrf


class TestRRF(unittest.TestCase):
    def test_agreement_beats_a_single_top_hit(self):
        self.assertEqual(rrf([1, 2], [3, 2])[0], 2)

    def test_tie_breaks_by_smaller_pubkey(self):
        self.assertEqual(rrf([20], [10]), [10, 20])


if __name__ == "__main__":
    unittest.main()
