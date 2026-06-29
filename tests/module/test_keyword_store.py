"""Test keyword store."""

import os
import tempfile
import unittest

from module.app import Application
from module.keyword_store import KeywordStore
from tests.test_common import MockMessage


class KeywordStoreTestCase(unittest.TestCase):
    """Keyword store tests."""

    def test_add_match_remove_keywords(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = os.path.join(temp_dir, "keywords.db")
            store = KeywordStore(db_path)

            added, existed = store.add_keywords(["广告", "Promo", "广告"])
            self.assertEqual(["广告", "Promo"], added)
            self.assertEqual(["广告"], existed)
            self.assertEqual(["广告", "Promo"], store.list_keywords())
            self.assertEqual("Promo", store.match_text("limited PROMO today"))
            self.assertEqual("广告", store.match_text("这里包含广告内容"))

            removed, missing = store.remove_keywords(["promo", "missing"])
            self.assertEqual(["promo"], removed)
            self.assertEqual(["missing"], missing)
            self.assertIsNone(store.match_text("limited PROMO today"))
            self.assertEqual(1, store.remove_all())
            self.assertEqual([], store.list_keywords())

    def test_application_matches_message_text_and_caption(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            app = Application("", "")
            app.keyword_store = KeywordStore(os.path.join(temp_dir, "keywords.db"))
            app.add_skip_keywords(["广告", "promo"])

            text_message = MockMessage(id=1, text="PROMO code")
            caption_message = MockMessage(id=2, caption="这里有广告")
            clean_message = MockMessage(id=3, text="normal post")

            self.assertEqual("promo", app.message_match_skip_keyword(text_message))
            self.assertEqual("广告", app.message_match_skip_keyword(caption_message))
            self.assertIsNone(app.message_match_skip_keyword(clean_message))


if __name__ == "__main__":
    unittest.main()
