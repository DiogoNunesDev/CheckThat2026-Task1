import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from error_analysis import Clusters, holm, mentions_authors, mentions_venue


class TestCues(unittest.TestCase):
    def test_venue_names_and_acronyms(self):
        self.assertTrue(mentions_venue("New study in the NEJM shows", "New England Journal of Medicine"))
        self.assertTrue(mentions_venue("published in The Lancet today", "The Lancet"))
        self.assertTrue(mentions_venue("via PNAS News", "Proceedings of the National Academy of Sciences"))
        self.assertTrue(mentions_venue("CDCMMWR report", "MMWR Morbidity and Mortality Weekly Report"))
        self.assertTrue(mentions_venue("Science Magazine reports", "Science"))
        self.assertTrue(mentions_venue("a preprint on medrxiv", "medRxiv (Cold Spring Harbor Laboratory)"))

    def test_no_match_inside_words_or_on_common_words(self):
        self.assertFalse(mentions_venue("this hormone is done", "PLOS ONE"))
        self.assertFalse(mentions_venue("Millionen Personen", "PLOS ONE"))
        self.assertFalse(mentions_venue("the coronavirus journal", "RNA Biology"))
        self.assertFalse(mentions_venue("political science matters", "Science"))

    def test_author_cue_needs_a_rare_word_of_the_authors_field(self):
        authors = "John P. A. Ioannidis, Stanford University; Ann Smith, Department of Medicine"
        always = lambda word: word not in {"Department", "University"}
        self.assertTrue(mentions_authors("Fresh pre-print by Ioannidis", authors, always))
        self.assertFalse(mentions_authors("The Department says", authors, always))
        self.assertFalse(mentions_authors("ioannidis in lower case", authors, always))


class TestStatistics(unittest.TestCase):
    def test_holm(self):
        self.assertEqual(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])

    def test_permutation_test_and_bootstrap(self):
        claims = {
            f"en_{i}": {"language": "en", "pubkey": i // 2} for i in range(40)
        }
        order = sorted(claims)
        clusters = Clusters(claims, order)
        same = np.linspace(0, 1, 40)
        delta, p = clusters.permutation_test(same, same)
        self.assertEqual(delta, 0.0)
        self.assertEqual(p, 1.0)
        delta, p = clusters.permutation_test(same + 0.5, same)
        self.assertAlmostEqual(delta, 0.5)
        self.assertLess(p, 0.001)
        ci = clusters.bootstrap(same)["macro"]
        self.assertLessEqual(ci["low"], ci["mean"])
        self.assertLessEqual(ci["mean"], ci["high"])


if __name__ == "__main__":
    unittest.main()
