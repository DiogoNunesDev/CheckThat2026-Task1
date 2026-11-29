import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bm25 import article_text
from metadata import build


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


if __name__ == "__main__":
    unittest.main()
