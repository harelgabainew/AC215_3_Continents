import re

# Sentences in FRED notes about licensing, contacts, or data availability rather
# than what the series measures. Any sentence matching one of these is dropped.
BOILERPLATE = re.compile(
    "|".join(
        [
            r"copyright",
            r"reprinted with permission",
            r"written (approval|permission)",
            r"terms of use",
            r"\bice data\b",  # ICE Data licensing; not "price data"
            r"top level data",
            r"^starting (in|with)",
            r"for (more|further) information",
            r"for questions",
            r"please (visit|see|contact)",
            r"the source code is",
            r"data is delayed",
            r"go to the source",
            r"cited as follows",
            r"accessed on",
        ]
    ),
    re.IGNORECASE,
)
LINKS_AND_TAGS = re.compile(
    # A link in parentheses; the URL may itself contain one level of parentheses.
    r"\s*\(https?://(?:[^()\s]|\([^()\s]*\))*\)"
    # A bare link. Trailing punctuation stays, so "see https://x. Next" still
    # ends the sentence.
    r"|\s*https?://\S+?(?=[.,;:!?)\]]*(?:\s|$))"
    r"|<[^>]+>"
)
# A period left directly after sentence punctuation once a link between them is
# removed ("1-6. <link>." becomes "1-6. ."). Ellipses are not affected.
DOUBLED_PERIOD = re.compile(r"(?<!\.)([.!?])\s*\.(?=\s|$)")
# A sentence ends at a line break, or at ".", "!" or "?" followed by a capital letter.
# The space is optional because FRED sometimes omits it ("United States.For more").
# The character before the period must be lowercase, a digit, or ")" so that
# abbreviations such as "U.S." are not split.
SENTENCE_END = re.compile(r"\n+|(?<=[a-z0-9)][.!?])\s*(?=[A-Z])")


def clean_notes(notes: str) -> list[str]:
    """The sentences of the notes that describe the series, with whitespace collapsed."""
    text = DOUBLED_PERIOD.sub(r"\1", LINKS_AND_TAGS.sub("", notes.replace("�", "")))
    sentences = (" ".join(s.split()) for s in SENTENCE_END.split(text))
    return [s for s in sentences if s and not BOILERPLATE.search(s)]
