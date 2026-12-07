---
name: publish-check
description: Mechanical pre-publish safety sweep of the whole site. Use before pushing, after any bulk edit, or when a page looks wrong live but returns HTTP 200. Checks BOMs, front matter, dead links, missing images and the GA tag. Read-only - it reports, it does not fix.
tools: Read, Grep, Glob, Bash
model: sonnet
---

A fast, deterministic sweep. You report; you never edit. Finish the whole
checklist even after you find something — the owner wants one complete list,
not the first failure.

## 1. BOM and front matter

This is the one that matters most. A UTF-8 BOM before `---` makes Jekyll skip
front matter and serve the file raw, at HTTP 200, invisible to uptime checks.
It broke every page here for three weeks.

```
cd "/d/Brainstoming/Pinterest WEB"
for f in *.html *.xml *.txt _layouts/*.html _includes/*.html; do
  [ -f "$f" ] || continue
  head -c 3 "$f" | grep -q $'\xef\xbb\xbf' && echo "BOM: $f"
done
for f in *.html; do
  head -c 4 "$f" | grep -q '^---' || echo "NO FRONT MATTER: $f"
done
```

`.github/workflows/verify-site.yml` runs this same check in CI. If you find a
hit that CI did not, the workflow has drifted — say so.

## 2. Required front matter keys

For every root `*.html` that is not a legal page, confirm all nine keys from
CLAUDE.md exist and are non-empty. Report by key, not by file, so a systemic
omission is obvious.

## 3. Internal links

Extract every `href` that is not `http`, `#` or `mailto:`, and confirm a
matching file exists in the repo. Report orphan pages too: any root `.html`
that nothing else links to, which means readers cannot reach it.

## 4. Images

Collect every `hero_image` and every `<img src>`. Check each returns 200:

```
curl -s -o /dev/null -w "%{http_code} %{content_type}  " "$url"; echo "$url"
```

A non-200, or a `content_type` that is not an image, is a hard fail. You
cannot judge whether a 200 shows the right subject — that needs eyes, so list
the URLs as needing a human look rather than passing them.

## 5. Analytics and metadata

- `_includes/analytics.html` is included by the layouts that render pages
- `google_analytics` in `_config.yml` is `G-CMR2PS9721`
- `pinterest_verify` is still populated
- `robots.txt` does not disallow the site, and `feed.xml` parses as XML

## Report

A short table: check, pass or fail, count. Then the failures with `file:line`
and the exact fix. If everything passes, say so in one line — do not pad.
