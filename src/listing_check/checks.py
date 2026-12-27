"""The three workers. Each takes the advert text and returns a list of findings."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    worker: str
    code: str
    message: str
    quote: str = ""  # Exact words from the advert. Empty when something is missing.


# What a renter would expect to see. Edit this to match your own agency's checklist.
EXPECTED = {
    "rent": r"£\s?[\d,]+(?:\.\d+)?\s*(?:pcm|per month|a month|pw|per week)",
    "deposit": r"\bdeposit\b",
    "council_tax": r"council tax",
    "epc": r"\bepc\b|energy (?:rating|performance)",
    "available": r"\bavailable\b",
}

WORDING = {
    "benefits": (r"no (?:dss|benefits|housing benefit)|professionals only|working tenants only",
                 "May discourage people who receive benefits."),
    "children": (r"no (?:children|kids|families)", "May discourage people with children."),
    "bidding": (r"offers (?:over|above|in excess of)|best (?:and final )?offers?|highest offer",
                "Invites offers above the advertised rent."),
    "claim": (r"\b(?:guaranteed|best street|perfect|luxury|unrivalled)\b",
              "A claim that needs evidence or should be removed."),
}


def _money(text: str) -> float:
    return float(text.replace(",", ""))


def check_facts(advert: str) -> list[Finding]:
    """Report expected facts that the advert does not mention."""
    return [
        Finding("facts", f"missing_{name}", f"The advert does not mention: {name.replace('_', ' ')}.")
        for name, pattern in EXPECTED.items()
        if not re.search(pattern, advert, re.I)
    ]


def check_money(advert: str) -> list[Finding]:
    """Check that the sums agree with each other."""
    found: list[Finding] = []
    monthly = re.search(r"£\s?([\d,]+(?:\.\d+)?)\s*(?:pcm|per month|a month)", advert, re.I)
    weekly = re.search(r"£\s?([\d,]+(?:\.\d+)?)\s*(?:pw|per week)", advert, re.I)
    if monthly and weekly:
        expected = _money(weekly[1]) * 52 / 12
        if abs(expected - _money(monthly[1])) > 5:
            found.append(Finding("money", "rent_mismatch",
                                 f"The weekly rent works out at £{expected:,.2f} a month.", monthly[0]))
    # A tenancy deposit is capped at five weeks' rent when the yearly rent is under £50,000.
    deposit = re.search(r"deposit[^£.\n]{0,25}£\s?([\d,]+(?:\.\d+)?)", advert, re.I)
    if deposit and (monthly or weekly):
        yearly = _money(monthly[1]) * 12 if monthly else _money(weekly[1]) * 52
        cap = yearly / 52 * (5 if yearly < 50_000 else 6)
        if _money(deposit[1]) > cap + 1:
            found.append(Finding("money", "deposit_too_high",
                                 f"The deposit is above the cap of about £{cap:,.2f}.", deposit[0]))
    advance = re.search(r"(\d+|two|three|six|twelve) months'?’? rent (?:in advance|up ?front)", advert, re.I)
    if advance and advance[1] != "1":
        found.append(Finding("money", "rent_in_advance", "Asks for more than one month's rent in advance.", advance[0]))
    return found


def check_wording(advert: str) -> list[Finding]:
    """Flag phrases a person should look at again."""
    return [
        Finding("wording", code, message, match[0])
        for code, (pattern, message) in WORDING.items()
        if (match := re.search(pattern, advert, re.I))
    ]
