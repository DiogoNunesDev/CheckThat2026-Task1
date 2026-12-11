import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bm25 import article_text
from metadata import author_names, build, reranker_document


class TestMetadata(unittest.TestCase):
    def test_build_keeps_the_fields_of_each_experiment(self):
        articles = [
            {
                "pubkey": 7,
                "title": "Title",
                "abstract": "Abstract",
                "venue": "Venue",
                "authors": "Author",
            }
        ]
        self.assertEqual(build(articles, "B1")[0]["text"], "Title Abstract")
        self.assertEqual(build(articles, "B2")[0]["text"], "Title Abstract Author")
        self.assertEqual(build(articles, "B3")[0]["text"], "Title Abstract Venue")
        self.assertEqual(build(articles, "B4")[0]["text"], "Title Abstract Author Venue")
        self.assertEqual(article_text(build(articles, "B1")[0]), "Title Abstract")

    def test_author_names_drop_affiliations_and_contribution_notes(self):
        authors = (
            "AALA ABDELGADIR, Stanford University; VASILIKI FOUKA, Stanford University"
        )
        self.assertEqual(author_names(authors), "AALA ABDELGADIR; VASILIKI FOUKA")
        self.assertEqual(
            author_names("Andrea Bucci, Università Politecnica delle Marche& Università degli Studi"),
            "Andrea Bucci",
        )
        self.assertEqual(author_names("These authors contributed equally"), "")
        self.assertEqual(
            author_names("Ben Goldacre, Oxford& These authors contributed equally"),
            "Ben Goldacre",
        )

    def test_reranker_document_puts_metadata_before_the_abstract(self):
        article = {
            "title": "Title",
            "venue": "Venue",
            "authors": "Ada Lovelace, Analytical Engine",
            "abstract": "Abstract",
        }
        self.assertEqual(
            reranker_document(article),
            "Title: Title\nVenue: Venue\nAuthors: Ada Lovelace\nAbstract: Abstract",
        )
        without_venue = dict(article, venue="")
        self.assertNotIn("Venue:", reranker_document(without_venue))


if __name__ == "__main__":
    unittest.main()
