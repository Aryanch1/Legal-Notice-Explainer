#!/usr/bin/env python3
"""
Legal Notice Explainer - core logic and command line tool.

Paste any legal notice, agreement clause, or official letter and get a
plain-words explanation: what the document is, what it claims or asks,
the dates and deadlines inside it, the money amounts, the hard words
explained, what happens if you ignore it, and sensible next steps.

This tool EXPLAINS documents only. It is not legal advice. For anything
serious, consult a qualified lawyer.

Usage:
    python explain_legal.py notice.txt
    python explain_legal.py            (then paste text, end with Ctrl-D)
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GLOSSARY_PATH = HERE / "glossary.json"

DISCLAIMER = (
    "This is an explanation of the document in plain words only. "
    "It is NOT legal advice. If the matter is serious, involves a court, "
    "a large amount of money, or a deadline you might miss, consult a "
    "qualified lawyer before you act."
)

MONTHS = (
    "january|february|march|april|may|june|july|august|september|october|"
    "november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
)

DATE_PATTERNS = [
    # 12 March 2026 / 12th March, 2026
    re.compile(rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:{MONTHS})\.?,?\s+\d{{4}}\b", re.I),
    # March 12, 2026
    re.compile(rf"\b(?:{MONTHS})\.?\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+\d{{4}}\b", re.I),
    # 12/03/2026, 12-03-2026, 12.03.2026
    re.compile(r"\b\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}\b"),
    # 2026-03-12
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
]

RELATIVE_DEADLINE = re.compile(
    r"\bwithin\s+(\d{1,3})\s+(days?|weeks?|months?)\b"
    r"(?:\s+of\s+(receipt|receiving|service|the\s+date\s+of\s+this\s+notice|this\s+notice))?",
    re.I,
)
NOTICE_PERIOD_PHRASE = re.compile(
    r"\b(\d{1,3})\s+(days?|weeks?|months?)['\u2019]?\s+notice\b", re.I
)

MONEY_PATTERNS = [
    # Rs. 5,00,000 / Rs 5000 / INR 25,000 / ₹ 1,000
    re.compile(
        r"(?:Rs\.?|INR|\u20B9)\s*[\d,]+(?:\.\d{1,2})?(?:\s*(?:lakhs?|crores?|thousand))?",
        re.I,
    ),
    # 5,00,000 rupees / 5000 dollars
    re.compile(
        r"\b[\d,]+(?:\.\d{1,2})?\s*(?:rupees|dollars|pounds|euros)\b", re.I
    ),
    # $ 5,000 / $5,000.00
    re.compile(r"\$\s*[\d,]+(?:\.\d{1,2})?"),
]

SECTION_PATTERNS = [
    # Section 138 of the Negotiable Instruments Act, 1881
    re.compile(
        r"\b[Ss]ection\s+\d+[A-Za-z]?(?:\s*\([^)]*\))?\s+of\s+the\s+"
        r"[A-Z][A-Za-z&.,' ]+?Act(?:,?\s*\d{4})?",
    ),
    # under section 80C / u/s 138 / Section 420 IPC
    re.compile(
        r"\b(?:under\s+)?[Ss]ection\s+\d+[A-Za-z]?(?:\s+of\s+(?:the\s+)?[A-Z]{2,6})?\b"
    ),
    re.compile(r"\bu/s\s+\d+[A-Za-z]?\b", re.I),
]

PARTY_PATTERNS = [
    re.compile(
        r"\bbetween\s+(.+?)\s+and\s+(.+?)"
        r"(?=\s*\(hereinafter|\s+(?:for|dated|having|residing)\b|[;\n]|,\s|\.$)",
        re.I | re.S,
    ),
    re.compile(r"\bentered into by and between\s+(.+?)\s+and\s+(.+?)(?=[.;\n])", re.I | re.S),
]

OBLIGATION_WORDS = re.compile(
    r"\b(shall|must|required to|is required|are required|failing which|"
    r"will be liable|shall be liable|obliged to|undertakes? to|agrees? to pay|"
    r"liable to pay)\b",
    re.I,
)

DOC_KEYWORDS = [
    ("legal notice / demand notice",
     ["legal notice", "demand notice", "notice under", "through my client",
      "instructed by my client", "advocate"]),
    ("court summons",
     ["summons", "you are hereby summoned", "appear before", "court of"]),
    ("rental / lease agreement",
     ["rent agreement", "rental agreement", "lease agreement", "landlord",
      "tenant", "monthly rent"]),
    ("employment document",
     ["offer letter", "appointment letter", "termination of employment",
      "relieving", "full and final"]),
    ("loan / recovery notice",
     ["loan account", "outstanding dues", "emi", "npa", "recall notice",
      "amount due"]),
    ("consumer complaint",
     ["consumer forum", "consumer complaint", "deficiency in service",
      "unfair trade practice"]),
    ("agreement / contract",
     ["agreement", "contract", "terms and conditions", "clause"]),
]


def load_glossary(path=GLOSSARY_PATH):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


ABBREVIATIONS = ("M/s", "Mrs", "Mr", "Ms", "Dr", "Rs", "No", "St", "u/s", "vs")


def split_sentences(text):
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    # protect abbreviations like "Rs." and "Mr." so they are not read as
    # the end of a sentence
    protected = text
    for abbr in ABBREVIATIONS:
        protected = protected.replace(abbr + ".", abbr + "\u0001")
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'])", protected)
    return [p.replace("\u0001", ".").strip() for p in parts if p.strip()]


def find_dates(text):
    found = []
    for pat in DATE_PATTERNS:
        for m in pat.finditer(text):
            found.append(m.group(0).strip())
    # relative deadlines count as dates/deadlines too
    for m in RELATIVE_DEADLINE.finditer(text):
        found.append(m.group(0).strip())
    for m in NOTICE_PERIOD_PHRASE.finditer(text):
        found.append(m.group(0).strip())
    # keep order of first appearance, drop duplicates (case-insensitive)
    seen, ordered = set(), []
    lower_text = text.lower()
    for item in sorted(found, key=lambda s: lower_text.find(s.lower())):
        key = item.lower()
        if key not in seen:
            seen.add(key)
            ordered.append(item)
    return ordered


def find_money(text):
    found = []
    for pat in MONEY_PATTERNS:
        for m in pat.finditer(text):
            value = m.group(0).strip()
            # skip bare date-like or empty matches
            if re.search(r"\d", value):
                found.append(value)
    seen, ordered = set(), []
    lower_text = text.lower()
    for item in sorted(found, key=lambda s: lower_text.find(s.lower())):
        key = re.sub(r"\s+", " ", item.lower())
        if key not in seen:
            seen.add(key)
            ordered.append(item)
    return ordered


def find_sections(text):
    spans = []
    for pat in SECTION_PATTERNS:
        for m in pat.finditer(text):
            spans.append((m.start(), m.end(), m.group(0).strip(" ,.")))
    # longest match wins where matches overlap (e.g. a full
    # "Section 138 of the ... Act, 1881" beats a bare "under Section 138")
    spans.sort(key=lambda s: s[1] - s[0], reverse=True)
    kept = []
    for start, end, value in spans:
        if any(start < k_end and end > k_start for k_start, k_end, _ in kept):
            continue
        kept.append((start, end, value))
    kept.sort(key=lambda s: s[0])
    seen, ordered = set(), []
    for _, _, value in kept:
        key = value.lower()
        if key not in seen:
            seen.add(key)
            ordered.append(value)
    return ordered


def _clean_party_name(raw):
    # drop any "(hereinafter called ...)" style tail and trailing quotes
    name = raw.split("(")[0]
    name = re.sub(r"\s+", " ", name).strip(" ,.\"'")
    return name


def find_parties(text):
    parties = []
    for pat in PARTY_PATTERNS:
        m = pat.search(text)
        if m:
            for group in m.groups():
                name = _clean_party_name(group)
                if 2 < len(name) <= 90 and name.lower() not in (
                    p.lower() for p in parties
                ):
                    parties.append(name)
            if parties:
                break
    return parties


def glossary_hits(text, glossary):
    low = text.lower()
    hits = []
    for term, meaning in glossary.items():
        if re.search(r"\b" + re.escape(term) + r"\b", low):
            hits.append((term, meaning))
    return hits


_SIMPLIFY_PATTERN = None


def simplify_sentence(sentence, glossary):
    """Replace glossary terms in a sentence with plain words in brackets.

    Single pass: text inserted for one term is never re-scanned for another,
    so brackets never nest.
    """
    global _SIMPLIFY_PATTERN
    if _SIMPLIFY_PATTERN is None:
        terms = sorted(glossary, key=len, reverse=True)
        _SIMPLIFY_PATTERN = re.compile(
            r"\b(" + "|".join(re.escape(t) for t in terms) + r")\b", re.I
        )

    def repl(match):
        term = match.group(1)
        meaning = glossary.get(term.lower())
        if meaning is None:
            return term
        return f"{term} [{_short_gloss(meaning)}]"

    return _SIMPLIFY_PATTERN.sub(repl, sentence)


def _short_gloss(meaning):
    first = meaning.split(". ")[0].rstrip(".")
    return first[0].lower() + first[1:] if first else meaning


def classify(text):
    low = text.lower()
    best, best_score = "document", 0
    for label, keys in DOC_KEYWORDS:
        score = sum(1 for k in keys if k in low)
        if score > best_score:
            best, best_score = label, score
    return best


def explain(text, glossary=None):
    """Return a dict with all explanation sections for the given text."""
    if glossary is None:
        glossary = load_glossary()
    text = (text or "").strip()
    if not text:
        return {
            "error": "No text was given. Paste a notice, a clause, or a letter first.",
            "disclaimer": DISCLAIMER,
        }

    sentences = split_sentences(text)
    obligations = [s for s in sentences if OBLIGATION_WORDS.search(s)]
    hits = glossary_hits(text, glossary)

    saying = []
    for s in sentences[:8]:
        saying.append(simplify_sentence(s, glossary))

    doc_type = classify(text)
    parties = find_parties(text)
    dates = find_dates(text)
    money = find_money(text)
    sections = find_sections(text)

    if doc_type in ("legal notice / demand notice", "loan / recovery notice",
                    "court summons"):
        ignore = (
            "Ignoring a notice like this is risky. The sender can go to court, "
            "and the court may decide the case without hearing your side. "
            "Deadlines in the notice keep running even if you do nothing."
        )
    elif "agreement" in doc_type or "contract" in doc_type:
        ignore = (
            "If you have signed this, its terms bind you even if you never "
            "read them closely. Ignoring a duty in it can mean penalties, "
            "loss of a deposit, or the other side ending the agreement."
        )
    else:
        ignore = (
            "Ignoring an official document can close doors quietly: deadlines "
            "pass, rights lapse, and the other side's version becomes the only "
            "one on record. At minimum, keep the document and note its dates."
        )

    steps = []
    if dates:
        steps.append(
            "Write down every date and deadline from the list above in your "
            "calendar today, with a reminder two days earlier."
        )
    if money:
        steps.append(
            "Check the money figures against your own records (bank statements, "
            "receipts, the signed agreement) before you agree they are correct."
        )
    if obligations:
        steps.append(
            "Go through the 'things you must do or face' list and mark which "
            "ones you have already done and which are still open."
        )
    steps.append(
        "Reply in writing (email or registered post) and keep a copy. A written "
        "reply creates a record; a phone call does not."
    )
    steps.append(
        "Do not sign anything new, and do not pay anything, until you "
        "understand this document fully."
    )
    if doc_type in ("legal notice / demand notice", "court summons",
                    "loan / recovery notice"):
        steps.append(
            "For a notice or summons, consult a lawyer now, while the reply "
            "deadline is still open. Most lawyers will read a notice and advise "
            "in one sitting."
        )

    return {
        "what_this_is": doc_type,
        "parties": parties,
        "what_they_are_saying": saying,
        "dates_and_deadlines": dates,
        "money_involved": money,
        "sections_referenced": sections,
        "obligations": obligations,
        "words_explained": [
            {"term": t, "meaning": m} for t, m in hits
        ],
        "if_you_ignore_this": ignore,
        "suggested_next_steps": steps,
        "disclaimer": DISCLAIMER,
    }


def render_text(result):
    if "error" in result:
        return result["error"] + "\n\n" + result["disclaimer"]

    lines = []
    lines.append("=" * 64)
    lines.append("WHAT THIS IS")
    lines.append("=" * 64)
    lines.append(f"This looks like a: {result['what_this_is']}")
    if result["parties"]:
        lines.append("Between / involving: " + "  |  ".join(result["parties"]))
    if result["sections_referenced"]:
        lines.append(
            "Laws it refers to: " + "; ".join(result["sections_referenced"])
        )
    lines.append("")
    lines.append("-" * 64)
    lines.append("WHAT THEY ARE SAYING (in plain words)")
    lines.append("-" * 64)
    for s in result["what_they_are_saying"]:
        lines.append(f"  - {s}")
    lines.append("")
    lines.append("-" * 64)
    lines.append("DATES AND DEADLINES")
    lines.append("-" * 64)
    if result["dates_and_deadlines"]:
        for d in result["dates_and_deadlines"]:
            lines.append(f"  - {d}")
    else:
        lines.append("  No clear dates or deadlines were found in the text.")
    lines.append("")
    lines.append("-" * 64)
    lines.append("MONEY INVOLVED")
    lines.append("-" * 64)
    if result["money_involved"]:
        for m in result["money_involved"]:
            lines.append(f"  - {m}")
    else:
        lines.append("  No money amounts were found in the text.")
    lines.append("")
    lines.append("-" * 64)
    lines.append("THINGS YOU MUST DO OR FACE (obligation sentences)")
    lines.append("-" * 64)
    if result["obligations"]:
        for o in result["obligations"]:
            lines.append(f"  - {o}")
    else:
        lines.append("  No direct obligation sentences were flagged.")
    lines.append("")
    lines.append("-" * 64)
    lines.append("WORDS EXPLAINED")
    lines.append("-" * 64)
    if result["words_explained"]:
        for w in result["words_explained"]:
            lines.append(f"  - {w['term']}: {w['meaning']}")
    else:
        lines.append("  No glossary words were found in the text.")
    lines.append("")
    lines.append("-" * 64)
    lines.append("IF YOU IGNORE THIS")
    lines.append("-" * 64)
    lines.append("  " + result["if_you_ignore_this"])
    lines.append("")
    lines.append("-" * 64)
    lines.append("SUGGESTED NEXT STEPS")
    lines.append("-" * 64)
    for i, step in enumerate(result["suggested_next_steps"], 1):
        lines.append(f"  {i}. {step}")
    lines.append("")
    lines.append("=" * 64)
    lines.append("IMPORTANT")
    lines.append("=" * 64)
    lines.append(result["disclaimer"])
    return "\n".join(lines)


def main(argv):
    if len(argv) > 1:
        text = Path(argv[1]).read_text(encoding="utf-8", errors="replace")
    else:
        text = sys.stdin.read()
    print(render_text(explain(text)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
