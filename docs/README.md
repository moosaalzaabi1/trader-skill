# The landing page

One static HTML page, no build step, no JavaScript, no external
dependencies. GitHub Pages serves the `docs/` folder at:

    https://moosaalzaabi1.github.io/trader-skill/

## To publish (once, after this merges)

Settings, Pages, "Build and deployment", Source: "Deploy from a
branch", Branch: `main`, Folder: `/docs`. Save. The site is live a
minute later and redeploys on every push to `main`.

The page carries the same fine print as the pack: not financial
advice, paper trading default, no order without a typed yes.

## Editing it

`index.html` is the whole site: plain HTML and CSS, badges from
Shields/GitHub Actions, links to the README, QUICKSTART, CONTRIBUTING
and SECURITY. Keep it dependency-free on purpose: it must stay fast,
private (no third-party requests beyond badge images) and it never
loads scripts.
