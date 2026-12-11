Written by `.github/scripts/generate_post.py` and **not reviewed by a human yet.**

`publish_gate.py` passed on the changed files, so the mechanical checks are
clean: no BOM, front matter complete, internal links resolve, no unfinished
placeholders, affiliate disclosure reachable, Liquid balanced.

The gate cannot check the two things that have actually gone wrong on this
site before. Please check them by hand:

- [ ] **Open the hero image and look at it.** Stock photo IDs get reassigned.
      A URL that returns HTTP 200 can be a photograph of something else
      entirely, and `hero_alt` has to describe what is really in the frame.
      One article went out illustrated with a plate of fish and chips.
- [ ] **Read the article.** The gate does not know whether a claim about
      healing, ink safety, pricing or legality is true, or whether the piece
      restates one point three times to reach a word count.

For a thorough pass, run the `post-reviewer` agent against this branch.

Note that CI does not run on this pull request: GitHub does not trigger
workflows for a PR opened with `GITHUB_TOKEN`. The gate step inside the
content workflow is the check that ran. Push any commit to this branch to
get `verify-site.yml` running too.

Nothing here is live until this pull request is merged.
