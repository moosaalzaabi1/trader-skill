import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout

from _load import FIX, load

dv = load("trader-dividend", "dividend")
DIR = os.path.join(FIX, "trader-dividend")
PORT = os.path.join(DIR, "portfolio.json")
SCHED = os.path.join(DIR, "dividends.json")
ORDERS = os.path.join(DIR, "orders.json")


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = dv.main(args)
    return code, out.getvalue(), err.getvalue()


class Window(unittest.TestCase):
    def test_two_rows_and_total(self):
        code, text, err = run(["--portfolio", PORT, "--schedule", SCHED,
                               "--as-of", "2026-12-01", "--days", "45"])
        self.assertEqual(code, 0, err)
        self.assertIn("| KO | 60 | 2026-12-15 | 2026-12-30 | $0.51 | $30.60 |", text)
        self.assertIn("| AAPL | 40 | 2027-01-08 | 2027-02-12 | $0.26 | $10.40 |", text)
        self.assertIn("Estimated income this window: $41.00", text)
        self.assertIn("Not financial advice", text)
        self.assertNotIn(chr(0x2014), text)

    def test_past_ex_date_excluded(self):
        code, text, _ = run(["--portfolio", PORT, "--schedule", SCHED,
                             "--as-of", "2026-12-01", "--days", "45"])
        self.assertEqual(code, 0)
        self.assertNotIn("TSLA", text)

    def test_window_too_short_exit_1(self):
        code, text, _ = run(["--portfolio", PORT, "--schedule", SCHED,
                             "--as-of", "2026-12-01", "--days", "10"])
        self.assertEqual(code, 1)
        self.assertIn("No dividends scheduled in the next 10 days", text)


class Sells(unittest.TestCase):
    def test_sell_near_ex_date_warns(self):
        code, text, _ = run(["--portfolio", PORT, "--schedule", SCHED,
                             "--orders", ORDERS, "--as-of", "2026-12-01",
                             "--days", "45", "--warn-days", "20"])
        self.assertEqual(code, 0)
        self.assertIn("a proposed sell of KO has its ex-date on 2026-12-15", text)
        self.assertIn("only 14 days away", text)

    def test_far_sell_does_not_warn(self):
        code, text, _ = run(["--portfolio", PORT, "--schedule", SCHED,
                             "--orders", ORDERS, "--as-of", "2026-12-01",
                             "--days", "45", "--warn-days", "5"])
        self.assertEqual(code, 0)
        self.assertNotIn("sell of KO", text)


class Cli(unittest.TestCase):
    def test_json_mode(self):
        code, text, _ = run(["--portfolio", PORT, "--schedule", SCHED,
                             "--as-of", "2026-12-01", "--days", "45", "--json"])
        self.assertEqual(code, 0)
        doc = json.loads(text)
        self.assertEqual(doc["estimated_total"], 41.0)
        self.assertEqual([r["symbol"] for r in doc["rows"]], ["KO", "AAPL"])

    def test_missing_schedule_exit_2(self):
        code, _, err = run(["--portfolio", PORT, "--schedule",
                            os.path.join(DIR, "no-such-schedule.json")])
        self.assertEqual(code, 2)
        self.assertIn("missing", err)
        self.assertIn("dividends.example.json", err)

    def test_bad_as_of_exit_2(self):
        code, _, err = run(["--portfolio", PORT, "--schedule", SCHED,
                            "--as-of", "not-a-date"])
        self.assertEqual(code, 2)
        self.assertIn("ISO", err)


if __name__ == "__main__":
    unittest.main()
