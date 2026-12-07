import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import embeddings
from embeddings import add_prefix, top_pubkeys


class CountingModel:
    def __init__(self):
        self.calls = 0

    def encode(self, texts, **options):
        self.calls += 1
        return np.ones((len(texts), 3), dtype=np.float32)


class TestEmbeddings(unittest.TestCase):
    def test_e5_prefixes(self):
        self.assertEqual(add_prefix("claim", "e5-base", "query"), "query: claim")
        self.assertEqual(add_prefix("paper", "e5-large", "passage"), "passage: paper")
        self.assertEqual(add_prefix("claim", "bge-m3", "query"), "claim")

    def test_tie_breaks_by_smaller_pubkey(self):
        scores = np.array([0.2, 0.9, 0.9, 0.1])
        self.assertEqual(top_pubkeys(scores, [30, 20, 10, 40], k=2), [10, 20])

    def test_tie_at_the_boundary_keeps_the_smaller_pubkey(self):
        scores = np.array([0.9, 0.5, 0.5, 0.5])
        self.assertEqual(top_pubkeys(scores, [100, 30, 10, 20], k=2), [100, 10])

    def test_k_larger_than_the_collection(self):
        scores = np.array([0.1, 0.3])
        self.assertEqual(top_pubkeys(scores, [1, 2], k=5), [2, 1])

    def test_unload_moves_the_model_off_the_gpu_and_breaks_the_card_link(self):
        class Card:
            model = None

        class Model:
            def __init__(self):
                self.device = "cuda"
                self.model_card_data = Card()
                self.model_card_data.model = self

            def to(self, device):
                self.device = device
                return self

        model = Model()
        embeddings._loaded["bge-m3"] = model
        embeddings.unload()
        self.assertEqual(model.device, "cpu")
        self.assertIsNone(model.model_card_data.model)
        self.assertEqual(embeddings._loaded, {})

    def test_a_cache_cut_short_is_encoded_again(self):
        articles = [{"pubkey": 1, "title": "a", "abstract": "b"}, {"pubkey": 2, "title": "c", "abstract": "d"}]
        saved_dir = embeddings.CACHE_DIR
        with tempfile.TemporaryDirectory() as folder:
            embeddings.CACHE_DIR = Path(folder)
            try:
                model = CountingModel()
                first = embeddings.article_embeddings(model, "bge-m3", articles)
                self.assertEqual(model.calls, 1)
                embeddings.article_embeddings(model, "bge-m3", articles)
                self.assertEqual(model.calls, 1)
                (cache,) = Path(folder).glob("*.npz")
                cache.write_bytes(cache.read_bytes()[:50])  # the machine stopped while writing
                again = embeddings.article_embeddings(model, "bge-m3", articles)
                self.assertEqual(model.calls, 2)
                np.testing.assert_array_equal(again, first)
                self.assertEqual([path.name for path in Path(folder).iterdir()], [cache.name])
            finally:
                embeddings.CACHE_DIR = saved_dir


if __name__ == "__main__":
    unittest.main()