import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from translation import join_original_and_translation


class TestTranslation(unittest.TestCase):
    def test_join_keeps_english_and_adds_the_translation(self):
        claims = [
            {"id": "en_dev_1", "language": "en", "text": "English claim"},
            {"id": "de_dev_1", "language": "de", "text": "Deutscher Satz"},
        ]
        translated = [
            {"id": "en_dev_1", "language": "en", "text": "English claim"},
            {"id": "de_dev_1", "language": "de", "text": "German sentence"},
        ]
        combined = join_original_and_translation(claims, translated)
        self.assertEqual(combined[0]["text"], "English claim")
        self.assertEqual(combined[1]["text"], "Deutscher Satz German sentence")
        self.assertEqual(combined[1]["language"], "de")


if __name__ == "__main__":
    unittest.main()
