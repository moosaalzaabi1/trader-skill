"""The Concentration Check: would these orders crowd the account into one corner?"""

import argparse
import json
import sys


def read_json(path, required=True):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        if required:
            print("corrcheck: missing %s" % path, file=sys.stderr)
        return None
    except (OSError, ValueError) as exc:
        print("corrcheck: cannot read %s: %s" % (path, exc), file=sys.stderr)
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


def lookup_price(prices, symbol):
    row = prices.get(symbol) if isinstance(prices, dict) else None
    if isinstance(row, dict):
        row = row.get("price")
    try:
        return float(row)
    except (TypeError, ValueError):
        return None


def money(value):
    return "{:,.2f}".format(value)


def apply_orders(values, cash, orders, prices, prices_path):
    for o in orders:
        side = str(o.get("side", "")).lower()
        symbol = str(o.get("symbol", "?")).upper()
        notional = o.get("notional")
        try:
            if notional is not None:
                value = float(notional)
            else:
                price = lookup_price(prices, symbol)
                if price is None:
                    print("corrcheck: order on %s has no notional and no price in %s"
                          % (symbol, prices_path), file=sys.stderr)
                    return False, values, cash
                value = float(o.get("qty", 0) or 0) * price
        except (TypeError, ValueError):
            print("corrcheck: bad amount in order on %s" % symbol, file=sys.stderr)
            return False, values, cash
        if side == "buy":
            cash -= value
            values[symbol] = values.get(symbol, 0.0) + value
        elif side == "sell":
            cash += value
            values[symbol] = max(0.0, values.get(symbol, 0.0) - value)
    return True, values, cash


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="corrcheck.py",
        description="Sector concentration after the proposed orders.")
    ap.add_argument("--portfolio", default="trader/portfolio.json")
    ap.add_argument("--orders", default=None,
                    help="the proposed orders (default: trader/orders.json if present)")
    ap.add_argument("--prices", default="trader/prices.json")
    ap.add_argument("--sectors", default="trader/sectors.json")
    ap.add_argument("--max-sector-pct", type=float, default=40.0,
                    help="the sector cap in percent (default: 40.0)")
    ap.add_argument("--json", action="store_true", help="print JSON, write nothing")
    args = ap.parse_args(argv)

    portfolio = read_json(args.portfolio)
    prices = read_json(args.prices)
    sectors = read_json(args.sectors)
    if portfolio is None or prices is None or sectors is None:
        return 2

    if args.orders is None:
        orders = read_json("trader/orders.json", required=False) or []
    else:
        orders = read_json(args.orders)
        if orders is None:
            return 2
    if not isinstance(orders, list):
        print("corrcheck: orders must be a list", file=sys.stderr)
        return 2

    values = {}
    for symbol, qty in holdings_list(portfolio):
        price = lookup_price(prices, symbol)
        if price is None:
            print("corrcheck: no price for %s in %s" % (symbol, args.prices),
                  file=sys.stderr)
            return 2
        try:
            values[symbol] = float(qty) * price
        except (TypeError, ValueError):
            print("corrcheck: bad share count for %s" % symbol, file=sys.stderr)
            return 2

    try:
        cash = float(portfolio.get("cash", 0) or 0) if isinstance(portfolio, dict) else 0.0
    except (TypeError, ValueError):
        print("corrcheck: bad cash value in %s" % args.portfolio, file=sys.stderr)
        return 2

    ok, values, cash = apply_orders(values, cash, orders, prices, args.prices)
    if not ok:
        return 2

    total = sum(values.values())
    buckets = {}
    for symbol, value in values.items():
        sec = str(sectors.get(symbol, "Unknown"))
        buckets[sec] = buckets.get(sec, 0.0) + value
    cap = args.max_sector_pct
    rows = []
    for sec in sorted(buckets, key=lambda s: -buckets[s]):
        pct = (100.0 * buckets[sec] / total) if total else 0.0
        rows.append((sec, buckets[sec], pct))
    flagged = [r for r in rows if r[2] > cap]
    top = None
    if values:
        top_symbol, top_value = max(values.items(), key=lambda kv: kv[1])
        top = {"symbol": top_symbol,
               "weight_pct": round((100.0 * top_value / total) if total else 0.0, 2)}

    if args.json:
        print(json.dumps({
            "sectors": {sec: round(pct, 2) for sec, _, pct in rows},
            "sector_values": {sec: round(value, 2) for sec, value, _ in rows},
            "flagged": [sec for sec, _, _ in flagged],
            "top_holding": top,
            "account_value": round(total, 2),
        }, indent=2))
        return 1 if flagged else 0

    print("Concentration check, after the proposed orders:")
    print("")
    print("| sector | value | weight |")
    print("| --- | --- | --- |")
    for sec, value, pct in rows:
        print("| %s | $%s | %.1f%% |" % (sec, money(value), pct))
    print("")
    for sec, _, pct in flagged:
        print("Over the %.1f%% sector cap: %s at %.1f%%." % (cap, sec, pct))
    if flagged:
        print("")
    if top:
        print("Top holding after the trades: %s at %.1f%%."
              % (top["symbol"], top["weight_pct"]))
    print("Cash after the trades: $%s." % money(cash))
    print("")
    print("Sector labels come from the file you keep current and are a hint,")
    print("not a measurement. Not financial advice.")
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main())
