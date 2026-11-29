import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from _load import FIX, load

bt = load("trader-backtest", "backtest")
DIR = os.path.join(FIX, "trader-backtest")
HISTORY = os.path.join(DIR, "prices.json")
CSVH = os.path.join(DIR, "prices.csv")


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = bt.main(args)
    return code, out.getvalue(), err.getvalue()


def write_strategy(tmp, **spec):
    doc = {"name": "test crossover", "type": "sma_cross", "fast": 2, "slow": 3, "initial": 10000}
    doc.update(spec)
    path = os.path.join(tmp, "strategy.json")
    with open(path, "w") as fh:
        json.dump(doc, fh)
    return path


class History(unittest.TestCase):
    def test_fixture_loads_sorted(self):
        ticker, rows = bt.read_history(HISTORY)
        self.assertEqual(ticker, "TEST")
        self.assertEqual(len(rows), 13)
        self.assertEqual(rows[0][0].isoformat(), "2024-01-01")
        self.assertEqual(rows[0][1], 10.0)

    def test_csv_history_matches_json(self):
        ticker, rows = bt.read_history(CSVH)
        self.assertEqual(ticker, "TEST")
        self.assertEqual([c for _, c in rows],
                         [c for _, c in bt.read_history(HISTORY)[1]])


class Simulate(unittest.TestCase):
    def setUp(self):
        _, self.rows = bt.read_history(HISTORY)
        self.closes = [c for _, c in self.rows]
        self.dates = [d for d, _ in self.rows]
        self.spec = bt.check_strategy({"type": "sma_cross", "fast": 2, "slow": 3,
                                       "initial": 10000})

    def test_two_round_trips(self):
        trades, _, _ = bt.simulate(self.closes, self.spec)
        self.assertEqual(len(trades), 2)
        self.assertEqual(trades[0]["return_pct"], -16.67)
        self.assertEqual(trades[1]["return_pct"], 38.46)
        self.assertTrue(trades[1]["open"])

    def test_metrics_both_columns(self):
        trades, equity, in_market = bt.simulate(self.closes, self.spec)
        m = bt.metrics(equity, self.dates, in_market, trades, self.spec["initial"])
        self.assertEqual(m["final"], 11538.46)
        self.assertEqual(m["total_return_pct"], 15.38)
        self.assertAlmostEqual(m["cagr_pct"], 15.4, delta=0.01)
        self.assertEqual(m["max_drawdown_pct"], 16.67)
        self.assertEqual(m["win_rate_pct"], 50.0)
        self.assertEqual(m["round_trips"], 2)
        self.assertEqual(m["exposure_pct"], 61.54)

    def test_buy_and_hold_baseline(self):
        hold = bt.buy_hold(self.closes, self.dates, 10000)
        self.assertEqual(hold["final"], 18000.0)
        self.assertEqual(hold["total_return_pct"], 80.0)
        self.assertAlmostEqual(hold["cagr_pct"], 80.07, delta=0.01)
        self.assertEqual(hold["max_drawdown_pct"], 25.0)

    def test_hold_strategy_is_the_baseline(self):
        spec = bt.check_strategy({"type": "hold", "initial": 10000})
        trades, equity, in_market = bt.simulate(self.closes, spec)
        m = bt.metrics(equity, self.dates, in_market, trades, spec["initial"])
        self.assertEqual(m["total_return_pct"], 80.0)
        self.assertEqual(m["exposure_pct"], 100.0)


class Cli(unittest.TestCase):
    def test_text_report_and_json_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            sp = write_strategy(tmp)
            out = os.path.join(tmp, "trader", "backtest.json")
            code, text, err = run([HISTORY, "--strategy", sp, "--out", out])
            self.assertEqual(code, 0, err)
            with open(out) as fh:
                doc = json.load(fh)
        self.assertIn("return 15.38%", text)
        self.assertIn("return 80.00%", text)
        self.assertIn("max drawdown: strategy 16.67%, buy and hold 25.00%", text)
        self.assertIn("win rate 50.0%, in the market 61.54% of the time", text)
        self.assertIn("lost to simply buying and holding", text)
        self.assertIn("Not financial advice", text)
        self.assertIn("Past performance does not", text)
        self.assertNotIn(chr(0x2014), text)
        self.assertEqual(doc["ticker"], "TEST")
        self.assertEqual(doc["result"]["total_return_pct"], 15.38)
        self.assertEqual(doc["buy_and_hold"]["total_return_pct"], 80.0)
        self.assertEqual(len(doc["trades"]), 2)

    def test_csv_input_and_json_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            sp = write_strategy(tmp)
            code, text, err = run([CSVH, "--strategy", sp, "--json"])
        self.assertEqual(code, 0, err)
        doc = json.loads(text)
        self.assertEqual(doc["result"]["total_return_pct"], 15.38)

    def test_default_strategy_needs_long_history(self):
        code, text, _ = run([HISTORY])
        self.assertEqual(code, 1)
        self.assertIn("not enough history", text)
        self.assertIn("return 80.00%", text)

    def test_bad_inputs_exit_2(self):
        self.assertEqual(run(["/nonexistent.json"])[0], 2)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(
                run([HISTORY, "--strategy", write_strategy(tmp, fast=10, slow=5)])[0], 2)
            self.assertEqual(
                run([HISTORY, "--strategy", write_strategy(tmp, type="moon")])[0], 2)


if __name__ == "__main__":
    unittest.main()
