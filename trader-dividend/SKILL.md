---
name: trader-dividend
description: >-
  The Dividend Tracker. Estimates the dividend income due on what you
  hold over the next window (45 days by default), from a schedule file
  the user keeps current with real amounts and dates, and warns when a
  proposed sell would land just before a stock's ex-date, which is the
  way to lose a dividend without noticing. Offline, standard library
  Python. Use when the user says "what dividends are coming", "how
  much will I get paid", "when is the ex-date", "should I sell before
  the dividend", or before /trader-rebalance sells something.
argument-hint: "[--portfolio trader/portfolio.json] [--schedule trader/dividends.json]"
---

# trader-dividend

A dividend is the quiet half of a return, and the easiest one to trip
over: sell one day early and the buyer you never meet collects it
instead of you.

Tool in this folder (standard library Python, no network):

```bash
python3 "${CLAUDE_SKILL_DIR}/dividend.py" --help
```

`${CLAUDE_SKILL_DIR}` is this skill's folder, where this SKILL.md lives.

## What it reads and writes

| file | what |
| --- | --- |
| `trader/portfolio.json` | the holdings, cash and shares |
| `trader/dividends.json` | the schedule the user keeps current: ex-date, pay date, amount per share |
| `trader/orders.json` | optional, the proposed orders, to catch a sell near an ex-date |

It writes nothing. `--json` prints the same report as JSON.

The schedule starts from `dividends.example.json` in this folder.
Copy it to `trader/dividends.json` and put the real rows in: the
company's investor relations page or the broker's own record is the
source, and this file is a copy of it, not a live feed. A row past its
ex-date simply stops showing, so the file only needs the next few
months to be useful.

## What it reports

```
| ticker | shares | ex-date | pay-date | per share | estimated |
```

- the estimated income for the window, share count times amount per
  share, nothing cleverer than that
- a warning for every proposed sell whose ex-date falls inside the
  warn window (10 days by default)
- nothing at all when nothing is due, exit code 1, rather than a made
  up number

## Why it matters

Rebalancing and tax harvesting both sell things, and both can sell
them a week before an ex-date. This check is the cheap guard: it does
not stop the sell, it makes the cost visible before you say yes.

## Steps

1. Make sure `trader/portfolio.json` is current (it is the same file
   trader-budget and trader-rebalance read).
2. Keep `trader/dividends.json` honest. Amounts change, dates slip,
   and a schedule nobody updates is worse than none.
3. Run the tool, read the table out loud, and give the total as an
   estimate, never a promise.

## What it never does

- Never fetches dividend data. The schedule is the user's to keep
  current; this tool only does the arithmetic on it.
- Never advises holding a stock just for the dividend.
- Never places or changes an order.

## Safety

- Education and tooling, not financial advice. Estimates depend on a
  schedule the user maintains; companies change amounts and dates.
- Nothing in this skill can place an order. Only trader-broker can,
  and only after trader-risk passes that exact order and the user
  types an explicit yes for it in the chat.
