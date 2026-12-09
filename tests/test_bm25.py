import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bm25 import B, BM25, K1, tokenize


def articles():
    return [
        {"pubkey": 3, "title": "Masks reduce transmission", "abstract": "Face masks reduce viral transmission."},
        {"pubkey": 1, "title": "Vaccine efficacy", "abstract": "The vaccine prevents severe disease."},
        {"pubkey": 2, "title": "Masks and children", "abstract": "Masks in schools."},
    ]


def expected_score(index, term, pubkey):
    doc = index.pubkeys.index(pubkey)
    freq = dict(index.inverted_index[term])[doc]
    length = index.doc_lengths[doc]
    return index.idf[term] * freq * (K1 + 1) / (freq + K1 * (1 - B + B * length / index.avg_doc_length))


class TestBM25(unittest.TestCase):
    def test_tokenize_lowercases_and_drops_stopwords_and_single_letters(self):
        self.assertEqual(tokenize("The Masks of a COVID-19 test", "en"), ["masks", "covid", "19", "test"])
        self.assertEqual(tokenize("Die Masken und der Test", "de"), ["masken", "test"])

    def test_idf_and_lengths(self):
        index = BM25(articles())
        self.assertAlmostEqual(index.idf["vaccine"], math.log((3 - 1 + 0.5) / (1 + 0.5) + 1))
        self.assertAlmostEqual(index.idf["masks"], math.log((3 - 2 + 0.5) / (2 + 0.5) + 1))
        self.assertEqual(index.doc_lengths[index.pubkeys.index(2)], 4)
        self.assertEqual(index.doc_lengths[index.pubkeys.index(3)], 8)

    def test_shorter_paper_wins_at_equal_frequency(self):
        index = BM25(articles())
        # Both papers contain "masks" twice; paper 2 is shorter, so it scores higher.
        self.assertGreater(expected_score(index, "masks", 2), expected_score(index, "masks", 3))
        self.assertEqual(index.search("masks", "en", k=2), [2, 3])

    def test_query_terms_add_up(self):
        index = BM25(articles())
        # "transmission" only matches paper 3, which then beats paper 2 on "masks transmission".
        self.assertEqual(index.search("masks transmission", "en", k=3), [3, 2])

    def test_scores_for_matches_the_ranking_and_is_zero_without_overlap(self):
        index = BM25(articles())
        scores = index.scores_for("vaccine", "en", [1, 2, 3])
        self.assertGreater(scores[1], 0)
        self.assertEqual(scores[2], 0.0)
        self.assertEqual(scores[3], 0.0)
        self.assertEqual(index.search("vaccine", "en", k=1), [1])
        both = index.scores_for("masks transmission", "en", [2, 3])
        self.assertGreater(both[3], both[2])

    def test_fill_completes_short_lists_with_unmatched_papers(self):
        index = BM25(articles())
        top = index.search("vaccine", "en", k=5)
        self.assertEqual(top, [1])
        self.assertEqual(index.fill(top), [1, 2, 3])
        self.assertEqual(index.fill([3, 1, 2]), [3, 1, 2])


if __name__ == "__main__":
    unittest.main()
