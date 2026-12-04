"""Tests for the Legal Notice Explainer core. Run: python -m unittest discover -s tests -v"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from explain_legal import explain, load_glossary  # noqa: E402

NOTICE = (ROOT / "samples" / "cheque_bounce_notice.txt").read_text(encoding="utf-8")
RENTAL = (ROOT / "samples" / "rental_agreement.txt").read_text(encoding="utf-8")


class TestGlossary(unittest.TestCase):
    def test_glossary_size(self):
        glossary = load_glossary()
        self.assertGreaterEqual(len(glossary), 40)

    def test_glossary_terms_have_plain_meanings(self):
        glossary = load_glossary()
        for term in ("whereas", "indemnify", "arbitration", "jurisdiction",
                     "summons", "affidavit", "breach", "liability", "waiver"):
            self.assertIn(term, glossary)
            self.assertGreater(len(glossary[term]), 30)


class TestNoticeExtraction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = explain(NOTICE)

    def test_classified_as_legal_notice(self):
        self.assertEqual(self.result["what_this_is"],
                         "legal notice / demand notice")

    def test_deadline_extracted(self):
        joined = " ".join(self.result["dates_and_deadlines"]).lower()
        self.assertIn("within 15 days of receipt", joined)

    def test_absolute_dates_extracted(self):
        joined = " ".join(self.result["dates_and_deadlines"])
        self.assertIn("12 March 2026", joined)
        self.assertIn("28 February 2026", joined)

    def test_money_claim_extracted(self):
        joined = " ".join(self.result["money_involved"])
        self.assertIn("5,00,000", joined)
        self.assertIn("11,000", joined)

    def test_section_reference_extracted(self):
        joined = " ".join(self.result["sections_referenced"])
        self.assertIn("Section 138", joined)
        self.assertIn("Negotiable Instruments Act", joined)

    def test_glossary_terms_explained(self):
        terms = {w["term"] for w in self.result["words_explained"]}
        self.assertIn("defendant", terms)
        self.assertIn("hereby", terms)
        self.assertIn("demand notice", terms)

    def test_obligations_flagged(self):
        joined = " ".join(self.result["obligations"]).lower()
        self.assertIn("shall pay", joined)
        self.assertIn("must also pay", joined)

    def test_disclaimer_present(self):
        self.assertIn("NOT legal advice", self.result["disclaimer"])


class TestRentalAgreement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = explain(RENTAL)

    def test_classified_as_rental(self):
        self.assertEqual(self.result["what_this_is"],
                         "rental / lease agreement")

    def test_parties_extracted(self):
        joined = " ".join(self.result["parties"])
        self.assertIn("Anil Deshpande", joined)
        self.assertIn("Sara Khan", joined)

    def test_obligations_flagged(self):
        obligations = self.result["obligations"]
        self.assertGreaterEqual(len(obligations), 3)
        joined = " ".join(obligations).lower()
        self.assertIn("monthly rent", joined)
        self.assertIn("must keep the flat", joined)

    def test_notice_period_extracted(self):
        joined = " ".join(self.result["dates_and_deadlines"]).lower()
        self.assertIn("30 days", joined)

    def test_money_extracted(self):
        joined = " ".join(self.result["money_involved"])
        self.assertIn("18,000", joined)
        self.assertIn("54,000", joined)

    def test_glossary_explains_hard_words(self):
        terms = {w["term"] for w in self.result["words_explained"]}
        for expected in ("hereinafter", "lock-in", "arbitration",
                         "jurisdiction", "consent", "indemnify"):
            self.assertIn(expected, terms)


class TestEmptyAndEdgeInput(unittest.TestCase):
    def test_empty_string(self):
        result = explain("")
        self.assertIn("error", result)
        self.assertIn("NOT legal advice", result["disclaimer"])

    def test_whitespace_only(self):
        result = explain("   \n  ")
        self.assertIn("error", result)

    def test_none_input(self):
        result = explain(None)
        self.assertIn("error", result)

    def test_plain_text_no_legal_content(self):
        result = explain("The cat sat on the mat. It was a sunny day.")
        self.assertNotIn("error", result)
        self.assertEqual(result["money_involved"], [])


class TestApi(unittest.TestCase):
    def test_flask_explain_endpoint(self):
        try:
            from app import app
        except ImportError:
            self.skipTest("Flask not installed")
        client = app.test_client()
        resp = client.post("/explain", json={"text": NOTICE})
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["what_this_is"], "legal notice / demand notice")
        self.assertIn("5,00,000", " ".join(data["money_involved"]))
        bad = client.post("/explain", json={"text": ""})
        self.assertEqual(bad.status_code, 400)
        health = client.get("/health")
        self.assertEqual(health.get_json()["status"], "ok")


if __name__ == "__main__":
    unittest.main()
