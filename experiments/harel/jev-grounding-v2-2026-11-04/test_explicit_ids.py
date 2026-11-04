"""Source-ID policy and immutable augmentation checks; no service/model calls."""

from copy import deepcopy
import unittest
from unittest.mock import patch

from explicit_ids import explicit_series_ids, explicit_series_mentions
from retrieval import augment_explicit_ids


CATALOG = {sid: {} for sid in ("UNRATE", "PAYEMS", "GDP", "PCE", "PCEPI", "M2", "M2SL", "ICSA", "IC4WSA")}


class ExplicitIdentifierTests(unittest.TestCase):
    def test_markers_are_case_insensitive_and_source_ordered(self):
        text = "First claims (icsa), output `gdp`, and series ID: PAYEMS are discussed."
        self.assertEqual(explicit_series_ids(text, CATALOG), ["ICSA", "GDP", "PAYEMS"])
        for row in explicit_series_mentions(text, CATALOG):
            self.assertEqual(text[row["start"]:row["end"]], row["text"])

    def test_leading_identifier_stays_visible_despite_contradictory_prose(self):
        self.assertEqual(explicit_series_ids("unrate describes total payroll employment.", CATALOG), ["UNRATE"])
        self.assertEqual(explicit_series_ids("The UNRATE declined.", CATALOG), ["UNRATE"])

    def test_longer_reviewed_phrases_do_not_inject_their_mapped_series(self):
        for text in ("PCE inflation rose.", "The pce inflation fell.", "M2 money supply rose."):
            with self.subTest(text=text):
                self.assertEqual(explicit_series_ids(text, CATALOG), [])

    def test_explicit_markers_override_longer_phrase_suppression(self):
        self.assertEqual(explicit_series_ids("PCE inflation (PCE) rose.", CATALOG), ["PCE"])

    def test_natural_mid_sentence_words_and_unknown_ids_are_not_constraints(self):
        for text in ("We compare GDP and PCE levels.", "Initial claims increased.", "The output (NOTINCATALOG) rose.", "UNRATEX rose."):
            with self.subTest(text=text):
                self.assertEqual(explicit_series_ids(text, CATALOG), [])

    def test_deduplicates_without_reading_catalog_labels(self):
        catalog = deepcopy(CATALOG)
        catalog["UNRATE"]["expected"] = "PAYEMS"
        self.assertEqual(explicit_series_ids("UNRATE and (unrate) and `UNRATE`", catalog), ["UNRATE"])

    def test_augmentation_preserves_original_pool_and_records_real_lookup(self):
        text = "Initial claims (icsa) rose."
        original = {"status": "ok", "query": text, "top_k": 5,
                    "candidate_context": [{"series_id": "IC4WSA"}], "scope": "original"}
        before = deepcopy(original)
        exact = {"query": "ICSA", "candidate_context": [{"series_id": "ICSA"}],
                 "candidate_provenance": [{"match_type": "exact_id"}]}
        with patch("retrieval.load_catalog", return_value=CATALOG), patch("retrieval.retrieve", return_value=exact) as search:
            result = augment_explicit_ids(text, original)
        search.assert_called_once_with("ICSA", top_k=1, base_url="http://127.0.0.1:8001")
        self.assertEqual(original, before)
        self.assertEqual([r["series_id"] for r in result["candidate_context"]], ["IC4WSA", "ICSA"])
        self.assertEqual(result["explicit_id_augmentation"]["added_series_ids"], ["ICSA"])

    def test_existing_source_id_does_not_trigger_duplicate_lookup(self):
        original = {"status": "ok", "query": "(icsa) rose.", "top_k": 5,
                    "candidate_context": [{"series_id": "ICSA"}]}
        with patch("retrieval.load_catalog", return_value=CATALOG), patch("retrieval.retrieve") as search:
            result = augment_explicit_ids(original["query"], original)
        search.assert_not_called()
        self.assertEqual(result["explicit_id_augmentation"]["added_series_ids"], [])

    def test_wrong_exact_lookup_fails_instead_of_substituting(self):
        original = {"status": "ok", "query": "(icsa) rose.", "top_k": 5, "candidate_context": []}
        wrong = {"candidate_context": [{"series_id": "IC4WSA"}], "candidate_provenance": [{"match_type": "exact_id"}]}
        with patch("retrieval.load_catalog", return_value=CATALOG), patch("retrieval.retrieve", return_value=wrong):
            with self.assertRaises(ValueError):
                augment_explicit_ids(original["query"], original)

    def test_prior_failure_is_preserved(self):
        original = {"status": "error", "query": "(icsa) rose.", "top_k": 5, "error_type": "TimeoutError"}
        with patch("retrieval.retrieve") as search:
            result = augment_explicit_ids(original["query"], original)
        search.assert_not_called()
        self.assertEqual(result["status"], "error")
        self.assertFalse(result["explicit_id_augmentation_applied"])


if __name__ == "__main__":
    unittest.main()
