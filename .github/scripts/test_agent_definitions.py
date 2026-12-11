#!/usr/bin/env python3
"""Validate every agent definition in .claude/agents/.

This exists because `post-reviewer.md` shipped with front matter that was never
valid YAML: an unquoted `description` containing `"Auto: weekly content"` parses
as a nested mapping, so Claude Code silently failed to load that agent for its
entire life. Nothing caught it, because nothing checked.

Stdlib only, offline, no API key - the same contract as publish_gate.py, so CI
needs no extra install. If PyYAML happens to be present it is used as a second
opinion, but the rules below stand on their own.

    python .github/scripts/test_agent_definitions.py

Exit 0 all definitions valid, 1 at least one is broken, 2 this script crashed.
"""

import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
AGENT_DIR = os.path.join(REPO, ".claude", "agents")
AGENTS_DOC = os.path.join(REPO, "AGENTS.md")

REQUIRED = ("name", "description", "tools", "model")
MODELS = {"opus", "sonnet", "haiku", "inherit"}
KNOWN_TOOLS = {
    "Read", "Grep", "Glob", "Write", "Edit", "MultiEdit", "Bash",
    "WebFetch", "WebSearch", "TodoWrite", "NotebookEdit", "Task",
}
# A plain YAML scalar starting with one of these means something else entirely.
BAD_FIRST = set("{[&*!|>@`%,")
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MIN_BODY = 400


def check(path):
    """Return a list of problems with one agent file. Empty list means valid."""
    errs = []
    name_expected = os.path.splitext(os.path.basename(path))[0]

    with open(path, "rb") as fh:
        raw = fh.read()

    if raw.startswith(b"\xef\xbb\xbf"):
        return ["UTF-8 BOM at byte 0 - the front matter will not parse"]
    if b"\x00" in raw:
        return ["null byte in file"]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return ["not valid UTF-8 (%s)" % exc]

    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return ["first line must be exactly '---', found %r" % (lines[0][:40] if lines else "")]

    close = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            close = i
            break
    if close is None:
        return ["front matter is never closed by a second '---'"]

    body = "\n".join(lines[close + 1:]).strip()
    if len(body) < MIN_BODY:
        errs.append("body is %d chars, under the %d minimum - an agent needs "
                    "instructions, not a stub" % (len(body), MIN_BODY))

    found = {}
    for n, line in enumerate(lines[1:close], start=2):
        if not line.strip():
            continue
        if line[0] in (" ", "\t"):
            errs.append("line %d is indented - this front matter is flat, so an "
                        "indented line means a key above it parsed as a nested "
                        "mapping: %r" % (n, line.strip()[:60]))
            continue
        if ":" not in line:
            errs.append("line %d is not 'key: value': %r" % (n, line.strip()[:60]))
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if key in found:
            errs.append("duplicate key %r" % key)
        found[key] = value

        if not value:
            errs.append("%r has an empty value" % key)
            continue

        quoted = (len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"")
        if quoted:
            inner = value[1:-1]
            if value[0] == "'" and inner.replace("''", "").count("'"):
                errs.append("%r is single-quoted but contains an unescaped "
                            "apostrophe - double it to escape" % key)
        else:
            if value[0] in BAD_FIRST:
                errs.append("%r starts with %r, which YAML reads as syntax - "
                            "quote the value" % (key, value[0]))
            if ": " in value or value.endswith(":"):
                errs.append("%r is unquoted and contains a colon followed by a "
                            "space, so YAML parses it as a nested mapping and "
                            "the agent will not load. Wrap it in single quotes. "
                            "This is the exact bug that disabled post-reviewer."
                            % key)
            if value[0] in "#" or " #" in value:
                errs.append("%r contains an unquoted '#', which starts a YAML "
                            "comment" % key)

    for key in REQUIRED:
        if key not in found:
            errs.append("missing required key %r" % key)

    def plain(key):
        v = found.get(key, "")
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
            v = v[1:-1]
            if v and found[key][0] == "'":
                v = v.replace("''", "'")
        return v.strip()

    name = plain("name")
    if name and not NAME_RE.match(name):
        errs.append("name %r must be lowercase kebab-case" % name)
    if name and name != name_expected:
        errs.append("name %r does not match the filename %r - Claude Code "
                    "invokes it by name, so these must agree"
                    % (name, name_expected))

    desc = plain("description")
    if desc:
        if "\n" in desc:
            errs.append("description must be one line")
        if len(desc) < 40:
            errs.append("description is %d chars - too thin to route on, and "
                        "the description is how the model decides to use this "
                        "agent at all" % len(desc))

    model = plain("model")
    if model and model not in MODELS:
        errs.append("model %r is not one of %s" % (model, sorted(MODELS)))

    tools = plain("tools")
    if tools:
        listed = [t.strip() for t in tools.split(",") if t.strip()]
        if not listed:
            errs.append("tools is present but lists nothing")
        for tool in listed:
            if tool not in KNOWN_TOOLS:
                errs.append("unknown tool %r - typo, or add it to KNOWN_TOOLS "
                            "in this script" % tool)
        if len(listed) != len(set(listed)):
            errs.append("tools lists the same tool twice")

    # A read-only agent that can edit is a contract break, not a style point.
    for marker, forbidden in (("Read-only", {"Write", "Edit", "MultiEdit"}),):
        if marker.lower() in desc.lower() or marker.lower() in body[:600].lower():
            granted = forbidden.intersection(
                {t.strip() for t in tools.split(",")})
            if granted:
                errs.append("describes itself as read-only but is granted %s"
                            % sorted(granted))

    # Optional second opinion, only if the library is installed.
    try:
        import yaml  # noqa
    except ImportError:
        pass
    else:
        fm = "\n".join(lines[1:close])
        try:
            parsed = yaml.safe_load(fm)
        except Exception as exc:
            errs.append("PyYAML refuses this front matter: %s"
                        % str(exc).split("\n")[0])
        else:
            if not isinstance(parsed, dict):
                errs.append("front matter parses as %s, not a mapping"
                            % type(parsed).__name__)
            else:
                for key, value in parsed.items():
                    if isinstance(value, dict):
                        errs.append("%r parsed as a nested mapping (%r) instead "
                                    "of a string - quote it"
                                    % (key, list(value)[:2]))
    return errs


def self_test():
    """Feed the checker deliberately broken definitions. It must refuse each."""
    cases = [
        ("bom", b"\xef\xbb\xbfname: bom\n"),
        ("unclosed", "---\nname: unclosed\ndescription: x\n"),
        ("no-open", "name: no-open\ndescription: x\n---\nbody\n"),
        ("colon", "---\nname: colon\ndescription: Reviews the Auto: weekly "
                  "content pull request before merge and says what to do\n"
                  "tools: Read\nmodel: opus\n---\n" + "b" * 500),
        ("missing", "---\nname: missing\n---\n" + "b" * 500),
        ("badmodel", "---\nname: badmodel\ndescription: " + "d" * 60 +
                     "\ntools: Read\nmodel: gpt4\n---\n" + "b" * 500),
        ("badtool", "---\nname: badtool\ndescription: " + "d" * 60 +
                    "\ntools: Read, Telepathy\nmodel: opus\n---\n" + "b" * 500),
        ("wrongname", "---\nname: not-the-filename\ndescription: " + "d" * 60 +
                      "\ntools: Read\nmodel: opus\n---\n" + "b" * 500),
        ("stub", "---\nname: stub\ndescription: " + "d" * 60 +
                 "\ntools: Read\nmodel: opus\n---\ntoo short\n"),
        ("emptyval", "---\nname: emptyval\ndescription:\ntools: Read\n"
                     "model: opus\n---\n" + "b" * 500),
        ("readonly", "---\nname: readonly\ndescription: Audits pages. "
                     "Read-only - it reports and never edits anything at all\n"
                     "tools: Read, Write\nmodel: opus\n---\n" + "b" * 500),
    ]
    valid = ("---\nname: valid\ndescription: A perfectly ordinary agent "
             "definition used to prove this checker does not simply reject "
             "everything it is handed\ntools: Read, Grep\nmodel: sonnet\n"
             "---\n" + "b" * 500)

    tmp = tempfile.mkdtemp(prefix="agentdefs-")
    failures = []
    try:
        for label, content in cases:
            p = os.path.join(tmp, "%s.md" % label)
            data = content if isinstance(content, bytes) else content.encode("utf-8")
            with open(p, "wb") as fh:
                fh.write(data)
            if not check(p):
                failures.append("case %r was accepted and should not be" % label)

        p = os.path.join(tmp, "valid.md")
        with open(p, "wb") as fh:
            fh.write(valid.encode("utf-8"))
        errs = check(p)
        if errs:
            failures.append("the valid case was rejected: %s" % errs)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    return len(cases) + 1, failures


def main():
    total, failures = self_test()
    if failures:
        print("SELF-TEST FAILED - this checker cannot be trusted:")
        for f in failures:
            print("  %s" % f)
        return 1
    print("self-test: %d/%d cases behaved correctly" % (total, total))

    if not os.path.isdir(AGENT_DIR):
        print("ERROR: no %s" % AGENT_DIR)
        return 1

    files = sorted(f for f in os.listdir(AGENT_DIR) if f.endswith(".md"))
    if not files:
        print("ERROR: no agent definitions in %s" % AGENT_DIR)
        return 1

    bad = 0
    names = []
    for fname in files:
        path = os.path.join(AGENT_DIR, fname)
        errs = check(path)
        names.append(os.path.splitext(fname)[0])
        if errs:
            bad += 1
            print("\nERROR .claude/agents/%s" % fname)
            for e in errs:
                print("    %s" % e)
        else:
            print("  ok  .claude/agents/%s" % fname)

    # Agent files and AGENTS.md drift apart the moment nobody checks.
    if os.path.exists(AGENTS_DOC):
        with open(AGENTS_DOC, encoding="utf-8") as fh:
            doc = fh.read()
        undocumented = [n for n in names if n not in doc]
        if undocumented:
            bad += 1
            print("\nERROR AGENTS.md does not mention: %s"
                  % ", ".join(undocumented))
            print("    An agent nobody documented is an agent nobody runs.")

    print("\n%d definitions checked, %d broken" % (len(files), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        import traceback
        traceback.print_exc()
        print("\nexit 2: this checker crashed. That is a failure of the "
              "checker, not a pass for the agents.")
        sys.exit(2)
