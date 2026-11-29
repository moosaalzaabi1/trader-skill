import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from _load import FIX, load

jr = load("trader-journal", "journal")
FIXDIR = os.path.join(FIX, "trader-journal")


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = jr.main(args)
    return code, out.getvalue(), err.getvalue()


def stage(tmp):
    tdir = os.path.join(tmp, "trader")
    shutil.copytree(FIXDIR, tdir)
    return tdir


class Entry(unittest.TestCase):
    def test_entry_counts_and_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = stage(tmp)
            code, text, err = run(["--trader-dir", tdir, "--date", "2026-11-29"])
            self.assertEqual(code, 0, err)
            with open(os.path.join(tdir, "journal.md"), encoding="utf-8") as fh:
                body = fh.read()
        self.assertIn("## 2026-11-29", body)
        self.assertIn("Proposed 3 orders: 2 passed risk, 1 blocked, 0 without a verdict.", body)
        self.assertIn("Placed with a typed yes: 2.", body)
        self.assertIn("| buy AAPL $1,250.00 | PASS | yes 10:02 |", body)
        self.assertIn("| buy KO $708.00 | PASS | yes 10:07 |", body)
        self.assertIn("| buy TSLA $600.00 | BLOCK | - |", body)
        self.assertIn("A journal records what happened.", body)

    def test_appends_second_day(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = stage(tmp)
            run(["--trader-dir", tdir, "--date", "2026-11-29"])
            code, text, err = run(["--trader-dir", tdir, "--date", "2026-11-30"])
            self.assertEqual(code, 0, err)
            with open(os.path.join(tdir, "journal.md"), encoding="utf-8") as fh:
                body = fh.read()
        self.assertTrue(body.startswith("# Trade journal"))
        self.assertLess(body.index("## 2026-11-29"), body.index("## 2026-11-30"))

    def test_json_mode_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = stage(tmp)
            code, text, _ = run(["--trader-dir", tdir, "--date", "2026-11-29", "--json"])
            self.assertEqual(code, 0)
            self.assertFalse(os.path.exists(os.path.join(tdir, "journal.md")))
        doc = json.loads(text)
        self.assertEqual(doc["date"], "2026-11-29")
        self.assertEqual([r["risk"] for r in doc["orders"]], ["PASS", "PASS", "BLOCK"])
        self.assertEqual([r["placed"] for r in doc["orders"]], [True, True, False])


class Errors(unittest.TestCase):
    def test_empty_orders_exit_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = stage(tmp)
            with open(os.path.join(tdir, "orders.json"), "w") as fh:
                json.dump([], fh)
            code, text, err = run(["--trader-dir", tdir])
        self.assertEqual(code, 1, err)
        self.assertIn("nothing to journal", text)

    def test_missing_trader_dir_exit_2(self):
        code, _, err = run(["--trader-dir", "/nonexistent-journal-dir"])
        self.assertEqual(code, 2)
        self.assertIn("missing", err)


if __name__ == "__main__":
    unittest.main()
