---
name: trader-corrcheck
description: >-
  The Concentration Check. Shows what the proposed orders would do to
  the portfolio's sector weights and flags any sector over the cap
  (40 percent by default) before trader-risk sees the orders, because
  five fine stocks from one corner of the market are one bet wearing
  five hats. Reads the portfolio, prices and a sector label file the
  user keeps current. Offline, standard library Python. Use when the
  user says "am I too concentrated", "check my sectors", "what would
  these orders do to my mix", "is this too much tech", or before
  /trader-risk when the batch looks lopsided.
argument-hint: "[--portfolio trader/portfolio.json] [--orders trader/orders.json]"
---

# trader-corrcheck

Diversification fails quietly. Nothing you hold is over the cap, and
still the whole account moves like one stock, because everything in it
shares a sector. This check puts the number on that.

Tool in this folder (standard library Python, no network):

```bash
python3 "${CLAUDE_SKILL_DIR}/corrcheck.py" --help
```

`${CLAUDE_SKILL_DIR}` is this skill's folder, where this SKILL.md lives.

## What it reads and writes

| file | what |
| --- | --- |
| `trader/portfolio.json` | cash and holdings |
| `trader/prices.json` | prices, to value what you hold |
| `trader/orders.json` | the proposed orders, applied on top of the holdings |
| `trader/sectors.json` | sector labels, one per ticker, the user's to keep current |

It writes nothing. `--json` prints the same report as JSON.

Sector labels start from `sectors.example.json` in this folder. Copy
it to `trader/sectors.json` and extend it. The labels are coarse on
purpose; a ticker missing from the file lands in Unknown, which is a
flag of its own.

## What it reports

- every sector after the proposed orders would fill, with value and
  weight, biggest first
- any sector over the cap, `--max-sector-pct` (default 40.0)
- the top single holding after the trades, so the one-name version of
  the same problem is visible too
- exit code 0 when nothing is flagged, 1 when something is

## Why it matters

trader-risk caps any single stock, which is the right rule for one
name. This check looks one level up: five different tickers, each
inside its cap, can still be one sector wearing the whole account.
It does not block anything; it makes the shape visible before the
orders go further.

## Steps

1. Make sure `trader/prices.json` is fresh (trader-alerts can write
   it), since valuing the holdings needs prices.
2. Run the tool on the batch before it goes to trader-risk. A
   concentration problem is better caught here, where the fix is a
   different ticker, not a smaller order.
3. Read the table out loud and let the user decide what to change.
   Never edit an order or loosen the cap yourself.

## What it never does

- Never places, edits or blocks an order. It reports; trader-risk
  decides with the user's real limits.
- Never invents a sector. Unknown tickers are called Unknown.
- Never claims correlation is proven. Stocks in one sector often move
  together; the label is a hint, not a measurement.

## Safety

- Education and tooling, not financial advice.
- Nothing in this skill can place an order. Only trader-broker can,
  and only after trader-risk passes that exact order and the user
  types an explicit yes for it in the chat.
