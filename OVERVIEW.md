# Inkspire — Overview

A tattoo guide site that runs itself, with Claude agents watching what it publishes.

- **Live:** https://athilaravindu.github.io/InkSpire/
- **Repo:** https://github.com/AthilaRavindu/InkSpire
- **Stack:** Jekyll on GitHub Pages. Free hosting, no server, no database.

---

## The project

The site publishes tattoo guides and earns through Amazon Associates links.
A weekly automation writes a new article by itself; the agents below exist
because nothing was reading what it wrote before it went live.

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

- **`auto-content.yml`** — Mondays, Google Gemini writes an article and commits
  it straight to `main`. Lands late afternoon or evening UTC, not at 08:00.
- **`verify-site.yml`** — on every push, catches a UTF-8 BOM or missing front
  matter. A BOM makes Jekyll serve a page as raw text *while still returning
  HTTP 200*, which once broke every page on the site for three weeks.

---

## The agents

Five live in `.claude/agents/` and run when you open a Claude Code session in
this repo. Call them by name: *"run publish-check"*.

| Agent | What it does |
|---|---|
| **post-reviewer** | Reads what the Monday bot published. Fetches the hero image and checks it really shows a tattoo, plus front matter, spelling, stray Markdown. |
| **publish-check** | Read-only sweep: BOMs, front matter, dead links, orphan pages, broken images, GA tag. |
| **seo-auditor** | Titles, descriptions, headings, internal linking, keyword overlap, content gaps. Read-only. |
| **article-writer** | Drafts a new guide in the house voice and front matter. Verifies its own output. Does not push. |
| **monetisation** | Revenue strategy. Starts from the fact that the site has no traffic source, so its first job is choosing a channel — not optimising links. Free options first, UI-level steps, no invented numbers. |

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
