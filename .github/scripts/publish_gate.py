#!/usr/bin/env python3
"""The single technical gate for Inkspire. Nothing publishes past a failure here.

This exists because the checks used to be written twice: once inlined in
verify-site.yml and once as shell in .claude/agents/publish-check.md. Two
implementations of one rule drift, and the agent file even told the agent to
report the drift it was causing. There is now one implementation. CI runs it,
the weekly content workflow runs it before it commits anything, and the
publish-check agent runs this file rather than its own version of it.

Deterministic and offline by design: no network, no API keys, no Ruby. An
agent can claim a check passed; this prints a verdict anyone can reproduce by
running the file.

    python .github/scripts/publish_gate.py                 # whole site
    python .github/scripts/publish_gate.py a.html b.html   # just these pages

ERROR blocks publication. WARN is reported and does not block: that split
follows the owner's rule that a page may be mediocre but must not be broken.

Exit codes: 0 = no errors, 1 = at least one error, 2 = the gate itself broke.
"""

import glob
import os
import re
import sys

REQUIRED_KEYS = [
    "layout", "title", "description", "article_tag",
    "read_time", "category", "hero_image", "hero_alt", "date", "updated",
]

# Text that means a draft was never finished. Checked against article bodies.
PLACEHOLDERS = [
    "TODO", "TKTK", "TBD", "FIXME", "XXX",
    "Lorem ipsum", "lorem ipsum",
    "NEEDS IMAGE", "[text]", "[insert", "[Insert",
    "PLACEHOLDER", "placeholder text", "coming soon",
]

# British spelling is a house rule. The exception is a search term inside an
# amazon.com affiliate URL, which has to match what a US shopper types, so
# those lines are skipped before this runs.
AMERICANISMS = [
    r"\bcolor\b(?!\s*:)", r"\bcolors\b", r"\bcolored\b", r"\bcoloring\b",
    r"\bwatercolor\b", r"\bwatercolors\b",
    r"\bgray\b", r"\bgrayscale\b",
    r"\bjewelry\b", r"\bmoisturizer\b", r"\bmoisturize\b", r"\bmoisturizing\b",
    r"\bcenter\b", r"\bfavorite\b", r"\bfavorites\b",
    r"\bpractice\b(?=\s+(?:tattoo|on))",
]

LEGAL_PAGES = {"privacy-policy.html", "terms-of-use.html", "affiliate-disclosure.html"}
AFFILIATE_TAG = "inkspiretatto-20"
DISCLOSURE_PAGE = "affiliate-disclosure.html"
GA_ID = "G-CMR2PS9721"

# Links on this site are written three ways: bare ("x.html"), through Liquid
# ("{{ site.baseurl }}/x.html"), and with the base URL hardcoded
# ("/InkSpire/x.html"). All three resolve once the site is built, so all three
# have to be normalised before a link is called broken.
def site_baseurl():
    try:
        with open("_config.yml", encoding="utf-8") as handle:
            config = handle.read()
    except OSError:
        return ""
    match = re.search(r'^baseurl:[ \t]*["\']?([^"\'\n]*)', config, re.MULTILINE)
    return match.group(1).strip().strip("/") if match else ""


BASEURL = site_baseurl()


def strip_baseurl(target):
    if BASEURL and (target == BASEURL or target.startswith(BASEURL + "/")):
        return target[len(BASEURL):].lstrip("/")
    return target


# ALL CAPS headings and the like are house style, not safety. They block a page
# the gate was handed directly (a new or edited page) and are only reported in a
# whole-site sweep, so years of legacy debt cannot wedge CI shut.
STYLE_IS_FATAL = False


def style(path, line, message, fix):
    (err if STYLE_IS_FATAL else warn)(path, line, message, fix)

errors = []
warnings = []


def err(path, line, message, fix):
    errors.append((path, line, message, fix))


def warn(path, line, message, fix):
    warnings.append((path, line, message, fix))


def split_front_matter(text):
    """Return (front_matter_dict, body, body_start_line) or (None, text, 1)."""
    if not text.startswith("---"):
        return None, text, 1
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n?", text, re.DOTALL)
    if not match:
        return None, text, 1
    raw = match.group(1)
    data = {}
    for raw_line in raw.split("\n"):
        kv = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$", raw_line)
        if kv:
            value = kv.group(2).strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            data[kv.group(1)] = value
    body_start = text[:match.end()].count("\n") + 1
    return data, text[match.end():], body_start


def strip_tags(html):
    html = re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    return re.sub(r"<[^>]+>", " ", html)


def line_of(text, index):
    return text.count("\n", 0, index) + 1


# --------------------------------------------------------------------------
# 1. Encoding. A UTF-8 BOM before "---" makes Jekyll skip the front matter and
#    serve the file raw, at HTTP 200, so nothing downstream notices.
# --------------------------------------------------------------------------
def check_encoding(path):
    with open(path, "rb") as handle:
        raw = handle.read()

    if raw.startswith(b"\xef\xbb\xbf"):
        err(path, 1, "starts with a UTF-8 BOM, so Jekyll will serve it as raw text at HTTP 200",
            "rewrite the file with a Bash heredoc or the Write tool, never PowerShell "
            "(Out-File and Set-Content add the BOM)")
        return None

    if b"\x00" in raw:
        err(path, 1, "contains a null byte, so it is not the UTF-8 text Jekyll expects",
            "restore the file from git and re-apply the change")
        return None

    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        err(path, 1, f"is not valid UTF-8 ({exc.reason} at byte {exc.start})",
            "re-save as UTF-8 without a BOM")
        return None


# --------------------------------------------------------------------------
# 2. Front matter. Missing or malformed metadata blocks publication.
# --------------------------------------------------------------------------
def check_front_matter(path, text, known_pages):
    front, body, body_start = split_front_matter(text)

    if front is None:
        err(path, 1, "has no parseable front matter, so Jekyll will not give it a layout",
            'start the file with a "---" line, the key: value pairs, and a closing "---"')
        return None, body

    if front.get("layout") != "article":
        return front, body

    for key in REQUIRED_KEYS:
        if not front.get(key):
            err(path, 1, f"front matter is missing a value for '{key}'",
                f"add {key} to the front matter; see the template in CLAUDE.md")

    title = front.get("title", "")
    description = front.get("description", "")

    if len(title) > 60:
        warn(path, 1, f"title is {len(title)} characters, so Google will truncate it in results",
             "cut it to 60 or fewer, leading with the phrase a person would search")

    if description:
        if not 120 <= len(description) <= 160:
            warn(path, 1, f"description is {len(description)} characters, outside the 120-160 that renders in full",
                 "rewrite it to 120-160 characters")
        if title and description.lower().startswith(title.lower()[:30]):
            warn(path, 1, "description opens by repeating the title, which wastes the snippet",
                 "say what the reader gets instead of restating the headline")

    hero = front.get("hero_image", "")
    if hero and not hero.startswith("http"):
        err(path, 1, "hero_image is not an absolute URL",
            "use the full https:// URL of an image you have actually viewed")

    return front, body


# --------------------------------------------------------------------------
# 3. Body structure. These are the generator's known failure modes.
# --------------------------------------------------------------------------
def check_body(path, front, body):
    if not front or front.get("layout") != "article":
        return

    for match in re.finditer(r"<h1\b", body, re.IGNORECASE):
        err(path, line_of(body, match.start()), "body contains an <h1>, but the layout already renders one from 'title'",
            "change it to <h2> so the page has exactly one top-level heading")

    for match in re.finditer(r"^\s*(#{2,6})\s", body, re.MULTILINE):
        err(path, line_of(body, match.start()), "body contains a Markdown heading, which Jekyll will not convert inside an .html page",
            "write it as <h2>...</h2>")

    for match in re.finditer(r"\*\*[^*\n]+\*\*", body):
        err(path, line_of(body, match.start()), "body contains Markdown bold, which renders as literal asterisks",
            "use <strong>...</strong>")

    for match in re.finditer(r"\[[^\]\n]+\]\([^)\n]+\)", body):
        err(path, line_of(body, match.start()), "body contains a Markdown link, which renders as literal brackets",
            "use <a href=\"...\">...</a>")

    for match in re.finditer(r"<h([2-6])[^>]*>(.*?)</h\1>", body, re.DOTALL | re.IGNORECASE):
        heading = strip_tags(match.group(2)).strip()
        letters = [c for c in heading if c.isalpha()]
        if len(letters) >= 8 and all(c.isupper() for c in letters):
            style(path, line_of(body, match.start()), f"heading is in ALL CAPS: {heading[:50]!r}",
                  "use sentence case")

    for token in PLACEHOLDERS:
        index = body.find(token)
        if index != -1:
            err(path, line_of(body, index), f"body still contains the unfinished-draft marker {token!r}",
                "finish the passage or remove it; this must not reach a reader")

    title = (front.get("title") or "").strip().rstrip("?.!")
    first = re.search(r"<p>(.*?)</p>", body, re.DOTALL)
    if title and first:
        opening = re.sub(r"\s+", " ", strip_tags(first.group(1))).strip()
        if opening.lower().startswith(title.lower()[:40]):
            err(path, line_of(body, first.start()), "article opens by restating its own title, the bug fixed in aa92794",
                "open on the reader's situation instead")

    prose = body
    prose = re.sub(r"<a\b[^>]*amazon\.com[^>]*>", " ", prose, flags=re.IGNORECASE)
    prose = re.sub(r"https?://\S+", " ", prose)
    prose = strip_tags(prose)
    for pattern in AMERICANISMS:
        match = re.search(pattern, prose, re.IGNORECASE)
        if match:
            warn(path, 1, f"prose uses the American spelling {match.group(0)!r}; this site is British",
                 "use the British form (colour, grey, watercolour, jewellery, moisturiser, centre)")

    words = len(re.sub(r"\s+", " ", strip_tags(body)).strip().split())
    if words < 600:
        warn(path, 1, f"body is {words} words, too thin to compete in search",
             "expand it or merge it into a stronger page")

    read_time = front.get("read_time", "")
    stated = re.search(r"(\d+)", read_time)
    if stated and words:
        actual = max(1, round(words / 220))
        if abs(int(stated.group(1)) - actual) > 3:
            warn(path, 1, f"read_time says {stated.group(1)} min but {words} words is about {actual} min",
                 f'set read_time to "{actual} min"')


# --------------------------------------------------------------------------
# 4. Internal links must resolve to a file that exists.
# --------------------------------------------------------------------------
def check_links(path, text, known_pages):
    for match in re.finditer(r'href\s*=\s*["\']([^"\']+)["\']', text):
        href = match.group(1).strip()
        if (not href or href.startswith(("http://", "https://", "//", "#",
                                         "mailto:", "tel:", "data:", "{{", "{%"))):
            continue
        target = href.split("#", 1)[0].split("?", 1)[0]
        if not target or target.endswith("/"):
            continue
        target = re.sub(r"^\{\{\s*site\.baseurl\s*\}\}/?", "", target).lstrip("/")
        target = strip_baseurl(target)
        if "{{" in target or "{%" in target:
            continue
        if not target:
            continue
        if target not in known_pages and not os.path.exists(target):
            err(path, line_of(text, match.start()), f"links to {href!r}, which does not exist in the repo",
                "fix the filename or remove the link")


# --------------------------------------------------------------------------
# 5. Affiliate disclosure. A legal requirement, not a style preference.
# --------------------------------------------------------------------------
def check_affiliate(path, text):
    if AFFILIATE_TAG not in text:
        if re.search(r"amazon\.(com|co\.uk)/[^\"'\s]*tag=", text):
            err(path, 1, "has an Amazon affiliate link with a tracking tag that is not inkspiretatto-20",
                f"use tag={AFFILIATE_TAG}, the account's own tag")
        return

    if path == DISCLOSURE_PAGE:
        return

    # The disclosure sits in the article layout's footer, so a page inherits it
    # without an inline link. Checking only the page's own markup declared all
    # 16 guides non-compliant when every one of them is covered.
    front, _, _ = split_front_matter(text)
    layout = (front or {}).get("layout", "")
    layout_file = f"_layouts/{layout}.html" if layout else ""
    if layout_file and os.path.exists(layout_file):
        with open(layout_file, encoding="utf-8") as handle:
            if DISCLOSURE_PAGE in handle.read():
                return

    if DISCLOSURE_PAGE not in text:
        err(path, 1, f"carries an affiliate link but neither the page nor its layout links to {DISCLOSURE_PAGE}",
            f'add a link to {DISCLOSURE_PAGE}; the Amazon Operating Agreement requires the disclosure '
            "to be reachable from any page that earns commission")


# --------------------------------------------------------------------------
# 6. Liquid tag balance. Not a Jekyll build, and this file does not pretend to
#    be one. It catches the unclosed block that makes a build fail outright.
# --------------------------------------------------------------------------
PAIRED = {"if": "endif", "for": "endfor", "unless": "endunless",
          "case": "endcase", "capture": "endcapture", "raw": "endraw",
          "comment": "endcomment", "tablerow": "endtablerow"}


def check_liquid(path, text):
    stack = []
    for match in re.finditer(r"\{%-?\s*(\w+)", text):
        tag = match.group(1)
        if tag in PAIRED:
            stack.append((tag, line_of(text, match.start())))
        elif tag.startswith("end"):
            expected = tag[3:]
            if not stack:
                err(path, line_of(text, match.start()), f"has a {{% {tag} %}} with no matching {{% {expected} %}}",
                    "remove it or add the opening tag")
            elif stack[-1][0] != expected:
                open_tag, open_line = stack[-1]
                err(path, line_of(text, match.start()),
                    f"closes with {{% {tag} %}} but the open block is {{% {open_tag} %}} from line {open_line}",
                    "close the blocks in the order they were opened")
                stack.pop()
            else:
                stack.pop()

    for open_tag, open_line in stack:
        err(path, open_line, f"opens {{% {open_tag} %}} and never closes it, which fails the Jekyll build",
            f"add {{% end{open_tag} %}}")

    opens = len(re.findall(r"\{\{", text))
    closes = len(re.findall(r"\}\}", text))
    if opens != closes:
        err(path, 1, f"has {opens} '{{{{' against {closes} '}}}}', so an output tag is unbalanced",
            "close every Liquid output tag")


# --------------------------------------------------------------------------
# 7. Site-wide checks, only in full-site mode.
# --------------------------------------------------------------------------
def check_site(known_pages):
    if os.path.exists("_config.yml"):
        with open("_config.yml", encoding="utf-8") as handle:
            config = handle.read()
        if GA_ID not in config:
            err("_config.yml", 1, f"no longer sets google_analytics to {GA_ID}",
                f'restore google_analytics: "{GA_ID}" - without it the site collects nothing')

    for page in sorted(LEGAL_PAGES):
        if page not in known_pages:
            err(page, 1, "is missing, and it is a required legal page",
                "restore it from git history")

    articles = []
    for path in sorted(known_pages):
        with open(path, encoding="utf-8") as handle:
            front, _, _ = split_front_matter(handle.read())
        if front and front.get("layout") == "article":
            articles.append(path)

    linked = set()
    for path in sorted(known_pages):
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        for match in re.finditer(r'href\s*=\s*["\']([^"\']+)["\']', text):
            target = match.group(1).split("#", 1)[0].split("?", 1)[0]
            target = re.sub(r"^\{\{\s*site\.baseurl\s*\}\}/?", "", target).lstrip("/")
            target = strip_baseurl(target)
            if target and target != path:
                linked.add(target)

    # articles.html lists every page with layout: article through Liquid, so a
    # guide it covers is reachable even with no hardcoded link anywhere.
    liquid_lists_articles = False
    if "articles.html" in known_pages:
        with open("articles.html", encoding="utf-8") as handle:
            liquid_lists_articles = 'where: "layout", "article"' in handle.read()

    if not liquid_lists_articles:
        for path in articles:
            if path not in linked:
                warn(path, 1, "is an orphan: nothing in the repo links to it",
                     "link it from index.html or articles.html")

    return articles


def main(argv):
    known_pages = set(glob.glob("*.html"))

    global STYLE_IS_FATAL

    if argv:
        STYLE_IS_FATAL = True
        targets = [os.path.normpath(a).replace(os.sep, "/") for a in argv]
        missing = [t for t in targets if not os.path.exists(t)]
        if missing:
            print(f"gate: cannot check files that do not exist: {', '.join(missing)}")
            return 2
        mode = f"{len(targets)} changed file(s)"
    else:
        targets = sorted(
            glob.glob("*.html") + glob.glob("*.xml") + glob.glob("*.txt")
            + glob.glob("_layouts/*.html") + glob.glob("_includes/*.html")
        )
        mode = "whole site"

    for path in targets:
        text = check_encoding(path)
        if text is None:
            continue

        if path.endswith(".html"):
            check_liquid(path, text)
            check_links(path, text, known_pages)
            check_affiliate(path, text)

            if os.path.dirname(path) in ("_layouts", "_includes"):
                continue
            if os.path.basename(path) in LEGAL_PAGES:
                continue

            front, body = check_front_matter(path, text, known_pages)
            check_body(path, front, body)

    articles = check_site(known_pages) if not argv else None

    print(f"Inkspire publish gate - {mode}, {len(targets)} file(s) read")
    if articles is not None:
        print(f"  {len(articles)} article pages, {len(known_pages)} pages in all")
    print()

    for label, items in (("ERROR", errors), ("WARN", warnings)):
        if not items:
            continue
        print(f"{len(items)} {label}{'S' if len(items) != 1 else ''}:")
        for path, line, message, fix in items:
            print(f"  {label} {path}:{line}")
            print(f"    {message}")
            print(f"    fix: {fix}")
        print()

    if errors:
        print(f"GATE FAILED - {len(errors)} error(s) block publication. "
              "Fix them and run this file again.")
        return 1

    print("GATE PASSED - no errors."
          + (f" {len(warnings)} warning(s) above do not block publication." if warnings else ""))
    print("This gate does not build the site. A Jekyll build is still the only "
          "proof the pages render.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as exc:  # the gate failing open would be worse than noisy
        print(f"gate: crashed before finishing: {type(exc).__name__}: {exc}")
        sys.exit(2)
