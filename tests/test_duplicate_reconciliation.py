# tests/test_duplicate_reconciliation.py

"""Safety checks for reviewed duplicate reconciliation normalization."""
import unittest

from novara.data.reconcile_reviewed_duplicates import compact


class DuplicateReconciliationTests(unittest.TestCase):
    def test_navigation_and_punctuation_variants_normalize(self):
        self.assertEqual(
            compact("Home > A headline.\u2026"),
            compact("A headline"),
        )

    def test_word_boundaries_are_preserved(self):
        self.assertNotEqual(compact("గ్రామంలో3"), compact("గ్రామంలో 3"))
        self.assertNotEqual(compact("ਪੁੱਛਦੇ ਸੀ"), compact("ਪੁੱਛ ਦੇ ਸੀ"))


if __name__ == "__main__":
    unittest.main(verbosity=2)