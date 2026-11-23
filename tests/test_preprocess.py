import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from preprocess import clean_text, join_article


class TestPreprocess(unittest.TestCase):
    def test_clean_text(self):
        self.assertEqual(clean_text("@user #COVID19"), "COVID19")
        self.assertEqual(clean_text("1/n Fresh study"), "Fresh study")
        self.assertEqual(
            clean_text("<i>N,N</i>-dimethyltryptamine"),
            "N,N-dimethyltryptamine",
        )
        self.assertEqual(clean_text("COVID\u201119"), "COVID-19")
        self.assertEqual(clean_text("olá"), "olá")

    def test_join_article(self):
        article = {
            "title": "Title",
            "abstract": "Abstract",
            "authors": "Author",
            "venue": "Venue",
        }
        self.assertEqual(join_article(article), "Title Abstract")
        self.assertEqual(
            join_article(article, include_authors=True, include_venue=True),
            "Title Abstract Author Venue",
        )


if __name__ == "__main__":
    unittest.main()
