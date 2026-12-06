# Copyright (c) 2026 Reishin. All rights reserved.

from contextlib import redirect_stderr, redirect_stdout
from importlib.util import find_spec
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from edgelab.capstone import main, run_demo


class CapstoneDemoTests(unittest.TestCase):
    def setUp(self):
        self.journal = Path(self.enterContext(TemporaryDirectory())) / "runtime" / "demo.sqlite"
        self.enterContext(patch("edgelab.capstone.DEMO_JOURNAL_PATH", self.journal))

    def test_rejects_unbundled_case_before_opening_a_journal(self):
        error_output = StringIO()
        with (patch.object(sys, "argv", ["capstone", "demo", "--case", "market-pair"]),
              redirect_stderr(error_output), self.assertRaises(SystemExit) as error):
            main()
        self.assertEqual(error.exception.code, 2)
        self.assertIn("invalid choice", error_output.getvalue())
        with self.assertRaisesRegex(ValueError, "only bundled synthetic cases"):
            run_demo(self.journal, "market-pair")
        self.assertFalse(self.journal.parent.exists())

    def test_rejects_history_manifest_before_opening_a_journal(self):
        with (patch.object(sys, "argv", ["capstone", "demo", "--history-manifest", "history.json"]),
              redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error):
            main()
        self.assertEqual(error.exception.code, 2)
        self.assertFalse(self.journal.parent.exists())

    def test_rejects_paths_with_existing_sqlite_sidecars(self):
        self.journal.parent.mkdir()
        for suffix in ("-journal", "-wal", "-shm"):
            with self.subTest(suffix=suffix):
                sidecar = self.journal.with_name(self.journal.name + suffix)
                sidecar.write_bytes(b"existing sidecar")
                with self.assertRaisesRegex(ValueError, "requires a fresh journal"):
                    run_demo(self.journal, "shared-trend")
                self.assertFalse(self.journal.exists())
                self.assertEqual(sidecar.read_bytes(), b"existing sidecar")
                sidecar.unlink()

    @unittest.skipUnless(all(find_spec(name) for name in ("langgraph", "langchain_core", "langsmith", "statsmodels")),
                         "optional research dependencies absent")
    def test_shared_trend_demo_reports_exact_approval_and_preserves_existing_journal(self):
        summary = StringIO()
        with (patch.object(sys, "argv", ["capstone", "demo", "--no-model"]),
              patch("edgelab.capstone.read_env") as read_settings, redirect_stdout(summary)):
            main()
        read_settings.assert_not_called()
        self.assertTrue(self.journal.is_file())
        report_line = summary.getvalue().splitlines()[-1]
        self.assertTrue(report_line.startswith("JSON: "))
        report_path = Path(report_line.removeprefix("JSON: "))
        result = json.loads(report_path.read_text(encoding="utf-8"))
        report = result["report"]
        events = {event["key"]: event["value"] for event in result["bundle"]["events"]}
        plan = events["plan"]
        approval = events["approval"]
        self.assertEqual(plan["input"]["case"], "shared-trend")
        self.assertNotIn("history", approval["protocol"])
        self.assertEqual(approval["digest"], plan["candidates"][0]["digest"])
        self.assertEqual(report["status"], "finished")
        self.assertEqual(report["verdict"], "continue")
        self.assertEqual(report["evidence_refs"], ["result:diagnostics", "result:engle_granger", "result:stability"])
        self.assertIn(f"Run ID: {result['run_id']}", summary.getvalue())
        self.assertIn(f"Reason: {report['reason']}", summary.getvalue())
        self.assertIn("Evidence refs: " + ", ".join(report["evidence_refs"]), summary.getvalue())

        journal_bytes = self.journal.read_bytes()
        with self.assertRaisesRegex(ValueError, "requires a fresh journal"):
            run_demo(self.journal, "shared-trend")
        self.assertEqual(self.journal.read_bytes(), journal_bytes)
