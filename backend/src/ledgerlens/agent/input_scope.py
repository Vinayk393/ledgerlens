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


# Standard USPS geography names, used only to reject an unambiguous scope mismatch.
STATE_NAMES_TO_CODES = dict(
    pair.split(":")
    for pair in (
        "Alabama:AL|Alaska:AK|Arizona:AZ|Arkansas:AR|California:CA|Colorado:CO|"
        "Connecticut:CT|Delaware:DE|District of Columbia:DC|Florida:FL|Georgia:GA|"
        "Hawaii:HI|Idaho:ID|Illinois:IL|Indiana:IN|Iowa:IA|Kansas:KS|Kentucky:KY|"
        "Louisiana:LA|Maine:ME|Maryland:MD|Massachusetts:MA|Michigan:MI|Minnesota:MN|"
        "Mississippi:MS|Missouri:MO|Montana:MT|Nebraska:NE|Nevada:NV|New Hampshire:NH|"
        "New Jersey:NJ|New Mexico:NM|New York:NY|North Carolina:NC|North Dakota:ND|"
        "Ohio:OH|Oklahoma:OK|Oregon:OR|Pennsylvania:PA|Rhode Island:RI|South Carolina:SC|"
        "South Dakota:SD|Tennessee:TN|Texas:TX|Utah:UT|Vermont:VT|Virginia:VA|"
        "Washington:WA|West Virginia:WV|Wisconsin:WI|Wyoming:WY|Puerto Rico:PR|Guam:GU|"
        "Virgin Islands:VI"
    ).split("|")
)


def validate_selected_scope(question: str, name: str, arguments: dict) -> None:
    """Reject obvious geography substitution; never rewrite a model's arguments.

    This is a conservative check, not a general natural-language parser. Multi-state
    questions still require clarification rather than a silent single-state answer.
    """
    if name == "get_complaint":
        return
    from ledgerlens.agent.capabilities import STATE_CODES

    states = set(re.findall(r"\b(?:" + "|".join(STATE_CODES) + r")\b", question))
    for label, code in STATE_NAMES_TO_CODES.items():
        # Longest-state-name matches avoid treating West Virginia as Virginia.
        if re.search(r"\b" + re.escape(label) + r"\b", question, re.I):
            states.add(code)
    if re.search(r"\bWest Virginia\b", question, re.I):
        without = re.sub(r"\bWest Virginia\b", "", question, flags=re.I)
        if not re.search(r"\bVirginia\b|\bVA\b", without, re.I):
            states.discard("VA")
    if re.search(r"\bmissing geography\b|state=MISSING", question, re.I):
        states.add("MISSING")
    national = bool(
        re.search(
            r"\bnationwide\b|\bnational(?:ly)?(?: credit.card)? complaints?\b|\bUnited States\b",
            question,
            re.I,
        )
    )
    if len(states) > 1 or (states and national):
        raise ValueError(
            "Multiple geographies require separate explicit analyses; do not choose one silently"
        )
    if len(states) == 1 and arguments.get("state") != next(iter(states)):
        raise ValueError(
            "Selected state differs from the explicit question geography; correct the state filter"
        )
    if national and arguments.get("state") is not None:
        raise ValueError("A national question requires no state filter")
