"""Simulate the steps auto-content.yml runs, in a throwaway clone.

Proves three things the spec asks for:
  1. an invalid generated article stops the pipeline before any commit
  2. a valid one passes and would reach the PR step
  3. neither path commits to the base branch

It clones the repo into a temporary directory, so it only ever sees
committed work and can never touch the real checkout. Because it clones,
it is slower than the other tests and is not wired into CI - run it by
hand after changing the gate or the weekly workflow.

This replays the workflow's shell logic locally. It does not run GitHub
Actions, so it proves the logic, not the runner.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO = os.getcwd()
# Simulate against whatever branch is checked out, not a hardcoded one.
BASE = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"],
                      capture_output=True, text=True).stdout.strip()

BAD_ARTICLE = '''---
layout: article
title: "Sternum Tattoos: What To Know Before You Book"
description: "A guide to sternum tattooing covering placement, pain, healing and cost, so you know what you are committing to before the needle starts."
article_tag: "Style Guide"
read_time: "6 min"
category: "Featured Guide"
hero_image: "https://images.unsplash.com/photo-9999?auto=format&fit=crop&w=1400&h=600&q=80"
hero_alt: ""
date: 2026-12-11
updated: "2026-12-11"
---

<p>You are weighing up a piece that sits right over the breastbone.</p>
<h2>WHAT IT ACTUALLY FEELS LIKE</h2>
<p>TODO: add the pain scale section.</p>
<p>See our <a href="sternum-pain-chart.html">pain chart</a>.</p>
'''

GOOD_BODY = ("<p>The sternum is thin skin straight over bone, and that changes "
             "both the pain and the healing in ways the placement guides tend "
             "to skip over entirely. </p>\n") * 30

GOOD_ARTICLE = '''---
layout: article
title: "Sternum Tattoos: What To Know Before You Book"
description: "A guide to sternum tattooing covering placement, pain, healing and cost, so you know what you are committing to before the needle starts."
article_tag: "Style Guide"
read_time: "4 min"
category: "Featured Guide"
hero_image: "https://images.unsplash.com/photo-9999?auto=format&fit=crop&w=1400&h=600&q=80"
hero_alt: "a fine line sternum tattoo healing on pale skin"
date: 2026-12-11
updated: "2026-12-11"
---

<p>You are weighing up a piece that sits right over the breastbone, and you
want to know what that commits you to.</p>
<h2>What it actually feels like</h2>
''' + GOOD_BODY + '''<h2>Healing over bone</h2>
''' + GOOD_BODY + '''<p>Our <a href="aftercare-guide.html">aftercare guide</a> covers the first
fortnight in detail.</p>
'''


def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", shell=isinstance(cmd, str))


def changed_html(clone):
    """The workflow's 'List what the generator changed' step."""
    out = run(["git", "status", "--porcelain", "--", "*.html"], clone).stdout
    return sorted(line.split()[-1] for line in out.strip().splitlines() if line.strip())


def scenario(label, article, expect_block):
    clone = tempfile.mkdtemp(prefix="sim-")
    try:
        r = run(["git", "clone", "--quiet", "--no-hardlinks", REPO, clone], os.getcwd())
        if r.returncode != 0:
            print("  clone failed:", r.stderr.strip()[:200])
            return False
        run(["git", "checkout", "--quiet", BASE], clone)

        head_before = run(["git", "rev-parse", "HEAD"], clone).stdout.strip()

        # stand in for the generator writing its article
        with open(os.path.join(clone, "sternum-tattoo-guide.html"), "w",
                  encoding="utf-8", newline="") as handle:
            handle.write(article)

        files = changed_html(clone)
        print(f"  step 'list changed': {files}")
        if not files:
            print("  FAIL no changed files detected")
            return False

        gate = run([sys.executable, "-I", ".github/scripts/publish_gate.py"] + files, clone)
        blocked = gate.returncode == 1
        print(f"  step 'publish gate': exit {gate.returncode} "
              f"({'BLOCKED' if blocked else 'passed'})")

        # Exit 2 is the gate crashing. It is a failure of the gate, never a
        # pass for the site, and an earlier run of this file quietly scored it
        # as "passed" while the clone had no gate script at all.
        if gate.returncode not in (0, 1):
            print("  FAIL the gate crashed (exit 2) - this is not a pass")
            for line in ((gate.stdout or "") + (gate.stderr or "")).strip().splitlines()[:10]:
                print("        | " + line)
            return False

        if blocked != expect_block:
            print(f"  FAIL expected {'block' if expect_block else 'pass'}")
            for line in gate.stdout.strip().splitlines()[:25]:
                print("        | " + line)
            return False

        if blocked:
            # The workflow's remaining steps are guarded by the gate step
            # failing, so the commit and push never run.
            errs = re.findall(r"^  ERROR (\S+)\n\s+(.+)$", gate.stdout, re.MULTILINE)
            print(f"  gate reported {len(errs)} errors; commit and push steps skipped")
            for where, why in errs:
                print(f"        - {where}  {why}")
        else:
            branch = "bot/weekly-2026-12-11"
            run(["git", "checkout", "-b", branch], clone)
            run(["git", "-c", "user.name=Inkspire Bot",
                 "-c", "user.email=buildsenseit@gmail.com",
                 "commit", "-q", "-m", "Auto: weekly content 2026-12-11",
                 "--"] + files, clone)
            run(["git", "add", "--"] + files, clone)
            run(["git", "-c", "user.name=Inkspire Bot",
                 "-c", "user.email=buildsenseit@gmail.com",
                 "commit", "-q", "-m", "Auto: weekly content 2026-12-11"], clone)
            on = run(["git", "rev-parse", "--abbrev-ref", "HEAD"], clone).stdout.strip()
            print(f"  step 'open PR': committed on branch {on!r}")
            if on != branch:
                print("  FAIL commit did not land on the bot branch")
                return False

        # the decisive assertion either way
        main_now = run(["git", "rev-parse", BASE], clone).stdout.strip()
        if main_now != head_before:
            print("  FAIL the base branch moved - something published")
            return False
        print("  base branch unchanged: nothing published")
        return True
    finally:
        shutil.rmtree(clone, ignore_errors=True)


print("SCENARIO 1 - generator produces an invalid article (expect: blocked)")
one = scenario("bad", BAD_ARTICLE, expect_block=True)
print("  =>", "PASS" if one else "FAIL")
print()
print("SCENARIO 2 - generator produces a valid article (expect: PR branch)")
two = scenario("good", GOOD_ARTICLE, expect_block=False)
print("  =>", "PASS" if two else "FAIL")
print()
print("RESULT:", "both scenarios behaved correctly" if one and two else "FAILURE")
sys.exit(0 if (one and two) else 1)
