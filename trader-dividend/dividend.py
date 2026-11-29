"""The Dividend Tracker: estimate upcoming income from the schedule you keep current."""

import argparse
import datetime
import json
import sys


def read_json(path, required=True):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        if required:
            print("dividend: missing %s" % path, file=sys.stderr)
        return None
    except (OSError, ValueError) as exc:
        print("dividend: cannot read %s: %s" % (path, exc), file=sys.stderr)
        return None


def parse_day(value):
    try:
        return datetime.date.fromisoformat(str(value))
    except ValueError:
        return None


def holdings_list(portfolio):
    """Accept {'holdings': {'AAPL': {'qty': 10}}} or a list of rows."""
    raw = portfolio.get("holdings", {}) if isinstance(portfolio, dict) else {}
    out = []
    if isinstance(raw, dict):
        for symbol, row in raw.items():
            qty = row.get("qty", row.get("shares", 0)) if isinstance(row, dict) else row
            out.append((str(symbol).upper(), qty))
    elif isinstance(raw, list):
        for row in raw:
            if isinstance(row, dict):
                out.append((str(row.get("symbol", "?")).upper(), row.get("qty", 0)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="dividend.py",
        description="Estimate the dividends due on what you hold, "
                    "from a schedule file you keep current.")
    ap.add_argument("--portfolio", default="trader/portfolio.json")
    ap.add_argument("--schedule", default="trader/dividends.json")
    ap.add_argument("--orders", default=None,
                    help="trader/orders.json, to warn about a sell just before an ex-date")
    ap.add_argument("--as-of", default=datetime.date.today().isoformat())
    ap.add_argument("--days", type=int, default=45,
                    help="the window to look ahead (default: 45)")
    ap.add_argument("--warn-days", type=int, default=10,
                    help="how close a sell before an ex-date is worth a warning (default: 10)")
    ap.add_argument("--json", action="store_true", help="print JSON, write nothing")
    args = ap.parse_args(argv)

    asof = parse_day(args.as_of)
    if asof is None:
        print("dividend: --as-of must be ISO (YYYY-MM-DD)", file=sys.stderr)
        return 2
    portfolio = read_json(args.portfolio)
    if portfolio is None:
        return 2
    schedule = read_json(args.schedule, required=False)
    if schedule is None:
        print("dividend: missing %s (start one from trader-dividend/dividends.example.json)"
              % args.schedule, file=sys.stderr)
        return 2

    orders = []
    if args.orders is not None:
        orders = read_json(args.orders)
        if orders is None:
            return 2
    if not isinstance(orders, list):
        print("dividend: orders must be a list", file=sys.stderr)
        return 2

    rows = []
    total = 0.0
    for symbol, qty in holdings_list(portfolio):
        info = schedule.get(symbol)
        if not isinstance(info, dict):
            continue
        ex = parse_day(info.get("ex_date"))
        if ex is None:
            print("dividend: %s has a bad ex_date in %s" % (symbol, args.schedule),
                  file=sys.stderr)
            return 2
        days_away = (ex - asof).days
        if days_away < 0 or days_away > args.days:
            continue
        try:
            amount = float(info.get("amount_per_share", 0) or 0)
            qty = float(qty)
        except (TypeError, ValueError):
            print("dividend: bad amount or share count for %s" % symbol, file=sys.stderr)
            return 2
        income = qty * amount
        total += income
        rows.append({"symbol": symbol, "shares": qty, "ex_date": ex.isoformat(),
                     "pay_date": str(info.get("pay_date", "")),
                     "amount_per_share": amount,
                     "estimated_income": round(income, 2),
                     "days_away": days_away})
    rows.sort(key=lambda r: r["days_away"])

    warns = []
    for o in orders:
        if str(o.get("side", "")).lower() != "sell":
            continue
        symbol = str(o.get("symbol", "")).upper()
        info = schedule.get(symbol)
        if not isinstance(info, dict):
            continue
        ex = parse_day(info.get("ex_date"))
        if ex is None:
            continue
        gap = (ex - asof).days
        if 0 <= gap <= args.warn_days:
            warns.append({"symbol": symbol, "ex_date": ex.isoformat(), "days_away": gap})

    if args.json:
        print(json.dumps({"as_of": asof.isoformat(), "window_days": args.days,
                          "estimated_total": round(total, 2), "rows": rows,
                          "sell_warnings": warns}, indent=2))
        return 0 if rows else 1

    if not rows:
        print("No dividends scheduled in the next %d days for what you hold." % args.days)
        print("")
        print("Estimates depend on the schedule file you keep current, and companies")
        print("change amounts and dates. Not financial advice.")
        return 1

    print("Dividends due in the next %d days, as of %s:" % (args.days, asof.isoformat()))
    print("")
    print("| ticker | shares | ex-date | pay-date | per share | estimated |")
    print("| --- | --- | --- | --- | --- | --- |")
    for r in rows:
        print("| %s | %.0f | %s | %s | $%.2f | $%.2f |"
              % (r["symbol"], r["shares"], r["ex_date"], r["pay_date"] or "-",
                 r["amount_per_share"], r["estimated_income"]))
    print("")
    print("Estimated income this window: $%.2f" % total)
    if warns:
        print("")
        for w in warns:
            print("Warning: a proposed sell of %s has its ex-date on %s, only %d days away."
                  % (w["symbol"], w["ex_date"], w["days_away"]))
    print("")
    print("Estimates, from the schedule file you keep current. Companies change")
    print("amounts and dates without much notice. Not financial advice.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
