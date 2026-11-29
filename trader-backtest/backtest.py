#!/usr/bin/env python3
"""Backtest a strategy on a price history, offline.

Reads a history of closes (JSON or CSV), replays a moving-average
crossover strategy on it (or plain buy-and-hold), and reports what it
would have returned: total return, CAGR, max drawdown, win rate and
exposure, always next to the same numbers for simply buying and
holding. Writes the full run to JSON with --out.

Not financial advice. Backtests are hindsight. Past performance does
not guarantee future results.
"""

import argparse
import csv
import json
import os
import sys
from datetime import date


class BacktestError(Exception):
    """Bad input: an unreadable file, malformed data, or a bad strategy."""


def parse_date(text):
    try:
        parts = [int(p) for p in str(text).strip().split("-")]
        return date(*parts)
    except (TypeError, ValueError):
        raise BacktestError("bad date: %r" % (text,))


def read_history(path):
    """Return (ticker, [(date, close), ...]) sorted by date."""
    if not os.path.isfile(path):
        raise BacktestError("no such file: %s" % path)
    raw = []
    ticker = None
    if path.lower().endswith(".csv"):
        with open(path, newline="", encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                low = {(k or "").lower(): v for k, v in row.items() if k}
                raw.append((low.get("date"), low.get("close")))
                ticker = low.get("ticker") or ticker
    else:
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        if isinstance(doc, list):
            prices = doc
        else:
            ticker = doc.get("ticker")
            prices = doc.get("prices")
        if not isinstance(prices, list):
            raise BacktestError("the JSON needs a prices list")
        for item in prices:
            raw.append((item.get("date"), item.get("close")))
    rows = []
    for when, close in raw:
        if when is None or close is None:
            raise BacktestError("every price needs a date and a close")
        try:
            value = float(str(close).replace("$", "").replace(",", ""))
        except ValueError:
            raise BacktestError("bad close: %r" % (close,))
        if value <= 0:
            raise BacktestError("closes must be positive: %s %s" % (when, close))
        rows.append((parse_date(when), value))
    if not rows:
        raise BacktestError("no prices in %s" % path)
    rows.sort(key=lambda row: row[0])
    return ticker or os.path.basename(path), rows


def check_strategy(doc):
    """Validate a strategy dict and return the normalized spec."""
    if not isinstance(doc, dict):
        raise BacktestError("a strategy must be a JSON object")
    kind = doc.get("type", "sma_cross")
    if kind not in ("sma_cross", "hold"):
        raise BacktestError("unknown type %r; use sma_cross or hold" % (kind,))
    spec = {"name": str(doc.get("name", kind)), "type": kind}
    initial = doc.get("initial", 10000)
    if isinstance(initial, bool) or not isinstance(initial, (int, float)) or initial <= 0:
        raise BacktestError("initial must be a positive number")
    spec["initial"] = float(initial)
    if kind == "sma_cross":
        for label, default in (("fast", 50), ("slow", 200)):
            n = doc.get(label, default)
            if isinstance(n, bool) or not isinstance(n, int) or n < 1:
                raise BacktestError("%s must be a whole number, 1 or more" % label)
            spec[label] = n
        if spec["fast"] >= spec["slow"]:
            raise BacktestError("fast (%d) must be shorter than slow (%d)"
                                % (spec["fast"], spec["slow"]))
    return spec


def read_strategy(path):
    if not os.path.isfile(path):
        raise BacktestError("no such file: %s" % path)
    with open(path, encoding="utf-8") as fh:
        try:
            doc = json.load(fh)
        except ValueError:
            raise BacktestError("%s is not valid JSON" % path)
    return check_strategy(doc)


def sma(closes, n, i):
    """Mean of the n closes ending at index i."""
    return sum(closes[i - n + 1:i + 1]) / float(n)


def simulate(closes, spec):
    """Replay the strategy. Returns (trades, equity, in_market)."""
    cash, shares, entry = spec["initial"], 0.0, None
    trades, equity, in_market = [], [], []
    for i, close in enumerate(closes):
        act = None
        if spec["type"] == "hold":
            if shares == 0.0:
                act = "buy"
        elif i + 1 >= spec["slow"]:
            fast, slow = sma(closes, spec["fast"], i), sma(closes, spec["slow"], i)
            if fast > slow and shares == 0.0:
                act = "buy"
            elif fast < slow and shares > 0.0:
                act = "sell"
        if act == "buy":
            shares, cash, entry = cash / close, 0.0, close
        elif act == "sell":
            cash, shares = shares * close, 0.0
            trades.append({"entry": entry, "exit": close,
                           "return_pct": round((close / entry - 1) * 100, 2)})
            entry = None
        equity.append(cash + shares * close)
        in_market.append(shares > 0.0)
    if entry is not None:
        trades.append({"entry": entry, "exit": closes[-1],
                       "return_pct": round((closes[-1] / entry - 1) * 100, 2),
                       "open": True})
    return trades, equity, in_market


def metrics(equity, dates, in_market, trades, initial):
    """The numbers a backtest owes its reader."""
    total = (equity[-1] / initial - 1) * 100
    days = (dates[-1] - dates[0]).days
    years = days / 365.25
    cagr = ((equity[-1] / initial) ** (1.0 / years) - 1) * 100 if years > 0 else total
    peak, worst = equity[0], 0.0
    for value in equity:
        peak = max(peak, value)
        worst = max(worst, (peak - value) / peak * 100)
    wins = sum(1 for t in trades if t["return_pct"] > 0)
    return {
        "final": round(equity[-1], 2),
        "total_return_pct": round(total, 2),
        "cagr_pct": round(cagr, 2),
        "max_drawdown_pct": round(worst, 2),
        "win_rate_pct": round(100.0 * wins / len(trades), 2) if trades else None,
        "round_trips": len(trades),
        "exposure_pct": round(100.0 * sum(in_market) / len(in_market), 2),
    }


def buy_hold(closes, dates, initial):
    """The baseline every strategy has to beat: buy the first close, wait."""
    shares = initial / closes[0]
    equity = [shares * c for c in closes]
    trade = {"entry": closes[0], "exit": closes[-1],
             "return_pct": round((closes[-1] / closes[0] - 1) * 100, 2), "open": True}
    return metrics(equity, dates, [True] * len(closes), [trade], initial)


def money(value):
    return "${:,.2f}".format(value)


def report(ticker, rows, spec, m, hold, trades, note=None):
    dates = [d for d, _ in rows]
    lines = ["%s on %s" % (spec["name"], ticker),
             "  %d closes, %s to %s, starting cash %s"
             % (len(rows), dates[0], dates[-1], money(spec["initial"])),
             "",
             "  strategy:     %s    return %.2f%%    CAGR %.2f%%"
             % (money(m["final"]), m["total_return_pct"], m["cagr_pct"]),
             "  buy and hold: %s    return %.2f%%    CAGR %.2f%%"
             % (money(hold["final"]), hold["total_return_pct"], hold["cagr_pct"]),
             "  max drawdown: strategy %.2f%%, buy and hold %.2f%%"
             % (m["max_drawdown_pct"], hold["max_drawdown_pct"])]
    if trades:
        lines.append("  %d round trips, win rate %.1f%%, in the market %.2f%% of the time"
                     % (m["round_trips"], m["win_rate_pct"], m["exposure_pct"]))
    else:
        lines.append("  no round trips; the strategy stayed in cash the whole time")
    lines.append("")
    for n, t in enumerate(trades, 1):
        verb = "still holding" if t.get("open") else "sold"
        lines.append("  %d. bought at %g, %s at %g: %+.2f%%"
                     % (n, t["entry"], verb, t["exit"], t["return_pct"]))
    lines.append("")
    if m["total_return_pct"] > hold["total_return_pct"]:
        verdict = "On this history the strategy beat simply buying and holding."
    elif m["total_return_pct"] < hold["total_return_pct"]:
        verdict = "On this history the strategy lost to simply buying and holding."
    else:
        verdict = "On this history the strategy matched simply buying and holding."
    lines.append("  " + verdict)
    lines.append("  A backtest is what a rule did on old prices, not what it will do next.")
    if note:
        lines.append("  " + note)
    lines.append("")
    lines.append("Not financial advice. Backtests are hindsight. Past performance does not")
    lines.append("guarantee future results.")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Backtest a strategy on a price history, offline. Not financial advice.")
    parser.add_argument("history",
                        help="prices as JSON ({ticker, prices: [{date, close}]}) or CSV (date,close)")
    parser.add_argument("--strategy", help="strategy JSON; defaults to a 50/200 SMA crossover")
    parser.add_argument("--initial", type=float, help="starting cash; overrides the strategy file")
    parser.add_argument("--out", help="write the full run as JSON to this path")
    parser.add_argument("--json", action="store_true",
                        help="print the JSON run instead of the text report")
    args = parser.parse_args(argv)

    try:
        ticker, rows = read_history(args.history)
        spec = read_strategy(args.strategy) if args.strategy else check_strategy({})
        if args.initial is not None:
            if args.initial <= 0:
                raise BacktestError("--initial must be positive")
            spec["initial"] = args.initial
    except BacktestError as exc:
        print(exc, file=sys.stderr)
        return 2

    closes = [c for _, c in rows]
    dates = [d for d, _ in rows]
    hold = buy_hold(closes, dates, spec["initial"])
    note, code, m, trades = None, 0, None, []
    if spec["type"] == "sma_cross" and len(closes) <= spec["slow"]:
        note = ("not enough history: a %d-day slow SMA needs more than %d closes"
                % (spec["slow"], len(closes)))
        code = 1
    else:
        trades, equity, in_market = simulate(closes, spec)
        m = metrics(equity, dates, in_market, trades, spec["initial"])
        if not trades:
            note = "the strategy never traded; there is nothing to judge but the cash it sat on"
            code = 1
    doc = {"ticker": ticker, "closes": len(rows),
           "from": dates[0].isoformat(), "to": dates[-1].isoformat(),
           "strategy": spec, "result": m, "buy_and_hold": hold, "trades": trades}
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=2)
            fh.write("\n")
    if args.json:
        print(json.dumps(doc, indent=2))
        return code
    if m is None:
        print("%s on %s" % (spec["name"], ticker))
        print("  %d closes, %s to %s: %s" % (len(rows), dates[0], dates[-1], note))
        print("  buy and hold alone: return %.2f%%, CAGR %.2f%%, max drawdown %.2f%%"
              % (hold["total_return_pct"], hold["cagr_pct"], hold["max_drawdown_pct"]))
        print("Not financial advice. Backtests are hindsight. Past performance does not")
        print("guarantee future results.")
        return code
    print(report(ticker, rows, spec, m, hold, trades, note))
    return code


if __name__ == "__main__":
    sys.exit(main())
