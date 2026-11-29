# Contributing

## Run the tests before you push

The suite runs offline, on small fixtures cut from the real filings. No network, no API keys, nothing to pip install:

python3 -m unittest discover -s tests -v

GitHub runs the same command on every push and pull request (see .github/workflows/tests.yml). Keep it green. A pull request that fails the suite does not get merged.

## Adding a new skill

1. Create a folder at the repo root named trader-<thing>.
2. Add a SKILL.md with YAML frontmatter. name: must match the folder name, and description: must be a real explanation (a few sentences), not a fragment.
3. If the skill can lead to an order, its SKILL.md must carry the safety rule: not financial advice, and nothing goes through until the user types yes for that exact order.
4. Write tools as plain standard-library Python. Read public endpoints politely: SEC asks every script to identify itself (see trader/config.json, sec_user_agent) and to stay under 10 requests a second.
5. Add tests/test_<thing>.py that runs offline against a fixture under tests/fixtures/. Never make the suite depend on the network.
6. Update the command table in README.md and the checks in tests/test_repo.py so the suite stays honest about what the repo contains.

## The safety convention (do not weaken it)

- Paper trading is the default. "paper": true in config.example.json.
- Only /trader-broker can produce an order, and only after /trader-risk passes that exact order and the user types yes for it in the chat.
- Brokerage connectors stay on "Needs approval", never "Always allow".
- No options, margin, short selling or leverage unless the user turns them on.
- Keys live in environment variables, never in the chat, the code, or the repo.

If a change makes any of those rules weaker, it will be rejected no matter how nice the rest of the pull request is.

## Commits and pull requests

Small, focused pull requests against main. Say what changed and why. If a test had to change, explain why in the pull request body.

## License

MIT. By contributing you agree your contributions are MIT licensed too.
