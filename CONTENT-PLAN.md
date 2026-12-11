# Content plan

Owned by the `content-strategist` agent. Excluded from the Jekyll build.

**Read this caveat first.** There is no keyword tool in this project and no
analytics API connected, so nothing below rests on a search volume, a
difficulty score or a traffic estimate. Where something is a judgement, it says
so. Run `search-performance` against a Search Console export before treating
any of it as settled.

---

## The next three actions

1. **Get a Search Console export.** Everything here is judgement until then,
   and the indexed page count alone could change the order completely — a page
   Google has not indexed cannot rank, however well it is written.
2. **Rewrite `tattoo-trends-2025.html`.** 657 words, the thinnest guide on the
   site, and its title advertises a year that is now two years stale. It is
   the clearest loss on the site regardless of what any export says.
3. **Fix the 34 ALL CAPS headings across 6 guides.** Against the house rule,
   visible to every reader, and cheap. `publish_gate.py` lists every one.

## Queue

| # | Action | Reason | Evidence |
|---|---|---|---|
| 1 | Rewrite `tattoo-trends-2025.html` | thinnest page, stale year in the title | measured: 657 words |
| 2 | Sentence-case 34 headings in 6 guides | breaks the house rule, cheap to fix | measured: gate warnings |
| 3 | Resolve `small-tattoo-ideas` vs `matching-tattoos` | both target "small tattoo ideas for couples" and split their own signal | judgement from reading both |
| 4 | Expand the guides between 650 and 1,300 words | most of the site is too thin to compete | measured: gate warnings |
| 5 | A third transaction-adjacent guide | `tattoo-cost-guide` and `aftercare-guide` are rebuilt; a third would give them somewhere to link | judgement, and deliberately held |

## Ruled out

- **More pages before the existing ones work.** 16 guides with no proven
  traffic. Improving three properly beats adding a fourth. Revisit only once
  an export shows a page ranking.
- **Pinterest-driven topics.** ~50K monthly impressions produced 2 outbound
  clicks in October 2026. Measured, not assumed.
- **Broad inspiration terms** ("tattoo ideas", "tattoo designs"). A site with
  no backlinks does not take a head term; this is judgement, but a confident
  one.

## What would change this plan

- **The indexed page count.** If most guides are not indexed, indexing is the
  only problem worth working on and every rewrite below is premature.
- **Any query the site already gets impressions for.** That beats everything
  here, because it is evidence of what Google thinks this site is about. A
  buying-intent query sitting at position 20–40 is the best rewrite candidate
  the site can have.
- **`tattoo-cost-guide.html` showing impressions.** It was rebuilt for search
  in December 2026. If it moves, rewriting is the proven lever and items 1 and
  4 should be worked straight down. If it does nothing after a fair trial,
  the problem is distribution, not content, and `monetisation` should be asked
  for a different channel.

---

## Brief: none open

No brief is open. `article-writer` should ask for one rather than choosing a
topic, unless the owner says to proceed anyway.
