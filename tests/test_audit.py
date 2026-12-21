"""Unit and CLI integration tests for form5500-audit."""
from __future__ import annotations

import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from form5500_audit.across_years import audit_across_years
from form5500_audit.identities import (
    BOTH_FILLED,
    FORMS,
    PARTS_BLANK,
    TOTAL_BLANK,
    audit_identities,
    check_identity_row,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SYNTH_2024 = REPO_ROOT / "examples" / "synthetic_2024"
SYNTH_2023 = REPO_ROOT / "examples" / "synthetic_2023"


class TestIdentityRules(unittest.TestCase):
    def test_defines_exactly_29_identities_across_three_forms(self) -> None:
        counts = {form["label"]: len(form["identities"]) for form in FORMS}
        self.assertEqual(counts, {"Schedule H": 17, "Schedule I": 6, "Form 5500-SF": 6})
        self.assertEqual(sum(counts.values()), 29)

    def test_check_identity_row_handles_blank_tolerance_and_failure_kinds(self) -> None:
        rule = {"name": "net = a - b", "total": "NET", "plus": ["A"], "minus": ["B"]}

        # All blank -> not checked
        self.assertEqual(check_identity_row({"NET": "", "A": "", "B": ""}, rule), (None, False))

        # Exact match and $1 tolerance pass
        self.assertEqual(check_identity_row({"NET": "90", "A": "100", "B": "10"}, rule), (None, True))
        self.assertEqual(check_identity_row({"NET": "91", "A": "100", "B": "10"}, rule, tolerance_dollars=1), (None, True))

        # Exceeds tolerance: both filled
        res, checked = check_identity_row({"NET": "95", "A": "100", "B": "10"}, rule, tolerance_dollars=1)
        self.assertTrue(checked)
        self.assertEqual(res, (95, 90, 5, BOTH_FILLED))

        # Total blank, parts filled
        res, checked = check_identity_row({"NET": "", "A": "100", "B": "10"}, rule)
        self.assertTrue(checked)
        self.assertEqual(res, (0, 90, -90, TOTAL_BLANK))

        # Total filled, parts blank
        res, checked = check_identity_row({"NET": "500", "A": "", "B": ""}, rule)
        self.assertTrue(checked)
        self.assertEqual(res, (500, 0, 500, PARTS_BLANK))


class TestSyntheticDatasetsAndCLI(unittest.TestCase):
    def test_identities_audit_on_synthetic_2024_dataset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            res = audit_identities(SYNTH_2024, out)
            self.assertEqual(res["form_year"], "2024")
            self.assertEqual(res["grand"]["rows"], 6)
            self.assertEqual(res["grand"]["any"], 3)
            self.assertEqual(res["grand"]["any_big"], 2)
            self.assertEqual(res["grand"]["plan year begins before 2024, fails"], 1)
            self.assertEqual(res["grand"]["plan year begins in 2024 or later, fails"], 2)
            self.assertEqual(res["by_status"]["FILING_RECEIVED"]["rows"], 5)
            self.assertEqual(res["by_status"]["FILING_ERROR"]["fails"], 1)

            with open(out / "identity-fails.csv", newline="", encoding="utf-8") as fh:
                fail_rows = list(csv.DictReader(fh))
            self.assertGreaterEqual(len(fail_rows), 3)
            self.assertTrue((out / "identity-counts.txt").is_file())
            self.assertTrue((out / "identity-examples.csv").is_file())

    def test_across_years_audit_handles_pairings_form_switches_and_mismatches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            res = audit_across_years(SYNTH_2024, SYNTH_2023, out)
            grand = res["grand"]
            self.assertEqual(grand["rows"], 6)
            self.assertEqual(grand["paired"], 4)
            self.assertEqual(grand["paired, other form last year"], 1)
            self.assertEqual(grand["no filing last year"], 1)
            self.assertEqual(grand["unreadable begin date"] if "unreadable begin date" in grand else grand["no begin date"], 1)
            self.assertEqual(grand["any"], 2)
            self.assertEqual(grand["any_big"], 1)

            with open(out / "across-years-fails.csv", newline="", encoding="utf-8") as fh:
                fail_rows = list(csv.DictReader(fh))
            self.assertGreaterEqual(len(fail_rows), 2)
            self.assertTrue((out / "across-years-counts.txt").is_file())

    def test_cli_module_runs_cleanly_and_errors_on_missing_files(self) -> None:
        env = dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            ok = subprocess.run(
                [sys.executable, "-m", "form5500_audit", "identities", str(SYNTH_2024), str(out), "--quiet"],
                env=env, capture_output=True, text=True, check=False,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertTrue((out / "identity-counts.txt").is_file())

            empty_dir = Path(tmp) / "empty"
            empty_dir.mkdir()
            bad = subprocess.run(
                [sys.executable, "-m", "form5500_audit", "identities", str(empty_dir), str(out)],
                env=env, capture_output=True, text=True, check=False,
            )
            self.assertEqual(bad.returncode, 2)
            self.assertIn("error:", bad.stderr)


if __name__ == "__main__":
    unittest.main()
