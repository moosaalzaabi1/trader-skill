# Quickstart

The ten-minute path from a clean machine to your first paper trade.
Nothing here risks money: paper trading is the default, and no order
goes anywhere until you type yes for it.

## 0. What you need

- Claude Code (or paste any SKILL.md into a chat for the method alone)
- Python 3.8 or newer: check with `python3 --version`
- Ten minutes

## 1. Install

Paste this into Claude:

```
https://github.com/Jakeschincariol/trader-skill

install skill
```

Or, in Claude Code:

```
/plugin marketplace add Jakeschincariol/trader-skill
/plugin install trader-skill@trader-skill
```

Prefer plain folder copies, or project-local installs? See the Install
section of the README.

## 2. One-time setup (two minutes)

SEC asks every script that reads EDGAR to identify itself. Put your
name and email in `trader/config.json`:

```json
"sec_user_agent": "Your Name you@example.com"
```

Then prove the install is healthy, offline, no keys needed:

```bash
python3 -m unittest discover -s tests -v
```

All green means the tools and fixtures arrived intact.

## 3. Your first paper trade (five minutes)

Copy an investor with $5,000 of play money:

1. `/trader-copycat` "copy Berkshire's top 5" writes `trader/targets.json`
   with the holdings and weights, and what changed since last quarter.
2. `/trader-budget` with $5,000 sizes the positions, keeps a cash
   buffer and caps any single stock. Paper mode is on by default.
3. `/trader-risk` checks every proposed order against your limits.
4. `/trader-broker` shows the exact ticket. Read it. Only if you mean
   it, type yes for that order. Nothing goes through without that yes.

## 4. Prove a rule before you trust it (recommended)

Before you trade any rule, show it old prices. `/trader-backtest`
takes a price history (JSON or CSV, any source) and a strategy file,
and reports what the rule would have returned, always next to simply
buying and holding. A rule that loses to holding on old prices does
not deserve real money. See `trader-backtest/SKILL.md` for the exact
commands.

## 5. Put the watchers to work

On a schedule:

- `/trader-news` flags headlines on what you hold
- `/trader-pelosi` alerts when a new congressional trade disclosure posts
- `/trader-alerts` rings at your price levels

## 6. When, and only when, you are ready for real money

- Set `"paper": false` deliberately, knowing what it means
- Keep the brokerage connector on "Needs approval", never "Always allow"
- Start with money you can afford to lose, sized by `/trader-budget`

## The fine print, once more

Not financial advice. These skills read public data and do arithmetic.
You can lose money. No trade goes through until you type yes for that
exact order. The README's Fine print section has the full list.
