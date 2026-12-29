#!/usr/bin/env python3
"""Vault hygiene report.  Usage: python3 vault-lint.py [VAULT_DIR] [--days 90] [--project NAME]
VAULT_DIR defaults to the vault this file lives in.
Checks: secret-looking strings, files and folders at vault root that _AI-Rules.md does not allow, stale/missing last_verified, broken [[wikilinks]],
oversized notes, Features index <-> card mismatches, projects without knowledge notes, old open contract steps.
Reports only; it never changes a note.
Exit code 1 only when a secret-looking string is found. Never prints the secret itself."""
import datetime
import pathlib
import re
import sys

args = sys.argv[1:]
days, only = 90, None
if "--days" in args:
    i = args.index("--days"); days = int(args[i + 1]); del args[i:i + 2]
if "--project" in args:
    i = args.index("--project"); only = args[i + 1]; del args[i:i + 2]
root = pathlib.Path(args[0]).expanduser().resolve() if args else pathlib.Path(__file__).resolve().parents[2]
SKIP = {".obsidian", ".git", ".trash", "_Archive", "_backup", "_incoming", "node_modules"}
ROOT_DIRS_OK = {"Projects", "Profile", "Archive", "_Templates", "_Standards", "_System"}
ROOT_OK = {"000-Home.md", "_AI-Rules.md", "README.md"}
LIMITS = {"feature": 100, "standard": 160, "workflow": 80, "router": 80, "testing": 150}
NEEDS_VERIFY = {"feature", "testing", "data-model", "runbook"}
SECRET = re.compile(r"(\bAKIA[0-9A-Z]{16}\b|\b(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{36,}|\bgithub_pat_[A-Za-z0-9_]{40,}|\bsk-ant-[A-Za-z0-9_-]{20,}"
                    r"|\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}|\b[sr]k_live_[A-Za-z0-9]{20,}|\bxox[abprs]-[A-Za-z0-9-]{20,}|\bAIza[0-9A-Za-z_-]{35}"
                    r"|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----)")
LINK = re.compile(r"\[\[([^\]|#\\]+)")       # stops at | # and at the \ of a table-escaped \|
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)

notes = [p for p in root.rglob("*.md") if not SKIP.intersection(p.relative_to(root).parts)]
names = set()
for p in notes:
    rel = p.relative_to(root).with_suffix("")
    parts = [x.lower() for x in rel.parts]
    for i in range(len(parts)):
        names.add("/".join(parts[i:]))          # any path suffix resolves, like Obsidian
for p in root.rglob("*"):                       # attachments: [[image.png]] resolves by file name
    if p.is_file() and p.suffix.lower() != ".md" and not SKIP.intersection(p.relative_to(root).parts):
        names.add(p.name.lower())
today = datetime.date.today()
problems = []


def fm(text):
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    out = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1); out[k.strip()] = v.split("#")[0].strip()
    return out


def add(kind, rel, msg):
    problems.append((kind, str(rel), msg))


for p in notes:
    rel = p.relative_to(root)
    text = p.read_text(encoding="utf-8", errors="replace")
    if SECRET.search(text):
        add("SECRET", rel, "secret-looking string found; remove it and rotate the credential")
    if "_Templates" in rel.parts:
        continue
    if only and not (len(rel.parts) > 2 and rel.parts[0] == "Projects" and rel.parts[1] == only):
        continue
    meta = fm(text); t = meta.get("type", "")
    if len(rel.parts) == 1 and rel.name not in ROOT_OK:
        add("placement", rel, "note at vault root; _AI-Rules.md wants it under Projects/<p>/, Profile/ or Archive/")
    if t in NEEDS_VERIFY and meta.get("status") != "removed":
        lv = meta.get("last_verified", "")
        try:
            age = (today - datetime.date.fromisoformat(lv)).days
            if age > days:
                add("stale", rel, f"last_verified {lv} ({age} days old)")
        except ValueError:
            add("stale", rel, "missing or invalid last_verified")
    n = text.count("\n") + 1
    if t in LIMITS and n > LIMITS[t]:
        add("size", rel, f"{n} lines > {LIMITS[t]} for type '{t}'; split it")
    for target in LINK.findall(CODE.sub("", text)):
        tl = target.strip().lower().removesuffix(".md")
        if tl and "<" not in tl and tl not in names:
            add("link", rel, f"broken link [[{target.strip()}]]")
    if rel.name == "Data-Model.md":
        sect = re.search(r"## Open contract steps(.*?)(\n## |\Z)", text, re.S)
        if sect and re.search(r"^- \[ \]", sect.group(1), re.M):
            age = (today - datetime.date.fromtimestamp(p.stat().st_mtime)).days
            if age > 30:
                add("contract", rel, f"open contract steps and file untouched for {age} days")

if not only:
    for d in sorted(x for x in root.iterdir() if x.is_dir() and not x.name.startswith(".") and x.name not in ROOT_DIRS_OK):
        add("placement", d.name + "/", "folder at vault root that _AI-Rules.md does not list; move its notes under Projects/<p>/")

not_onboarded = []
projects = root / "Projects"
if projects.is_dir():
    for proj in sorted(d for d in projects.iterdir() if d.is_dir() and not d.name.startswith((".", "_"))):
        if only and proj.name != only:
            continue
        rel = proj.relative_to(root)
        knowledge = ("Testing.md", "Log.md", "Features/_Index.md")
        if not (proj / "README.md").exists():
            add("missing", rel / "README.md", "project has no README (copy _Templates/Project-README.md)")
        if not any((proj / k).exists() for k in knowledge):
            not_onboarded.append(proj.name)
        else:
            for need in knowledge:
                if not (proj / need).exists():
                    add("missing", rel / need, "expected knowledge note is missing (see Workflows/Project-Onboarding)")
        feats = proj / "Features"
        idx = feats / "_Index.md"
        if idx.exists():
            pre = f"projects/{proj.name.lower()}/features/"
            listed = set()
            for x in LINK.findall(CODE.sub("", idx.read_text(encoding="utf-8", errors="replace"))):
                x = x.strip().lower().removesuffix(".md")
                x = x[len(pre):] if x.startswith(pre) else x
                if "/" not in x:                # a link to a note outside this Features folder is not a card
                    listed.add(x)
            cards = {c.stem.lower() for c in feats.glob("*.md") if c.name != "_Index.md"}
            for c in sorted(cards - listed):
                add("index", rel / "Features" / "_Index.md", f"card '{c}' exists but is not listed")
            for c in sorted(listed - cards):
                add("index", rel / "Features" / "_Index.md", f"listed '{c}' has no card (removed? archive + drop the row)")

order = {"SECRET": 0, "placement": 1, "missing": 2, "index": 3, "stale": 4, "contract": 5, "link": 6, "size": 7}
problems.sort(key=lambda x: (order[x[0]], x[1]))
print(f"Vault: {root}   notes: {len(notes)}   problems: {len(problems)}")
for kind, rel, msg in problems:
    print(f"[{kind}] {rel}: {msg}")
if not problems:
    print("clean")
if not_onboarded:
    print(f"[info] no knowledge notes yet (Testing / Features / Log) for: {', '.join(not_onboarded)}  -> /vault-onboard in that repo when you work on it")
sys.exit(1 if any(k == "SECRET" for k, *_ in problems) else 0)
