---
name: trader-journal
description: >-
  The Trade Journal. Writes one entry per trading day into
  trader/journal.md: every order that was proposed, what trader-risk
  said about each one (PASS or BLOCK), and which orders you actually
  said yes to through trader-broker. It reads the state files the rest
  of the pack already writes, so there is nothing new to keep up. Use
  when the user says "keep a trading journal", "log today's trades",
  "write down my decisions", "what did I do today", "review my day",
  or on a schedule after /trader-broker.
argument-hint: "[--trader-dir trader] [--date YYYY-MM-DD]"
---

# trader-journal

The cheapest lesson in trading is the one you write down the same day.
A journal does not make you money; it makes the next decision less of
a guess, because the last one is right there with its result.

Tool in this folder (standard library Python, no network):

```bash
python3 "${CLAUDE_SKILL_DIR}/journal.py"           # appends to trader/journal.md
python3 "${CLAUDE_SKILL_DIR}/journal.py" --json    # prints the entry, writes nothing
```

`${CLAUDE_SKILL_DIR}` is this skill's folder, where this SKILL.md lives.

## What it reads and writes

| file | what |
| --- | --- |
| `trader/orders.json` | the orders proposed today |
| `trader/state/risk.json` | the PASS and BLOCK verdicts trader-risk wrote |
| `trader/state/broker.json` | which orders got your typed yes |
| `trader/journal.md` | where the entry is appended, one per day |

If risk.json or broker.json is missing the entry still writes; those
orders show a dash instead of a verdict.

## The entry

One dated block per day, newest at the bottom:

```
## 2026-11-29

Proposed 3 orders: 2 passed risk, 1 blocked, 0 without a verdict.
Placed with a typed yes: 2.

| order | risk | placed |
| --- | --- | --- |
| buy AAPL $1,250.00 | PASS | yes 10:02 |
| buy KO $708.00 | PASS | yes 10:07 |
| buy TSLA $600.00 | BLOCK | - |

A journal records what happened. It does not predict what will.
```

## Why it matters

The pack already knows what you proposed and what risk allowed. What
it does not keep is the shape of the day: the batch you almost placed
while the news was loud, the ticker that keeps coming back blocked.
The journal holds those, in your own words next to the tool's.

## Steps

1. Run the tool after the day's orders are settled in the files
   (after trader-risk checked them, and after trader-broker took your
   yes or did not).
2. Read the entry back to the user in plain words. Point out the
   pattern worth noticing: blocked orders that keep coming back, or
   yeses given on a day the market was moving fast.
3. Use `--date` to write an entry for a past day the user describes.
   Do not invent numbers; if the files are missing for that day, say
   so instead of filling the page.

## What it never does

- Never writes an order, never edits one, never re-runs a risk check.
- Never fills a gap from memory or guesswork. The files are the record.
- Never treats the journal as evidence for a trade. It is a record, not
  a reason.

## Safety

- Education and tooling, not financial advice.
- Nothing in this skill can place an order. Only trader-broker can, and
  only after trader-risk passes that exact order and the user types an
  explicit yes for it in the chat.
