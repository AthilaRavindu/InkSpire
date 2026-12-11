"""Negative tests for publish_gate.py.

Nineteen of these are pages that MUST be blocked; the last one MUST pass. A
gate that passes everything is worse than no gate, because it manufactures
false confidence, so this file is the proof that the gate actually refuses.

Each case runs in a throwaway directory holding only _config.yml, _layouts/
and the fixture page, so nothing here can touch the real site.

Run from the repo root:

    python .github/scripts/test_publish_gate.py
"""

import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.getcwd()
GATE = os.path.join(REPO, ".github", "scripts", "publish_gate.py")

GOOD_FM = '''---
layout: article
title: "Blackwork Tattoos: What To Know Before You Book"
description: "A plain guide to blackwork tattooing: what the style suits, how sessions are paced, what it costs, and how to keep solid black sharp."
article_tag: "Style Guide"
read_time: "5 min"
category: "Featured Guide"
hero_image: "https://images.unsplash.com/photo-1234?auto=format&fit=crop&w=1400&q=80"
hero_alt: "a tattooist working on a solid black forearm piece"
date: 2026-12-11
updated: "2026-12-11"
---
'''

BODY_FILLER = ("<p>You have decided on something solid and graphic, and now you "
               "want to know what that actually commits you to. </p>\n") * 40

GOOD_BODY = ('<p>You have decided on something solid and graphic, and now you want '
             'to know what that actually commits you to.</p>\n'
             '<h2>What the style suits</h2>\n' + BODY_FILLER +
             '<h2>Keeping it sharp</h2>\n' + BODY_FILLER)

CASES = []


def case(name, must_block, expect, front=GOOD_FM, body=GOOD_BODY, encoding="utf-8",
         bom=False, extra_files=None):
    CASES.append((name, must_block, expect, front, body, encoding, bom, extra_files or {}))


# ---- cases that MUST be blocked -----------------------------------------
case("utf-8 BOM before the front matter", True, "UTF-8 BOM", bom=True)

case("no front matter at all", True, "no parseable front matter",
     front="<p>Just a page.</p>\n", body="")

case("required key missing (hero_alt)", True, "missing a value for 'hero_alt'",
     front=GOOD_FM.replace('hero_alt: "a tattooist working on a solid black forearm piece"\n', ""))

case("required key present but empty (description)", True, "missing a value for 'description'",
     front=GOOD_FM.replace(
         'description: "A plain guide to blackwork tattooing: what the style suits, how sessions are paced, what it costs, and how to keep solid black sharp."',
         'description: ""'))

case("internal link to a page that does not exist", True, "does not exist in the repo",
     body=GOOD_BODY + '<p>See our <a href="no-such-page.html">other guide</a>.</p>')

case("unresolved placeholder left in the body", True, "unfinished-draft marker",
     body=GOOD_BODY + "<p>TODO: add the pricing table here.</p>")

case("lorem ipsum left in the body", True, "unfinished-draft marker",
     body=GOOD_BODY + "<p>Lorem ipsum dolor sit amet.</p>")

case("affiliate link with no disclosure reachable", True, "affiliate-disclosure.html",
     front=GOOD_FM.replace("layout: article", "layout: bare"),
     body=GOOD_BODY + '<p><a href="https://www.amazon.com/s?k=tattoo+balm&tag=inkspiretatto-20">balm</a></p>')

case("wrong affiliate tracking tag", True, "not inkspiretatto-20",
     body=GOOD_BODY + '<p><a href="https://www.amazon.com/s?k=balm&tag=someoneelse-21">balm</a></p>')

case("h1 in the body", True, "contains an <h1>",
     body="<h1>Blackwork</h1>" + GOOD_BODY)

case("markdown heading leaked into html", True, "Markdown heading",
     body=GOOD_BODY + "\n## What it costs\n")

case("markdown bold leaked into html", True, "Markdown bold",
     body=GOOD_BODY + "<p>This is **important** to know.</p>")

case("markdown link leaked into html", True, "Markdown link",
     body=GOOD_BODY + "<p>Read [our cost guide](tattoo-cost-guide.html).</p>")

case("all caps heading", True, "ALL CAPS",
     body=GOOD_BODY + "<h2>WHAT IT COSTS TO BOOK</h2>")

case("article opens by restating its own title", True, "restating its own title",
     body='<p>Blackwork tattoos: what to know before you book, explained.</p>' + BODY_FILLER)

case("unclosed liquid for block", True, "never closes it",
     body=GOOD_BODY + "{% for page in site.pages %}<p>{{ page.title }}</p>")

case("mismatched liquid block", True, "the open block is",
     body=GOOD_BODY + "{% if page.title %}<p>x</p>{% endfor %}")

case("unbalanced liquid output tag", True, "output tag is unbalanced",
     body=GOOD_BODY + "<p>{{ page.title </p>")

case("hero_image is not an absolute url", True, "not an absolute URL",
     front=GOOD_FM.replace('hero_image: "https://images.unsplash.com/photo-1234?auto=format&fit=crop&w=1400&q=80"',
                           'hero_image: "images/hero.jpg"'))

# ---- the case that MUST pass --------------------------------------------
case("a valid article", False, "GATE PASSED")


def run():
    passed, failed = 0, 0
    for (name, must_block, expect, front, body, encoding, bom, extra) in CASES:
        sandbox = tempfile.mkdtemp(prefix="gate-test-")
        try:
            # The gate reads _config.yml for baseurl and _layouts/ for the
            # inherited disclosure link, so the sandbox needs both.
            shutil.copy(os.path.join(REPO, "_config.yml"), sandbox)
            os.makedirs(os.path.join(sandbox, "_layouts"))
            shutil.copy(os.path.join(REPO, "_layouts", "article.html"),
                        os.path.join(sandbox, "_layouts"))
            for extra_name, extra_body in extra.items():
                with open(os.path.join(sandbox, extra_name), "w", encoding="utf-8") as handle:
                    handle.write(extra_body)

            page = os.path.join(sandbox, "test-page.html")
            raw = (front + "\n" + body).encode(encoding)
            if bom:
                raw = b"\xef\xbb\xbf" + raw
            with open(page, "wb") as handle:
                handle.write(raw)

            result = subprocess.run(
                [sys.executable, "-I", GATE, "test-page.html"],
                cwd=sandbox, capture_output=True, text=True, encoding="utf-8",
                errors="replace",
            )
            out = (result.stdout or "") + (result.stderr or "")

            blocked = result.returncode == 1
            correct = (blocked == must_block) and (expect in out)

            if correct:
                passed += 1
                verdict = "BLOCKED" if blocked else "allowed"
                print("  PASS  %-46s -> %s" % (name, verdict))
            else:
                failed += 1
                print("  FAIL  %-46s -> exit %s, expected %s" % (
                    name, result.returncode, "block" if must_block else "pass"))
                print("        looked for %r in output" % expect)
                for line in out.strip().splitlines()[:12]:
                    print("        | " + line)
        finally:
            shutil.rmtree(sandbox, ignore_errors=True)

    print()
    print("%d passed, %d failed, %d cases" % (passed, failed, len(CASES)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run())
