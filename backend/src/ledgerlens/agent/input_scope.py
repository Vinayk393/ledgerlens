"""Conservative public-entry validation; never substitute credit cards for another product.

This check does not participate in the frozen direct-agent model experiment.
"""

import re

OTHER_PRODUCTS = r"(?:mortgage|student[- ]loan|auto[- ]loan|payday[- ]loan|debt[- ]collection|credit[- ]report(?:ing)?|prepaid[- ]card)"


def validate_question_scope(question: str) -> str:
    explicit_other = re.search(
        r"\b" + OTHER_PRODUCTS + r"\s+complaints?\b", question, re.IGNORECASE
    )
    credit_cards = re.search(r"\bcredit[- ]cards?\b", question, re.IGNORECASE)
    other_subject = re.search(
        r"\bcomplaints?\s+(?:about|for|on)\s+(?:a\s+|an\s+|the\s+)?"
        + OTHER_PRODUCTS
        + r"\b",
        question,
        re.IGNORECASE,
    )
    if explicit_other or (other_subject and not credit_cards):
        raise ValueError(
            "This workspace contains Credit card complaints only. Other products cannot be compared or substituted."
        )
    # Permit the documented exclusive end boundary of the complete snapshot.
    scoped = question
    if re.search(r"\b202[45]\b", question):
        scoped = re.sub(r"\b2026-01-01\b", "exclusive snapshot end", question)
    if any(
        int(year) not in (2024, 2025) for year in re.findall(r"\b20\d{2}\b", scoped)
    ):
        raise ValueError(
            "Received-date scope is limited to 2024–2025. Specify periods inside this frozen snapshot; other years are unavailable."
        )
    # The compact model adapter exposes quarter labels and the whole snapshot.
    # Reject narrower/annual natural-language windows instead of approximating them.
    quarter = re.search(r"\bQ[1-4]\b", question, re.IGNORECASE)
    record = re.search(r"complaint\s+\d{1,12}\b", question, re.IGNORECASE)
    whole_snapshot = bool(
        re.search(
            r"\b(?:full|whole|entire|complete)\b.*\bsnapshot\b", question, re.IGNORECASE
        )
    )
    whole_boundaries = "2024-01-01" in question and "2026-01-01" in question
    dated_analysis = bool(
        re.search(r"\b20\d{2}\b", scoped)
        and re.search(
            r"\bcount\b|\bhow many\b|\bcompar(?:e|ison)\b|\bnarrative|\bexcerpts?\b",
            question,
            re.IGNORECASE,
        )
    )
    if dated_analysis and not (quarter or record or whole_snapshot or whole_boundaries):
        raise ValueError(
            "The local question workflow currently accepts explicit quarters (for example Q2 2025) or the whole 2024–2025 snapshot. Specify that scope; other date windows will not be approximated."
        )
    return question
