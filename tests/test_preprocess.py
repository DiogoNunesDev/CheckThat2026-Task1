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

    def test_inequalities_are_not_tags(self):
        self.assertEqual(clean_text("p<0.001 and OR>2"), "p<0.001 and OR>2")
        self.assertEqual(clean_text("p &lt; 0.05 vs &gt; 80"), "p < 0.05 vs > 80")
        self.assertEqual(clean_text("<h3>Background</h3>Text<br/>more"), "Background Text more")
        self.assertEqual(clean_text('<mml:math xmlns:mml="x"><mml:mi>x</mml:mi></mml:math> is'), "x is")
        self.assertEqual(clean_text("CO<sub>2</sub> and PM<sub>2.5</sub>"), "CO2 and PM2.5")

    def test_mentions(self):
        text = "Study in @TheLancet by @Karl_Lauterbach, says @user"
        self.assertEqual(clean_text(text), "Study in by , says")
        self.assertEqual(
            clean_text(text, keep_mentions=True), "Study in The Lancet by Karl Lauterbach , says"
        )
        self.assertEqual(clean_text("@PNASNews", keep_mentions=True), "PNAS News")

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
