# Inkspire

Jekyll site on GitHub Pages. Tattoo inspiration and style guides, fed by a
~50K-monthly-view Pinterest account.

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

**Free tools only.** Everything in this project runs on genuinely free tiers.
State the cost of anything unprompted, and check free-tier limits against real
expected usage before recommending something.

**Pinterest pins are posted by hand on purpose.** The Pinterest API
application was denied. Do not re-enable automatic publishing or RSS
auto-publish. Note: `.github/workflows/post-pin.yml` is still on a daily cron
and is likely failing every day — worth disabling.

## Layout

- Pages are `*.html` at the repo root, each with Jekyll front matter
- `_layouts/` — `article`, `home`, `legal`, `default`
- `_includes/` — `head.html`, `analytics.html`
- `_pinterest_pins/` — pin copy collection
- `.github/scripts/` — Gemini content generator, pin generator, Pinterest poster
- `.github/workflows/verify-site.yml` — the BOM / front-matter guard. Keep it.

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
by restating its own title.

## The business

The site exists to earn money and currently earns close to nothing.

- Traffic comes from Pinterest (`PinTastic00`, ~50-57K monthly impressions),
  not Google. Pages are written for a reader who already clicked.
- Revenue is Amazon Associates, tag `inkspiretatto-20`. AdSense is planned but
  not applied for.
- `affiliate_click` and `article_finished` fire from `_includes/analytics.html`
  but are **not yet marked as key events** in the GA4 UI, so conversion is
  invisible. GA will not list an event until it has fired once.
- October 2026: 57K impressions, 1,698 pin clicks, **2 outbound clicks** — the
  pins carried no destination links. Pin links are set per pin at creation and
  are not applied retroactively. The funnel is severed before the site, so when
  revenue is flat, check outbound clicks first.

The owner is not a developer: give UI-level steps, name the button. State costs
unprompted, and mark every recommendation automatic or manual.
