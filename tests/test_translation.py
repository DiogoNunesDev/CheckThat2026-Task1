import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import translation
from translation import is_cached, join_original_and_translation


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

    def test_cache_needs_the_same_text_and_model(self):
        cache = {"de_dev_1": {"source": "Satz", "model": "m", "text": "Sentence"}}
        self.assertTrue(is_cached(cache, {"id": "de_dev_1", "text": "Satz"}, "m"))
        self.assertFalse(is_cached(cache, {"id": "de_dev_1", "text": "Neuer Satz"}, "m"))
        self.assertFalse(is_cached(cache, {"id": "de_dev_1", "text": "Satz"}, "other"))
        self.assertFalse(is_cached(cache, {"id": "de_dev_2", "text": "Satz"}, "m"))

    def test_a_cache_cut_short_is_read_as_empty(self):
        saved_cache = translation.CACHE
        with tempfile.TemporaryDirectory() as folder:
            translation.CACHE = Path(folder) / "claims.json"
            try:
                translation.CACHE.write_text('{"de_dev_1": {"source": "Sa', encoding="utf-8")
                self.assertEqual(translation.load_cache(), {})
                claims = [{"id": "en_dev_1", "language": "en", "split": "dev", "text": "English"}]
                self.assertEqual(translation.translate(claims)[0]["text"], "English")
            finally:
                translation.CACHE = saved_cache


if __name__ == "__main__":
    unittest.main()
