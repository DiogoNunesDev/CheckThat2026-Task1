import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import evaluate
from score_fusion import (
    choose_weights,
    fuse,
    loaded_weights,
    normalize,
    prepare,
    read_dev_weights,
    stored_weights,
    weight_grid,
)


def claim(claim_id, pubkey, top, language="en"):
    return {"id": claim_id, "language": language, "pubkey": pubkey, "top": top, "top5": top[:5]}


class TestScoreFusion(unittest.TestCase):
    def test_grid(self):
        grid = weight_grid()
        self.assertEqual(len(grid), 66)
        self.assertIn((1.0, 0.0, 0.0), grid)
        self.assertIn((0.0, 1.0, 0.0), grid)
        self.assertIn((0.0, 0.0, 1.0), grid)
        for weights in grid:
            self.assertAlmostEqual(sum(weights), 1.0)
            self.assertTrue(all(weight >= 0 for weight in weights))

    def test_minmax(self):
        self.assertEqual(normalize({1: 5.0, 2: 9.0}, [1, 2]), {1: 0.0, 2: 1.0})
        self.assertEqual(normalize({1: 3.0, 2: 3.0}, [1, 2]), {1: 0.0, 2: 0.0})

    def test_ties(self):
        channels = [{1: 0.5, 2: 0.5}, {1: 0.0, 2: 0.0}, {1: 0.2, 2: 0.2}]
        self.assertEqual(fuse([1, 2], channels, (0.2, 0.3, 0.5)), [1, 2])

    def test_qwen_only(self):
        channels = [{1: 1.0, 2: 0.0}, {1: 0.0, 2: 0.0}, {1: 0.0, 2: 1.0}]
        self.assertEqual(fuse([1, 2], channels, (0.0, 0.0, 1.0)), [2, 1])

    def test_weights_roundtrip(self):
        self.assertEqual(loaded_weights(stored_weights((0.4, 0.1, 0.5))), (0.4, 0.1, 0.5))

    def test_search(self):
        # Each channel alone ranks the gold paper second. Together, 1 is first.
        fused = [claim("en_dev_0", 1, [2, 3, 1])]
        raw = [
            {"en_dev_0": {2: 1.0, 3: 0.0, 1: 0.6}},
            {"en_dev_0": {2: 0.0, 3: 0.0, 1: 0.0}},
            {"en_dev_0": {2: 0.0, 3: 1.0, 1: 0.6}},
        ]
        weights, mean = choose_weights(fused, prepare(fused, raw))
        self.assertEqual(weights, (0.4, 0.1, 0.5))
        self.assertEqual(mean["mrr"], 1.0)

    def test_missing_dev_weights(self):
        previous = evaluate.OUTPUT_FOLDER
        evaluate.OUTPUT_FOLDER = "missing-weights"
        try:
            with self.assertRaises(SystemExit):
                read_dev_weights()
        finally:
            evaluate.OUTPUT_FOLDER = previous


if __name__ == "__main__":
    unittest.main()
