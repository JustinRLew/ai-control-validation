"""Offline contract tests. These use no model or network."""
import json
from pathlib import Path
import unittest
from unittest.mock import Mock

from draft import draft


class TestDraft(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(Path(__file__).with_name("demo.json").read_bytes())
        self.case["note_sources"] = ["ticket.pdf p.1", "move.txt", "owner.txt"]
        self.answer = dict(id="0", quote=self.case["notes"][0],
                           question="Who approved the delay for A102?")

    def test_citation_stays_with_the_correct_account(self):
        fake = Mock(return_value=self.answer)
        rows = draft(self.case, "stub", fake)
        self.assertEqual(rows[0]["source"], "ticket.pdf p.1")
        self.assertEqual(rows[0]["status"], "Unverified draft")
        self.assertEqual(rows[1]["status"], "Abstained")
        self.assertNotIn("A104", str(fake.call_args_list[0]))

    def test_rejects_spurious_claim_of_provenance(self):
        self.answer["quote"] = "A102 was approved by the CIO"
        rows = draft(self.case, "stub", Mock(return_value=self.answer))
        self.assertTrue(all("question" not in r for r in rows))

    def test_offline(self):
        rows = draft(self.case, "stub", Mock(side_effect=OSError()))
        self.assertEqual(rows[0]["status"], "Local service unavailable")

    def test_empty_retrieval_never_calls_model(self):
        self.case.update(notes=["A1020 should be ignored"], note_sources=["other.txt"])
        fake = Mock()
        draft(self.case, "stub", fake)
        fake.assert_not_called()
