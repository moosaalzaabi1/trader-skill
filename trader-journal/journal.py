"""The Trade Journal: one honest entry per day, from the files the pack already wrote."""

import argparse
import datetime
import json
import os
import sys

HEADER = "# Trade journal"
INTRO = ("One entry per trading day: what was proposed, what risk said, "
         "and what you said yes to.")


def read_json(path, required=True):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        if required:
            print("journal: missing %s" % path, file=sys.stderr)
        return None
    except (OSError, ValueError) as exc:
        print("journal: cannot read %s: %s" % (path, exc), file=sys.stderr)
        return None


def money(value):
    try:
        return "{:,.2f}".format(float(value))
    except (TypeError, ValueError):
        return str(value)


def order_label(order):
    symbol = str(order.get("symbol", "?")).upper()
    side = str(order.get("side", "?")).lower()
    notional = order.get("notional")
    qty = order.get("qty")
    if notional is not None:
        return "%s %s $%s" % (side, symbol, money(notional))
    if qty is not None:
        return "%s %s %s shares" % (side, symbol, qty)
    return "%s %s" % (side, symbol)


def as_list(node):
    if isinstance(node, list):
        return node
    if isinstance(node, dict):
        for key in ("verdicts", "placed", "orders"):
            if isinstance(node.get(key), list):
                return node[key]
    return []


def find_verdict(order, verdicts):
    fp = order.get("fingerprint")
    if fp:
        for v in verdicts:
            if v.get("fingerprint") == fp:
                return v
    symbol = str(order.get("symbol", "")).upper()
    side = str(order.get("side", "")).lower()
    for v in verdicts:
        if (str(v.get("symbol", "")).upper() == symbol
                and str(v.get("side", "")).lower() == side):
            return v
    return None


def find_receipt(order, placed):
    symbol = str(order.get("symbol", "")).upper()
    side = str(order.get("side", "")).lower()
    for p in placed:
        if (str(p.get("symbol", "")).upper() == symbol
                and str(p.get("side", "")).lower() == side):
            return p
    return None


def verdict_of(order, verdicts):
    v = find_verdict(order, verdicts)
    if v is None:
        return "-"
    value = str(v.get("verdict", "")).upper()
    return value if value in ("PASS", "BLOCK") else "-"


def build_entry(day, orders, verdicts, placed):
    passed = sum(1 for o in orders if verdict_of(o, verdicts) == "PASS")
    blocked = sum(1 for o in orders if verdict_of(o, verdicts) == "BLOCK")
    yes = sum(1 for o in orders
              if (find_receipt(o, placed) or {}).get("yes"))
    lines = ["## %s" % day, ""]
    lines.append("Proposed %d orders: %d passed risk, %d blocked, %d without a verdict."
                 % (len(orders), passed, blocked, len(orders) - passed - blocked))
    lines.append("Placed with a typed yes: %d." % yes)
    lines.append("")
    lines.append("| order | risk | placed |")
    lines.append("| --- | --- | --- |")
    for o in orders:
        receipt = find_receipt(o, placed)
        note = "-"
        if receipt is not None:
            note = "yes" if receipt.get("yes") else "no"
            if receipt.get("yes_at"):
                note = "%s %s" % (note, receipt["yes_at"])
        lines.append("| %s | %s | %s |"
                     % (order_label(o), verdict_of(o, verdicts), note))
    lines.append("")
    lines.append("A journal records what happened. It does not predict what will.")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="journal.py",
        description="Write one journal entry per day from the trader/ state files.")
    ap.add_argument("--trader-dir", default="trader",
                    help="the trader/ folder (default: trader)")
    ap.add_argument("--date", default=None,
                    help="the entry date, ISO (default: today)")
    ap.add_argument("--json", action="store_true",
                    help="print the entry as JSON, write nothing")
    args = ap.parse_args(argv)

    tdir = args.trader_dir
    orders = read_json(os.path.join(tdir, "orders.json"))
    if orders is None:
        return 2
    if not isinstance(orders, list):
        print("journal: orders.json must be a list of orders", file=sys.stderr)
        return 2
    if not orders:
        print("journal: no proposed orders, nothing to journal for %s"
              % (args.date or "today"))
        return 1

    risk = read_json(os.path.join(tdir, "state", "risk.json"),
                     required=False) or {}
    broker = read_json(os.path.join(tdir, "state", "broker.json"),
                       required=False) or {}
    verdicts = as_list(risk)
    placed = as_list(broker)
    day = args.date or datetime.date.today().isoformat()

    if args.json:
        rows = []
        for o in orders:
            v = find_verdict(o, verdicts)
            rows.append({"order": order_label(o),
                         "risk": verdict_of(o, verdicts),
                         "reasons": list((v or {}).get("reasons", [])),
                         "placed": bool((find_receipt(o, placed) or {}).get("yes"))})
        print(json.dumps({"date": day, "orders": rows}, indent=2))
        return 0

    entry = build_entry(day, orders, verdicts, placed)
    path = os.path.join(tdir, "journal.md")
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            body = fh.read().rstrip("\n")
    else:
        body = "%s\n\n%s" % (HEADER, INTRO)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body + "\n\n" + entry + "\n")
    print("journal: wrote %s (%d orders, %s)" % (path, len(orders), day))
    return 0


if __name__ == "__main__":
    sys.exit(main())
