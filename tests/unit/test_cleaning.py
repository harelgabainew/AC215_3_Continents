# Cleaning FRED notes: drops copyright, code and links; splits sentences.
import unittest

from services.rag_api.cleaning import clean_notes


class CleanNotesTests(unittest.TestCase):
    # Fragments are taken from real FRED notes.

    def test_drops_copyright_in_the_same_paragraph_as_the_definition(self) -> None:
        notes = (
            "VIX measures market expectation of near term volatility conveyed by stock "
            "index option prices. Copyright, 2016, Chicago Board Options Exchange, Inc. "
            "Reprinted with permission."
        )
        self.assertEqual(
            " ".join(clean_notes(notes)),
            "VIX measures market expectation of near term volatility conveyed by stock "
            "index option prices.",
        )

    def test_drops_source_code_paragraph_without_losing_the_next_one(self) -> None:
        notes = (
            "The series comes from the 'Current Population Survey (Household Survey)'\n\n"
            "The source code is: LNS11300000\n\n"
            "The Labor Force Participation Rate is defined by the Current Population Survey."
        )
        self.assertNotIn("source code", " ".join(clean_notes(notes)))
        self.assertIn(
            "The Labor Force Participation Rate is defined",
            " ".join(clean_notes(notes)),
        )

    def test_removes_links_and_keeps_abbreviations_whole(self) -> None:
        notes = (
            "For a more accurate detection, the core CPI "
            "(CPILFESL (https://fred.stlouisfed.org/series/CPILFESL)) is often used in the U.S. economy."
        )
        self.assertEqual(
            " ".join(clean_notes(notes)),
            "For a more accurate detection, the core CPI (CPILFESL) is often used in the U.S. economy.",
        )

    def test_splits_sentences_when_the_space_is_missing(self) -> None:
        notes = (
            "GDP is the market value of the goods and services produced in the United States."
            "For more information, see the Guide to the National Income and Product Accounts."
        )
        self.assertEqual(
            " ".join(clean_notes(notes)),
            "GDP is the market value of the goods and services produced in the United States.",
        )

    def test_keeps_notes_without_boilerplate(self) -> None:
        notes = (
            "Positive values of the NFCI indicate financial conditions that are tighter "
            "than average."
        )
        self.assertEqual(" ".join(clean_notes(notes)), notes)


if __name__ == "__main__":
    unittest.main()
