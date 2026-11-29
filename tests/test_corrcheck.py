import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout

from _load import FIX, load

cc = load("trader-corrcheck", "corrcheck")
DIR = os.path.join(FIX, "trader-corrcheck")
ORDERS = os.path.join(DIR, "orders.json")


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cc.main(args)
    return code, out.getvalue(), err.getvalue()


def base(extra):
    return (["--portfolio", os.path.join(DIR, "portfolio.json"),
             "--prices", os.path.join(DIR, "prices.json"),
             "--sectors", os.path.join(DIR, "sectors.json")] + extra)


class Weights(unittest.TestCase):
    def test_sector_over_cap_flagged(self):
        code, text, err = run(base(["--orders", ORDERS]))
        self.assertEqual(code, 1, err)
        self.assertIn("| Technology | $5,000.00 | 100.0% |", text)
        self.assertIn("Over the 40.0% sector cap: Technology at 100.0%.", text)
        self.assertIn("Top holding after the trades: MSFT at 40.0%.", text)
        self.assertIn("Cash after the trades: $500.00.", text)
        self.assertIn("Not financial advice", text)
        self.assertNotIn(chr(0x2014), text)

    def test_higher_cap_passes(self):
        code, text, _ = run(base(["--orders", ORDERS, "--max-sector-pct", "100"]))
        self.assertEqual(code, 0)
        self.assertNotIn("Over the", text)

    def test_portfolio_only_still_reports(self):
        code, text, _ = run(base([]))
        self.assertEqual(code, 1)
        self.assertIn("| Technology | $3,500.00 | 100.0% |", text)
        self.assertIn("Cash after the trades: $2,000.00.", text)


class Cli(unittest.TestCase):
    def test_json_mode(self):
        code, text, _ = run(base(["--orders", ORDERS, "--json"]))
        self.assertEqual(code, 1)
        doc = json.loads(text)
        self.assertEqual(doc["sectors"], {"Technology": 100.0})
        self.assertEqual(doc["flagged"], ["Technology"])
        self.assertEqual(doc["top_holding"]["symbol"], "MSFT")


class Errors(unittest.TestCase):
    def test_missing_prices_exit_2(self):
        code, _, err = run(["--portfolio", os.path.join(DIR, "portfolio.json"),
                            "--prices", os.path.join(DIR, "nope.json"),
                            "--sectors", os.path.join(DIR, "sectors.json")])
        self.assertEqual(code, 2)
        self.assertIn("missing", err)

    def test_missing_orders_path_exit_2(self):
        code, _, err = run(base(["--orders", os.path.join(DIR, "nope.json")]))
        self.assertEqual(code, 2)
        self.assertIn("missing", err)


if __name__ == "__main__":
    unittest.main()
