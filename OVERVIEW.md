# Inkspire — Overview

A tattoo guide site that runs itself, with Claude agents watching what it publishes.

- **Live:** https://athilaravindu.github.io/InkSpire/
- **Repo:** https://github.com/AthilaRavindu/InkSpire
- **Stack:** Jekyll on GitHub Pages. Free hosting, no server, no database.

---

## The project

The site publishes tattoo guides and earns through Amazon Associates links.
A weekly automation writes a new article by itself. The agents below exist
because nothing was reading what it wrote before it went live — and that is now
structurally impossible, because the bot opens a pull request instead of
publishing.

**Where it stands:** 16 guides, ~17,000 words. Pinterest was the only traffic
source and has been ruled out as the engine, so the site is betting on Google
organic search. No meaningful traffic yet. Google Search Console is verified
and the sitemap carries 22 URLs.

**The two pages that can actually earn** are `tattoo-cost-guide.html` (someone
pricing a decision) and `aftercare-guide.html` (someone who needs balm and
sunscreen this week). Both have been rewritten to 1,900–2,300 words. Every
other guide is information-intent, which means display ads rather than
affiliate — and that needs traffic first.

---

## The website

| | |
|---|---|
| Pages | 16 guides + homepage, archive, 3 legal pages |
| Layouts | `_layouts/` — article, home, legal, default |
| Styles | one `style.css` |
| Analytics | GA4 `G-CMR2PS9721` |
| Revenue | Amazon Associates, tag `inkspiretatto-20` |

`articles.html` lists every guide automatically and is linked from the
homepage and every article footer. That matters: the weekly bot trims the
homepage to six cards, and before that link existed the guides it evicted
became unreachable.

### Automation (GitHub Actions, no Claude)

- **`auto-content.yml`** — Mondays, Google Gemini writes an article. It then
  has to pass the publish gate, and only then does it open a **pull request**.
  It no longer commits to `main`, so nothing the bot writes is live until you
  merge it. Lands late afternoon or evening UTC, not at 08:00.
- **`verify-site.yml`** — on every push and pull request, runs the publish
  gate's own tests and then the gate itself.

### The publish gate

One file, `.github/scripts/publish_gate.py`, is the technical check for
everything. Run it yourself any time:

```
python .github/scripts/publish_gate.py
```

It needs no API key and no internet. It blocks a UTF-8 BOM, missing front
matter, a broken internal link, an unfinished `TODO`, an affiliate link with no
disclosure, and unbalanced Liquid. It warns about thin pages, ALL CAPS
headings and American spellings without blocking them.

`.github/scripts/test_publish_gate.py` feeds the gate twenty deliberately
broken pages and checks it refuses nineteen of them, so the gate cannot quietly
stop working.

**What it cannot do:** see a hero image (it never touches the network), build
the site (there is no Ruby here), or judge whether the writing is any good.
Those still need a person or an agent that looks.

Full detail, including the handoffs and what to do when a stage fails, is in
`AGENTS.md`.

---

## The agents

Seven live in `.claude/agents/` and run when you open a Claude Code session in
this repo. Call them by name: *"run publish-check"*.

They hand work to each other in a line — evidence, then a plan, then a draft,
then a review — and **none of them can publish.** You merge.

| Agent | What it does |
|---|---|
| **search-performance** | Reads a Search Console or GA4 CSV you downloaded and says what the site actually ranks for. It cannot fetch the data itself, so it will tell you which button to click. The only agent working from measurements. |
| **content-strategist** | Decides what to write next and why, and writes the brief. Owns `CONTENT-PLAN.md`. Will tell you not to write something, which is often the right answer. |
| **article-writer** | Drafts a guide from a brief in the house voice. Asks for a brief rather than picking its own topic. Must pass the gate; cannot approve its own work. |
| **post-reviewer** | Reviews the bot's pull request before you merge it. Fetches the hero image and checks it really shows a tattoo, then checks the facts and the padding — the things the gate cannot. Gives one verdict: merge, merge after fixes, or do not merge. |
| **seo-auditor** | Whether a page matches what a searcher wants, plus internal linking and keyword overlap. Read-only. |
| **monetisation** | Revenue strategy, starting from the fact that there is no proven traffic yet. Free options first, UI-level steps, no invented numbers. |
| **publish-check** | Runs the gate and reports what it *cannot* check mechanically, clearly marked as unverified rather than fine. Read-only. |

### Scheduled cloud agent

**Inkspire weekly post review** — Tuesdays 06:00 UTC (11:35 Sri Lanka), a few
hours after the generator lands. Runs `post-reviewer` against the new article
and reports; it cannot commit or push.

Manage it at https://claude.ai/code/routines

> **Known limit:** the cloud sandbox blocks `live.staticflickr.com`,
> `images.pexels.com` and `images.unsplash.com`, so it cannot see hero images —
> the check it exists for. Add those hosts to the cloud environment's allowed
> network domains to fix it. Until then it checks everything except the photo.

---

## Two failures worth remembering

Both are recorded in `CLAUDE.md`, and both returned HTTP 200 while broken.

**The BOM.** Writing a repo file with PowerShell adds a byte order mark.
A BOM before `---` makes Jekyll skip the front matter and serve the file raw.
Uptime checks saw nothing wrong for three weeks. *Never write repo files with
PowerShell.*

**Rotten stock photos.** Image IDs get reassigned. Six pool images had quietly
become pictures of something else — the Japanese tattoo guide was illustrated
with a plate of fish and chips. *Never add an image nobody has looked at.*
The generator now also rejects portrait images, which crop to a third of their
height and cut people's heads off.
