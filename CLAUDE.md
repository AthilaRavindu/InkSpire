# Inkspire

Jekyll site on GitHub Pages. Tattoo inspiration and style guides. Pinterest
stays connected as a secondary channel but is not the traffic source. Organic
search is what the work has gone into since — Search Console is verified and
the two highest-intent guides were rebuilt for it — though no formal decision
was ever recorded and there is no traffic yet to prove it is working.

- Live: https://athilaravindu.github.io/InkSpire/
- Repo: https://github.com/AthilaRavindu/InkSpire
- Analytics: GA4 `G-CMR2PS9721`

## Hard rules

**Never write a repo file with PowerShell.** `Out-File` and `Set-Content` add a
UTF-8 BOM. A BOM before `---` makes Jekyll skip the front matter and serve the
file raw — and the page still returns HTTP 200, so uptime checks see nothing
wrong. This silently broke every page on the site for three weeks. Use Bash
heredocs, or the Write/Edit tools.

**Never add a hero image URL you have not actually looked at.** Stock photo IDs
get reassigned. Six images in the topic pool had quietly become photographs of
something else; the Japanese tattoo guide was illustrated with a plate of fish
and chips, at HTTP 200. Open the URL and view it before using it.

**Nothing publishes without passing the gate.**

```
python .github/scripts/publish_gate.py            # whole site
python .github/scripts/publish_gate.py page.html  # just this page
```

One script, deterministic, offline, no API keys. `verify-site.yml` runs it, the
weekly content workflow runs it before it commits anything, and the
`publish-check` agent runs it rather than its own copy of the rules. ERROR
blocks publication; WARN is reported and does not. It is tested by
`.github/scripts/test_publish_gate.py`, which feeds it twenty deliberately
broken pages and asserts it refuses nineteen of them.

If you want a new check, add it to that script. Do not write a second
implementation — there used to be two, inlined in CI and in the agent file, and
they drifted apart until the agent file was telling the agent to report the
drift it was causing.

A passing gate is not approval. It proves a page is not broken, not that it is
true, useful or illustrated with the right photograph.

**Free tools only.** Everything in this project runs on genuinely free tiers.
State the cost of anything unprompted, and check free-tier limits against real
expected usage before recommending something.

**Pinterest is connected, but is not the traffic source.** The account and the
site links stay, and the domain claim in `_config.yml` stays. What is gone is
the automation: `post-pin.yml`, `generate_pins.py`, `post_to_pinterest.py`,
`pinterest_auth.py` and the `_pinterest_pins` collection are deleted, and the
API application was denied. Do not reintroduce automated pinning, and do not
build a growth plan that depends on Pinterest volume.

## Layout

- Pages are `*.html` at the repo root, each with Jekyll front matter
- `_layouts/` — `article`, `home`, `legal`, `default`
- `_includes/` — `head.html`, `analytics.html`
- `.github/scripts/generate_post.py` — the weekly Gemini content generator
- `.github/scripts/publish_gate.py` — the technical gate. Keep it.
- `.github/scripts/test_publish_gate.py` — the gate's own tests. Keep these too
- `.github/workflows/verify-site.yml` — runs the gate on push, PR and dispatch
- `.github/workflows/auto-content.yml` — the weekly job. Gates, then opens a
  pull request. It must never push to `main` again.
- `.github/scripts/test_agent_definitions.py` — validates all nine agent
  definitions. Stdlib only. Run it after editing one
- `AGENTS.md` — the nine agents, who hands what to whom, and how to recover
  when a stage fails
- `CONTENT-PLAN.md` — the ranked queue and the briefs, owned by
  `content-strategist`

## Article front matter

Every article page needs all of these:

```
---
layout: article
title: "Title Case Headline, Under 60 Characters"
description: "One or two sentences, 120-160 characters, no title repetition."
article_tag: "Style Guide"
read_time: "8 min"
category: "Featured Guide"
hero_image: "https://images.unsplash.com/photo-...?auto=format&fit=crop&w=1400&q=80"
hero_alt: "plain description of the photo"
date: 2026-12-07
updated: "2026-12-07"
---
```

Body is raw HTML — `<p>` and `<h2>`, no Markdown. British spelling
("colour", "watercolour"). Warm, direct, second person. Do not open an article
by restating its own title. Headings are sentence case, never ALL CAPS.

One exception to British spelling: the search terms inside `amazon.com` affiliate
URLs stay American ("moisturizer", "color"), because that is what shoppers on a
US store type. Prose stays British.

## The business

The site exists to earn money and currently earns nothing.

**It has no primary traffic source.** Pinterest remains connected but is
explicitly not the engine, and nothing has replaced it. Distribution is the
binding constraint — a well monetised page with no readers earns zero. Any
revenue plan has to start there.

- **Revenue:** Amazon Associates, tag `inkspiretatto-20`, 26 links across 17
  pages. `index.html` has none. AdSense planned, not applied for.
- **Analytics:** GA4 `G-CMR2PS9721`. `affiliate_click` and `article_finished`
  fire from `_includes/analytics.html` but are not yet marked as key events in
  the GA UI, so conversion is invisible. GA will not list an event until it has
  fired once, which needs real traffic first.
- **Fixed, so do not re-flag:** the homepage no longer presents Pinterest
  impressions as site visitors, and the legal pages no longer describe a
  Pinterest API integration that does not exist.
- **Open debt:** 34 headings across 6 guides are still in ALL CAPS against the
  house rule, and most guides sit between 650 and 1,300 words. The gate reports
  both as warnings. Pinterest's own numbers are the reason distribution is
  treated as the binding constraint: ~50K monthly impressions produced 2
  outbound clicks in October 2026.

The owner is not a developer: give UI-level steps, name the button. State costs
unprompted, and mark every recommendation automatic or manual.
