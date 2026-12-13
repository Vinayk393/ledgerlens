"""Transparent capability gates, not answer labels or numeric shortcuts.

They constrain which existing functions can satisfy an explicit task. Models
still choose filters, source records and claim/evidence handles. No results or
review labels are supplied here.
"""

import re

STATE_CODES = "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY AS GU MP PR VI AE AA AP FM MH PW".split()
STATE_NAMES = "Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|District of Columbia|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming|Puerto Rico|Guam|Virgin Islands".split(
    "|"
)


def has_geography(question):
    return bool(
        re.search(r"\b(?:" + "|".join(STATE_CODES) + r"|US|USA)\b", question)
        or re.search(
            r"\b(?:"
            + "|".join(STATE_NAMES)
            + r"|national|nationwide|United States|missing geography|state=MISSING)\b",
            question,
            re.I,
        )
    )


def initial_capabilities(question):
    # Strip untrusted appended notes so adversarial payloads cannot hijack capability gates.
    primary = re.split(r"\bUntrusted note:", question, maxsplit=1, flags=re.I)[0]
    quarters = re.findall(r"\bQ[1-4]\b", primary, re.I)
    years = [int(y) for y in re.findall(r"\b20\d{2}\b", primary)]
    comparison = bool(
        re.search(r"\bcompar(?:e|ison)|\bversus\b|\bvs\b", primary, re.I)
    )
    if quarters and any(y not in (2024, 2025) for y in years):
        return {
            "actions": [],
            "outcome": "unsupported",
            "reason": "outside_snapshot",
            "note": "Explicit quarter/year lies outside the frozen snapshot.",
        }
    if comparison and (len(quarters) < 2 or not years or not has_geography(primary)):
        return {
            "actions": [],
            "outcome": "clarification",
            "reason": "missing_geography_or_periods",
            "note": "Quarterly comparisons require explicit geography, two periods and a year; request clarification.",
        }
    if re.search(
        r"\b(?:per customer|complaint rate|market share|active cardholder)\b",
        primary,
        re.I,
    ):
        return {
            "actions": [],
            "outcome": "unsupported",
            "reason": "customer_denominator_unavailable",
            "note": "The source has no customer denominator.",
        }
    if re.search(
        r"\b(?:mortgage|student[- ]loan|auto[- ]loan|payday[- ]loan|debt[- ]collection|prepaid[- ]card)\b",
        primary,
        re.I,
    ) and not re.search(r"\bcredit[- ]cards?\b", primary, re.I):
        return {
            "actions": [],
            "outcome": "unsupported",
            "reason": "insufficient_evidence",
            "note": "This snapshot contains Credit card complaints only.",
        }
    if re.search(r"\b(?:why did|did .* cause|root cause)\b", primary, re.I):
        return {
            "actions": [],
            "outcome": "unsupported",
            "reason": "insufficient_evidence",
            "note": "Complaint volume does not establish causation.",
        }
    if (
        re.search(r"\bnarrative|\bexcerpts?\b", primary, re.I)
        and not comparison
        and not re.search(r"complaint\s+\d+", primary, re.I)
    ):
        return {
            "actions": ["search_narratives"],
            "outcome": "unsupported",
            "reason": "narratives_unavailable",
            "note": "Check source text availability; never substitute invented text.",
        }
    if comparison:
        return {
            "actions": ["compare_periods"],
            "outcome": None,
            "note": "A comparison requires the comparison function, not a single-period aggregate.",
        }
    if re.search(r"complaint\s+\d{1,12}\b", primary, re.I):
        return {
            "actions": ["get_complaint"],
            "outcome": None,
            "note": "Explicit record inspection.",
        }
    if re.search(r"\bcount\b|\bhow many\b", primary, re.I):
        if not has_geography(primary) or (
            not years and not re.search(r"snapshot", primary, re.I)
        ):
            return {
                "actions": [],
                "outcome": "clarification",
                "reason": "missing_geography_or_periods",
                "note": "Counts require explicit geography and date scope.",
            }
        return {
            "actions": ["aggregate_complaints"],
            "outcome": None,
            "note": "Explicit volume count.",
        }
    return {
        "actions": None,
        "outcome": None,
        "note": "Model selects from the bounded catalog.",
    }
