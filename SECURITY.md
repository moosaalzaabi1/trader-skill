# Security Policy

## Reporting a vulnerability

Do not open a public issue for anything security related. Use GitHub's private vulnerability reporting instead: open the Security tab of this repository and choose Report a vulnerability.

Please include:

- What the problem is and where it lives (file, command, endpoint)
- How to reproduce it
- What you already tried

You should hear back within a few days. Please do not disclose the issue publicly before it is addressed.

## What counts as a security issue here

- Any path where a skill or tool can place an order, move money, or talk to a brokerage without the user typing yes for that exact order.
- Secrets or API keys committed to the repo, pasted into a chat, or written to disk by a tool.
- A script that downloads something and executes it without review (see scripts/install-skillsdirectory.sh for the expected pattern: download, extract, review, then an explicit typed yes).
- Anything that makes the "Needs approval" brokerage permission unnecessary or bypasses it.

## Hard rules this repo keeps

- Only /trader-broker can produce an order, only after /trader-risk passes and the user types yes.
- Brokerage connectors stay on "Needs approval", never "Always allow".
- Paper trading is the default.
- The test suite runs offline. If a test needs the network, that is a bug.
