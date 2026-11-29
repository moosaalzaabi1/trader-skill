---
name: trader-backtest
description: >-
  The Strategy Tester. Replays a trading rule over historical prices and
  shows what it would have returned before real money is risked: total
  return, CAGR, max drawdown, win rate and time in the market, always
  next to the same numbers for simply buying and holding. Runs offline
  on a price history file (JSON or CSV) from any source, including the
  one /trader-alerts reads. Use when the user says "backtest this
  strategy", "would this have worked", "test a moving average
  crossover", "how would it have done", "what if I had held", or
  "compare this rule to just holding".
argument-hint: "[history file] [--strategy strategy.json]"
---

# trader-backtest

Everyone has a strategy that sounds great in their head. A backtest is
the honest test: replay the rule on old prices, see the numbers, and
compare them to doing nothing clever at all.

Tool in this folder (standard library Python, no network):

```bash
python3 "${CLAUDE_SKILL_DIR}/backtest.py" --help
```

## What it reads and writes

- History: a JSON file like `{"ticker": "AAPL", "prices": [{"date":
  "2021-01-04", "close": 129.41}, ...]}`, or a CSV with `date` and
  `close` columns (a `ticker` column is optional). Any source works:
  your broker's export, the Yahoo Finance chart endpoint /trader-alerts
  uses, a file you paste by hand. Closes must be positive and dates are
  ISO (2024-06-03).
- Strategy: a JSON file, `strategy.example.json` in this folder to
  start from:

  ```json
  {"name": "50/200 day SMA crossover", "type": "sma_cross",
   "fast": 50, "slow": 200, "initial": 10000}
  ```

  `sma_cross` buys when the fast average crosses above the slow one
  and sells when it crosses below. `hold` buys the first close and
  never sells, the baseline the strategy has to beat.
- Writes the full run (result, baseline, every trade) to JSON with
  `--out`, or prints it with `--json`.

## What it measures

For the strategy and for plain buying and holding, from the same
starting cash:

- final value, total return, CAGR
- max drawdown, the deepest hole on the way
- win rate and round-trip count; a position still open at the end is
  marked to the last close and labelled open
- exposure, the share of closes spent in the market

## The rules it plays by

- Long only, all in or all out, fills at the close that triggers them.
  No shorting, no leverage, no options, same limits as the pack.
- Costs are ignored on purpose: no commissions, no slippage, no
  dividends. Say so when you read the numbers out, since real trading
  pays all three.
- A crossover that never triggers means the run has no trades; the
  report says so instead of inventing a number.

## Steps

1. Get a history into `trader/history.json` (or a CSV). Say the dates
   you want out loud; more history makes the averages meaningful.
2. Write the strategy to `trader/strategy.json`, or start from
   `strategy.example.json` and edit the numbers.
3. Run the test:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/backtest.py trader/history.json \
     --strategy trader/strategy.json --out trader/backtest.json
   ```

4. Read the report out loud, both columns. If the rule loses to
   buying and holding on old prices, it does not deserve real money.
   If it wins, remember the trap: the same history is usually what the
   rule was tuned on, so the win can be an echo. Ask what would make
   it fail, and whether the user could have sat through the drawdown.
5. Only after the rule earns its place does the order path begin:
   `/trader-budget` to size it, `/trader-risk` to check it,
   `/trader-broker` to show the ticket the user must type yes for.

## Example

An illustration of the shape of a report (numbers invented for this
page, not a real run):

```
50/200 day SMA crossover on AAPL
  1009 closes, 2021-01-04 to 2024-12-31, starting cash $10,000.00

  strategy:     $14,120.00    return 41.20%    CAGR 9.05%
  buy and hold: $16,880.00    return 68.80%    CAGR 14.02%
  max drawdown: strategy 22.10%, buy and hold 30.12%
  11 round trips, win rate 36.4%, in the market 63.21% of the time

  1. bought at 119.98, sold at 116.21: -3.14%
  2. bought at 147.23, sold at 141.77: -3.71%

  On this history the strategy lost to simply buying and holding.
  A backtest is what a rule did on old prices, not what it will do next.

Not financial advice. Backtests are hindsight. Past performance does not
guarantee future results.
```

## What it never does

- Never calls a good backtest a promise. Past performance does not
  guarantee future results, and the report says so every time.
- Never hides the buy-and-hold column; a strategy that only looks good
  alone is not good.
- Never sends anything to `/trader-budget` or an order path by itself.

## Safety

Education and tooling, not financial advice. This skill only does
arithmetic on old prices. Nothing places an order except
`/trader-broker`, after `/trader-risk` passes that exact order and the
user types an explicit yes for it in the chat.
