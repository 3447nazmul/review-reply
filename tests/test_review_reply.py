"""Fixture tests for review-reply. No network, no real business data:
every review below is invented for the test."""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import review_reply as rr

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SAMPLES = os.path.join(ROOT, "samples", "gbp-reviews.md")
SAMPLES_CSV = os.path.join(ROOT, "samples", "gbp-reviews.csv")
FIXTURES = json.load(open(os.path.join(ROOT, "config", "fixtures.json")))
AS_OF = date(2026, 11, 12)


def mk(text, stars=5, reviewer="Test Person", when="2026-11-10"):
    return {"reviewer": reviewer, "stars": stars,
            "date": rr.parse_date(when), "text": text}


def triage(items):
    return rr.triage_reviews(items, AS_OF)


class TestParsing(unittest.TestCase):
    def test_parses_md_sample(self):
        self.assertEqual(len(rr.load_reviews(SAMPLES)), 10)

    def test_parses_csv_sample(self):
        self.assertEqual(len(rr.load_reviews(SAMPLES_CSV)), 10)

    def test_csv_and_md_agree(self):
        md = triage(rr.load_reviews(SAMPLES))
        csv = triage(rr.load_reviews(SAMPLES_CSV))
        self.assertEqual([i["category"] for i in md],
                         [i["category"] for i in csv])

    def test_csv_missing_text_column_is_a_clear_error(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as fh:
            fh.write("reviewer,stars,date\nA,5,2026-11-10\n")
            path = fh.name
        try:
            with self.assertRaises(ValueError) as ctx:
                rr.load_reviews(path)
            self.assertIn("no review-text column", str(ctx.exception))
        finally:
            os.unlink(path)

    def test_csv_quoted_commas_emoji_and_blank_rows(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as fh:
            fh.write("reviewer,stars,date,text\n")
            fh.write('A,5,2026-11-10,"Loved it, best visit ever \U0001f60a"\n')
            fh.write("\n")
            fh.write('B,1,2026-11-09,"Terrible, worst wait, rude staff"\n')
            path = fh.name
        try:
            rows = rr.load_reviews(path)
            self.assertEqual(len(rows), 2)
            self.assertIn("Loved it, best visit", rows[0]["text"])
        finally:
            os.unlink(path)

    def test_md_and_csv_dates(self):
        self.assertEqual(rr.parse_date("2026-11-10"), date(2026, 11, 10))
        self.assertEqual(rr.parse_date("10/11/2026"), date(2026, 11, 10))
        self.assertEqual(rr.parse_date("10 Nov 2026"), date(2026, 11, 10))
        self.assertIsNone(rr.parse_date("not a date"))

    def test_unsupported_file_type(self):
        with self.assertRaises(ValueError):
            rr.load_reviews("/tmp/whatever.pdf")


class TestTriage(unittest.TestCase):
    def test_sample_batch_matches_fixtures(self):
        items = triage(rr.load_reviews(SAMPLES))
        by_id = {i["id"]: i for i in items}
        for exp in FIXTURES["expected"]:
            got = by_id[exp["id"]]
            self.assertEqual(got["category"], exp["category"], exp)
            self.assertEqual(got["draftable"], exp["draftable"], exp)
            self.assertEqual(got["overdue"], exp["overdue"], exp)
            if "flag_contains" in exp:
                self.assertTrue(any(exp["flag_contains"] in f for f in got["flags"]), got)
            if "fake_contains" in exp:
                self.assertIn(exp["fake_contains"], got["fake_signals"], got)

    def test_queue_order_is_angry_first_oldest_first(self):
        items = triage(rr.load_reviews(SAMPLES))
        self.assertEqual([i["category"] for i in items],
                         FIXTURES["expected_queue_categories"])
        self.assertEqual(items[0]["reviewer"], "Sarah Mitchell")
        self.assertEqual(items[-1]["category"], "SPAM")

    def test_five_star_with_complaint_is_mixed_not_praise(self):
        item = triage([mk("Great dentist, but the waiting room was dirty.", 5)])[0]
        self.assertEqual(item["category"], "MIXED")

    def test_one_star_with_praise_text_is_mixed_with_fake_signal(self):
        item = triage([mk("Amazing, best place ever, wonderful staff.", 1)])[0]
        self.assertEqual(item["category"], "MIXED")
        self.assertIn("praise-text-on-1-star", item["fake_signals"])

    def test_question_detection(self):
        item = triage([mk("Do you offer evening appointments? I work late.", 3)])[0]
        self.assertEqual(item["category"], "QUESTION")

    def test_spam_detection(self):
        item = triage([mk("Great! Visit www.fastmoney.example for crypto tips.", 5)])[0]
        self.assertEqual(item["category"], "SPAM")
        self.assertFalse(item["draftable"])

    def test_duplicate_text_is_a_fake_signal(self):
        dup = "Terrible service, go to SmileWorks instead."
        items = triage([mk(dup, 1, "A"), mk(dup, 1, "B")])
        self.assertIn("duplicate-text-in-batch", items[0]["fake_signals"])

    def test_legal_threat_gets_no_draft(self):
        item = triage([mk("My lawyer will be in touch about this.", 1)])[0]
        self.assertFalse(item["draftable"])
        self.assertTrue(any(f.startswith("LEGAL") for f in item["flags"]))

    def test_safety_claim_gets_no_draft(self):
        item = triage([mk("The floor was unsafe and I was injured.", 1)])[0]
        self.assertFalse(item["draftable"])
        self.assertTrue(any(f.startswith("SAFETY") for f in item["flags"]))

    def test_overdue_is_angry_and_24h_plus(self):
        old = triage([mk("Rude staff, never again.", 1, when="2026-11-10")])[0]
        self.assertTrue(old["overdue"])
        fresh = triage([mk("Rude staff, never again.", 1, when="2026-11-12")])[0]
        self.assertFalse(fresh["overdue"])
        old_praise = triage([mk("Lovely visit, thank you.", 5, when="2026-11-01")])[0]
        self.assertFalse(old_praise["overdue"])


class TestDrafts(unittest.TestCase):
    def test_all_sample_drafts_pass_the_checker(self):
        items = triage(rr.load_reviews(SAMPLES))
        drafts = rr.draft_reviews(items, "Riverside Dental Studio")
        for d in drafts:
            self.assertEqual(d["check"], "PASS", d)

    def test_draft_quotes_something_specific(self):
        item = triage([mk("Waited 45 minutes and nobody explained the delay.", 1)])[0]
        draft = rr.build_draft(item, "Studio")
        self.assertIn("45 minutes", draft)

    def test_draft_never_quotes_a_competitor(self):
        item = triage([mk("Terrible service, go to SmileWorks instead.", 1)])[0]
        draft = rr.build_draft(item, "Studio")
        self.assertNotIn("SmileWorks", draft)

    def test_length_bands_follow_ueni(self):
        items = triage(rr.load_reviews(SAMPLES))
        drafts = {d["category"]: d for d in rr.draft_reviews(items, "Studio")}
        self.assertTrue(300 <= drafts["ANGRY"]["draft_length"] <= 800)
        self.assertTrue(60 <= drafts["PRAISE"]["draft_length"] <= 300)

    def test_refund_demand_gets_owner_placeholder_not_a_promise(self):
        item = triage([mk("Charged twice. I want a refund.", 2)])[0]
        draft = rr.build_draft(item, "Studio")
        self.assertIn("[OWNER:", draft)
        self.assertNotIn("refund you", draft.lower())


class TestChecker(unittest.TestCase):
    def test_generic_draft_is_rejected(self):
        item = triage([mk("Waited 45 minutes and nobody explained the delay.", 1)])[0]
        failures = rr.check_draft(item, "Thank you for your feedback. We appreciate it.")
        self.assertIn("no-specific-detail-from-review", failures)

    def test_inventing_draft_is_rejected(self):
        item = triage([mk("The tap leaked all night and ruined the floor.", 1)])[0]
        failures = rr.check_draft(item, "Sorry about the leak. We fixed it yesterday and it will not happen again, we promise.")
        self.assertTrue(any(f.startswith("invents-fix") for f in failures), failures)

    def test_liability_phrase_is_rejected(self):
        item = triage([mk("Waited 45 minutes and nobody explained the delay.", 1)])[0]
        failures = rr.check_draft(item, "We are sorry. It was our fault and we are liable for the delay you faced at our clinic.")
        self.assertTrue(any(f.startswith("admits-liability") for f in failures), failures)

    def test_invented_price_or_time_is_rejected(self):
        item = triage([mk("Do you offer evening appointments?", 3)])[0]
        failures = rr.check_draft(item, "Yes, we are open until 9:00pm and evening visits cost $40. Please book anytime you like today.")
        self.assertIn("invented-specific-price-time-or-number", failures)

    def test_short_draft_is_rejected_for_angry(self):
        item = triage([mk("Rude staff, never again.", 1)])[0]
        failures = rr.check_draft(item, "Sorry about the rude staff.")
        self.assertTrue(any(f.startswith("length-") for f in failures), failures)

    def test_flagged_review_with_a_draft_is_rejected(self):
        item = triage([mk("My lawyer will be in touch.", 1)])[0]
        failures = rr.check_draft(item, "Sorry to hear that, let us talk.")
        self.assertIn("draft-present-for-flagged-review", failures)

    def test_owner_confirmed_fix_is_allowed(self):
        item = triage([mk("The tap leaked all night.", 1)])[0]
        ok = ("Sorry about the tap that leaked all night. [OWNER-CONFIRMED] "
              "We fixed the tap yesterday, came back the same afternoon to "
              "test every tap in the bathroom with you, and checked the "
              "floor together before we left. Please message us directly "
              "if anything is still wrong and we will come back again. "
              "Thank you for your patience.")
        self.assertEqual(rr.check_draft(item, ok), [])


class TestReportAndCli(unittest.TestCase):
    def test_report_matches_fixtures(self):
        items = triage(rr.load_reviews(SAMPLES))
        rep = rr.build_report(items)
        self.assertEqual(rep["total"], FIXTURES["expected_report"]["total"])
        self.assertEqual(rep["overdue_24h"], FIXTURES["expected_report"]["overdue_24h"])
        self.assertEqual(rep["by_category"]["ANGRY"], 5)
        self.assertEqual(rep["by_category"]["SPAM"], 1)

    def test_json_output_shape(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = rr.cmd_triage(type("A", (), {
                "file": SAMPLES, "as_of": AS_OF, "json": True})())
        payload = json.loads(buf.getvalue())
        self.assertEqual(len(payload["queue"]), 10)
        self.assertEqual(code, 1)  # flags + overdue present

    def test_exit_codes(self):
        good = [mk("Lovely visit, thank you.", 5, when="2026-11-12")]
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            fh.write("---\nreviewer: A\nstars: 5\ndate: 2026-11-12\ntext: Lovely visit, thank you.\n")
            path = fh.name
        try:
            code = rr.main(["triage", path, "--as-of", "2026-11-12"])
            self.assertEqual(code, 0)
            code = rr.main(["triage", "/tmp/does-not-exist.md"])
            self.assertEqual(code, 2)
        finally:
            os.unlink(path)

    def test_input_file_is_never_modified(self):
        before = open(SAMPLES, "rb").read()
        rr.main(["draft", SAMPLES, "--as-of", "2026-11-12"])
        self.assertEqual(open(SAMPLES, "rb").read(), before)

    def test_check_command_on_written_drafts(self):
        items = triage(rr.load_reviews(SAMPLES))
        drafts = rr.draft_reviews(items, "Riverside Dental Studio")
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump({"drafts": drafts}, fh)
            path = fh.name
        try:
            code = rr.main(["check", SAMPLES, "--drafts", path])
            self.assertEqual(code, 0)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
