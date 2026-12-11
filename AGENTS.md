# How Inkspire's agents work

Seven agents, one deterministic gate, and one rule: **no agent publishes
anything.** A human merges. This file says who does what, what they hand each
other, and what to do when a stage fails.

It is excluded from the Jekyll build, so it never reaches a reader.

---

## The one thing to know

```
python .github/scripts/publish_gate.py
```

That is the gate. It is a single Python file, deterministic, offline, and
needs no API key. Every agent runs it; CI runs it; the weekly content job runs
it before it commits anything. An agent can *claim* its work is fine — the
gate is the part you can reproduce yourself.

**ERROR blocks publication. WARN is reported and does not.**

| Blocks (ERROR) | Reported (WARN) |
|---|---|
| UTF-8 BOM, null bytes, invalid UTF-8 | body under 600 words |
| missing or empty required front matter key | description outside 120–160 chars |
| no parseable front matter | description restating the title |
| internal link to a page that does not exist | `read_time` off by more than 3 min |
| unfinished markers (`TODO`, `Lorem ipsum`, `NEEDS IMAGE`…) | American spellings in prose |
| affiliate link with no reachable disclosure | ALL CAPS headings (site-wide sweep) |
| wrong affiliate tag | orphan pages |
| `<h1>` in a body, or leaked Markdown | |
| ALL CAPS headings (on a page handed to it directly) | |
| article opening by restating its own title | |
| unbalanced or unclosed Liquid | |
| `hero_image` that is not an absolute URL | |
| `_config.yml` losing the GA4 ID, or a missing legal page | |

Severity depends on how it is called. Handed specific files — a new or edited
page — house-style faults block. Sweeping the whole site, they only warn, so
years of legacy debt cannot wedge CI shut.

Exit codes: `0` no errors, `1` errors found, `2` the gate itself crashed. **A
`2` is a failure of the gate, not a pass for the site.**

### The gate is tested

```
python .github/scripts/test_publish_gate.py
```

Twenty cases in a throwaway directory: nineteen deliberately broken pages that
must be blocked, one valid page that must pass. CI runs this *before* it runs
the gate, so a change that quietly makes the gate permissive fails there
instead of reaching the site. If these tests fail, **every "gate passed"
verdict is worthless until they pass again.**

### What the gate cannot do

Stated plainly, because treating these as covered is how this site broke
before:

- **It never touches the network.** It cannot tell you a hero image still
  shows a tattoo. Six images on this site silently became photographs of
  something else while returning HTTP 200 — one was a plate of fish and chips.
  Only a human or an agent that fetches and *looks* can confirm that.
- **It does not build the site.** There is no Ruby here. Its Liquid check
  counts tag balance, which catches an unclosed `{% for %}` and proves nothing
  about whether a page renders. A Jekyll build is the only proof of that.
- **It cannot judge whether writing is true, useful or padded.**

---

## The seven agents

| Agent | Stage it owns | Model | Can edit files? |
|---|---|---|---|
| `search-performance` | post-publication evidence | sonnet | no |
| `content-strategist` | research and planning | opus | plan only |
| `article-writer` | drafting | opus | the new page |
| `post-reviewer` | editorial review | opus | prose fixes |
| `seo-auditor` | search-intent and linking review | sonnet | no |
| `monetisation` | revenue and distribution | opus | yes, with the gate |
| `publish-check` | technical sweep | sonnet | no |

Nothing in that table says "approve". No agent approves, merges, pushes to
`main`, or applies to a programme with money attached.

---

## The loop

```
  search-performance ──► content-strategist ──► article-writer
   (CSV export)          (CONTENT-PLAN.md)      (one .html + gate pass)
         ▲                                              │
         │                                              ▼
         │                 ┌──────────────────── post-reviewer
         │                 │                     (merge verdict)
         │                 ▼
         └──────── YOU MERGE THE PULL REQUEST
                          │
                 seo-auditor · monetisation · publish-check
                   (run against what is live, any time)
```

### Handoffs, precisely

**1. `search-performance` → `content-strategist`**
- **In:** a Search Console or GA4 CSV the owner downloaded by hand. There is
  no API connected, and the agent will tell you which button to click.
- **Out:** indexed page count, queries the site already appears for, pages
  getting impressions but no clicks — each tied to a row in the export.
- **Fails when:** no export exists. Then its whole output is the download
  instructions, which is a complete answer, not a failure to work around.

**2. `content-strategist` → `article-writer`**
- **In:** the above, plus the existing 16 guides and the bot's topic pool.
- **Out:** `CONTENT-PLAN.md` — a ranked queue and one brief, naming the query,
  the questions to answer, the internal links, the affiliate fit and the
  competing page.
- **Fails when:** an existing page already half-covers the topic. The correct
  output is then "rewrite that page", not a brief.

**3. `article-writer` → `post-reviewer`**
- **In:** one brief. **With no brief it asks for one** rather than choosing its
  own topic, because choosing the work and judging whether it was worth doing
  used to be the same agent's job.
- **Out:** one `.html` file that exits `0` from the gate, plus an explicit yes
  or no on whether it viewed the hero image with its own eyes.
- **Fails when:** the gate reports an ERROR, or the image could not be viewed.
  It writes the literal `NEEDS IMAGE - not yet viewed` placeholder, which the
  gate blocks by design, so an unverified image cannot reach a reader by
  accident.

**4. `post-reviewer` → you**
- **In:** an open pull request, or a `bot/weekly-*` branch.
- **Out:** one of three verdicts — **merge**, **merge after these fixes**, or
  **do not merge** — then findings worst-first, then what it could not verify.
- **Fails when:** no bot pull request is open. It stops and says so rather
  than re-reviewing last week's article, which costs usage for nothing.

Only the gate is re-run after an agent edits a file. **An agent's own opinion
of its own work is never the check** — that is why the gate is a separate,
tested script and not a section in an agent's instructions.

---

## The weekly job

`.github/workflows/auto-content.yml`, Monday 08:00 UTC, plus manual runs from
the Actions tab.

It used to run the generator and `git push` straight to `main`: whatever Gemini
produced was public before any check ran. It now does this:

1. generate the article
2. list the changed `.html` files
3. **run the gate on them** — a failure stops everything here
4. push a `bot/weekly-<date>` branch
5. open a pull request from `.github/weekly-pr-body.md`

**It never pushes to `main`.** Nothing is live until you merge.

Two things about this that are true and easy to get wrong:

- **GitHub's cron queue runs late.** The 08:00 cron has produced commits
  anywhere from 14:46 to 21:11 UTC. Never schedule anything downstream that
  assumes a morning finish. The weekly review is set for Tuesday 06:00 UTC for
  exactly this reason.
- **CI does not run on the bot's pull request.** GitHub does not trigger
  workflows for a push or PR made with `GITHUB_TOKEN`. The gate step inside
  the content workflow is the check that ran. To get `verify-site.yml` on the
  PR too, push any commit to the branch yourself.

### If the gate rejects the draft

The job fails and uploads the rejected file as a workflow artifact called
`rejected-draft`, kept 14 days. The work is not lost.

1. Actions tab → the failed run → read the gate output. It names the file, the
   line, and the fix.
2. Download `rejected-draft` from the same page.
3. Fix it locally, then `python .github/scripts/publish_gate.py <file>` until
   it exits 0.
4. Commit it on a branch and open a pull request yourself.

Do not disable the gate step to get the article out. A rejected draft is the
gate doing its job.

---

## Recovery

| Symptom | What it means | What to do |
|---|---|---|
| A page is live but shows `---` and raw text at the top | UTF-8 BOM. Jekyll skipped the front matter and served the file raw, at HTTP 200, so nothing alerted. | `python .github/scripts/publish_gate.py` names the file. Rewrite it with a Bash heredoc or the Write tool, **never PowerShell** — `Out-File` and `Set-Content` add the BOM. |
| The weekly job failed | Usually the gate. Occasionally the Gemini API. | Read the run log. Gate failure → the recovery above. API failure → re-run the job; the generator retries three times already. |
| The weekly job did nothing | Every pool topic is already published. | Add topics to `TOPIC_POOL` in `generate_post.py`, each with a hero image someone has actually looked at. |
| An article went out with the wrong photograph | A stock photo ID was reassigned. | Find a replacement, **view it**, and update `hero_image` and `hero_alt` together. |
| CI fails on `main` after a merge | The gate found a site-wide error. | Run the gate locally; it prints the fix. |
| The gate's own tests fail | Someone weakened the gate. | Treat every recent "gate passed" as unproven. `git log .github/scripts/publish_gate.py` and revert. |
| An agent says it verified something | Check whether it *could*. | Images need network access; the cloud environment may not allow `images.unsplash.com`, `images.pexels.com` or `live.staticflickr.com`. An agent that could not fetch must say "not verified", not infer from a 200. |

---

## Prerequisites

**Already working:** GitHub Pages hosting, `GEMINI_API_KEY` as a repository
secret, GA4 `G-CMR2PS9721`, Search Console verified for
`https://athilaravindu.github.io/InkSpire/`, Amazon Associates tag
`inkspiretatto-20`.

**Needed before some stages work properly:**

- **A Search Console CSV export.** `search-performance` cannot fetch one — no
  analytics API is connected, and connecting one would mean a Google Cloud
  project that does not exist. Until an export is provided, the whole
  evidence-driven half of the loop is running on judgement.
- **Image domains allowed in the cloud environment**, or the scheduled reviewer
  cannot see hero images — the single check that has caught the most real
  damage.
- **Ruby and Bundler locally**, for `bundle exec jekyll serve`. Nothing here
  can build the site, so no agent can honestly tell you a page renders.

**Deliberately not used:** any paid keyword tool, any analytics API, any
server or database. This site runs on free tiers only, and no agent may
recommend otherwise without naming the price in the same breath.
