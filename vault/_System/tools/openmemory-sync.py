#!/usr/bin/env python3
"""Load what the vault and Claude already know into OpenMemory, and keep it in step with the notes.

  openmemory-sync.py                 dry run: what would be added, replaced or deleted
  openmemory-sync.py --apply         do it
  openmemory-sync.py --search "..."  vector search, the same lookup chat apps get (-n N for more results)
  openmemory-sync.py --status        server, collection, state and background-job summary
  openmemory-sync.py --install-agent    run the sync by itself every 2 minutes (macOS LaunchAgent); --uninstall-agent removes it
  openmemory-sync.py --auto          what the background job runs: quiet, and it only writes when something changed
  options: --show N (print N sample memories per kind) · --dump FILE (write every memory to FILE) · --only KIND

The vault stays the source of truth. Each memory is a short gist that ends with the note it came from, so a chat
app can answer quickly and knows which note to open for the full detail. The first line of a memory is its title (the
server embeds it in the model's title slot). A standard also carries the wording of its row in the standards router,
and a project log carries the project's description from the projects index, so everyday questions can match. Re-running is safe: unchanged memories are
skipped, changed ones are replaced, memories whose source disappeared are deleted. Only memories this tool wrote
(app "vault-sync") are ever touched. Notes containing a secret-looking string are skipped whole.

Extra sources outside the vault are listed in _System/openmemory-sources.json. State: _System/_state/openmemory-sync.json.

The background job waits until notes have been quiet for 30 seconds, skips the run when OpenMemory is not running, and
refuses to delete more than a fifth of the memories at once (run --apply by hand if that is really intended). What it
did is in _System/_state/openmemory-sync.log.
"""
import contextlib
import fcntl
import getpass
import glob
import hashlib
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

VAULT = pathlib.Path(os.environ.get("VAULT_DIR") or pathlib.Path(__file__).resolve().parents[2]).expanduser()
API = os.environ.get("OPENMEMORY_API", "http://localhost:8765")
QDRANT = os.environ.get("OPENMEMORY_QDRANT", "http://localhost:6333")
OLLAMA = os.environ.get("OLLAMA_URL", "http://localhost:11434")
LEGACY_EMBEDDER = "nomic-embed-text"            # what the store was first loaded with, before the state file recorded the model
# Prompts some embedding models expect in front of a query (the server adds the matching ones to stored texts).
QUERY_PROMPTS = {"embeddinggemma": "task: search result | query: "}
USER = os.environ.get("OPENMEMORY_USER") or getpass.getuser()
APP = "vault-sync"
STATE = VAULT / "_System" / "_state" / "openmemory-sync.json"
SOURCES = VAULT / "_System" / "openmemory-sources.json"
LIMIT = 900                                     # characters per memory, before the source suffix
SKIP_PARTS = {".obsidian", ".trash", ".git", "_Templates", "_backup", "_Archive", "_incoming", "_state", "node_modules"}
SKIP_HEADINGS = {"related", "history", "decisions", "issues", "runbooks", "agent knowledge notes"}
SECRET = re.compile(r"(\bAKIA[0-9A-Z]{16}\b|\b(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{36,}|\bgithub_pat_[A-Za-z0-9_]{40,}|\bsk-ant-[A-Za-z0-9_-]{20,}"
                    r"|\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}|\b[sr]k_live_[A-Za-z0-9]{20,}|\bxox[abprs]-[A-Za-z0-9-]{20,}|\bAIza[0-9A-Za-z_-]{35}"
                    r"|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----)")
FM = re.compile(r"\A---\n(.*?)\n---\n", re.S)
WIKI = re.compile(r"\[\[([^\]|\\]+)(?:\\?\|([^\]]+))?\]\]")
BS = chr(92)
LOG = STATE.with_suffix(".log")
LABEL = "com.agent-brain.openmemory-sync"
PLIST = pathlib.Path.home() / "Library" / "LaunchAgents" / (LABEL + ".plist")
INTERVAL, SETTLE = 120, 30                      # seconds between background runs; quiet time required after the last edit
LAST_CHANGE = [0.0]                             # newest modification time among the files read


def read(f):
    LAST_CHANGE[0] = max(LAST_CHANGE[0], f.stat().st_mtime)
    return f.read_text("utf-8", "replace")


# ------------------------------------------------------------------ markdown helpers
def front(text):
    m = FM.match(text)
    out = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                out[k.strip()] = v.split(" #")[0].strip().strip('"')
    return out, (text[m.end():] if m else text)


def cut(text, limit):
    text = text.strip()
    if len(text) <= limit:
        return text
    head = text[:limit]
    return head[:head.rfind(" ")] .rstrip(" ,;:·—") + " …"


def compact(md, limit=LIMIT):
    out, code = [], False
    for line in md.splitlines():
        s = line.strip()
        if s.startswith("```"):
            code = not code
            continue
        if not s or s == "---":
            continue
        if code:
            out.append("`" + s + "`")
            continue
        if s.startswith("<!--"):
            continue
        s = WIKI.sub(lambda m: (m.group(2) or m.group(1).split("/")[-1]).strip(), s).replace(BS + "|", "|")
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c) and any(cells):
                if out and out[-1].startswith("• "):          # drop the header row above the separator
                    out.pop()
                continue
            s = " — ".join(c for n, c in enumerate(cells) if c and not (n and c == cells[n - 1]))    # a repeated cell is said once
            if not s:
                continue
            s = "• " + s
        if s.startswith("#"):
            s = s.lstrip("#").strip().rstrip(":") + ":"
        if s.startswith("> [!"):
            s = re.sub(r"^> \[!(\w+)\]\s*", lambda m: m.group(1).capitalize() + ": ", s)
        elif s.startswith(">"):
            s = s.lstrip("> ").strip()
        s = re.sub(r"^[-*] (\[[ x]\] )?", "• ", s)
        s = s.replace("**", "")
        if s:
            out.append(s)
    return cut(re.sub(r"\s+", " ", " ".join(out)), limit)


def split_sections(body):
    """-> (title, [(heading, text)]) ; text before the first ## heading comes back under heading ''."""
    title, sections, head, buf, code = "", [], "", [], False
    for line in body.splitlines():
        if line.strip().startswith("```"):
            code = not code
        if not code and line.startswith("# ") and not title:
            title = line[2:].strip()
            continue
        if not code and re.match(r"^#{2,3} ", line):
            sections.append((head, "\n".join(buf)))
            head, buf = line.lstrip("#").strip(), []
            continue
        buf.append(line)
    sections.append((head, "\n".join(buf)))
    return title, [(h, t) for h, t in sections if t.strip()]


def trivial(text):
    return len(text) < 30 or re.match(r"^(• )?[_(]?None\b", text) is not None


def clean_title(t):
    return re.sub(r"^[^\w(\[]+", "", t).strip()


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]


# ------------------------------------------------------------------ builders: each yields (key, kind, text)
def b_seed(rel, raw):
    _, body = front(raw)
    for line in body.splitlines():
        if line.startswith("- ") and "<" not in line:
            t = compact(line, LIMIT)[2:]
            yield f"{rel}#{slug(' '.join(t.split()[:7]))}", "pointer", t


def b_feature(rel, raw):
    meta, body = front(raw)
    if meta.get("status") == "removed":
        return
    title, secs = split_sections(body)
    d = {h.lower(): t for h, t in secs}
    what = re.search(r"\*\*What it does:\*\*\s*(.+)", body)
    auto = re.search(r"\*\*Automated:\*\*\s*(.+)", d.get("how to test", ""))
    parts = [f"{meta.get('project', rel.split('/')[1])} feature “{clean_title(title).replace('Feature: ', '')}”\n{compact(what.group(1), 320) if what else ''}"]
    if d.get("how to reach it"):
        parts.append("How to reach: " + compact(d["how to reach it"], 230))
    if auto:
        parts.append("Automated test: " + compact(auto.group(1), 260))
    if d.get("gotchas") and not trivial(compact(d["gotchas"])):
        parts.append("Gotchas: " + compact(d["gotchas"], 300))
    if not meta.get("last_verified"):
        parts.append("[unverified draft]")
    yield rel, "feature", " ".join(parts)


def b_readme(rel, raw, about=""):
    _, body = front(raw)
    title, secs = split_sections(body)
    d = {h.lower(): t for h, t in secs}
    text = compact(d.get("", ""), 300) + " " + compact(d.get("overview", ""), 520)
    if not trivial(text.strip()):
        head = clean_title(title) + (" — " + about if about and about not in title else "")    # what the project is, in the title
        yield rel, "project", f"{head}\n{text.strip()}"


def b_note(rel, raw, label="", lead=""):
    meta, body = front(raw)
    title, _ = split_sections(body)
    rest = "\n".join(l for l in body.splitlines() if not (l.startswith("# ") and l[2:].strip() == title)
                     and not l.startswith("> [!warning] Unverified") and not l.startswith("> Drafted "))
    text = compact(rest, 780)
    if trivial(text):
        return
    draft = " [unverified draft]" if meta.get("type") in ("testing", "data-model", "runbook") and not meta.get("last_verified") else ""
    yield rel, "note", f"{label}{clean_title(title) or pathlib.PurePath(rel).stem}\n{lead}{text}{draft}"


def index_names(body):
    """The names an index lists, by heading: 'Active Projects: a, b, c. Paused Projects: d.'"""
    groups, cur = [], None

    def plain(t):
        return WIKI.sub(lambda m: (m.group(2) or m.group(1).split("/")[-1]).strip(), t).replace("**", "")

    for line in body.splitlines():
        s = line.strip()
        if re.match(r"^#{2,3} ", s):
            cur = [clean_title(s.lstrip("#").strip()), []]
            groups.append(cur)
        elif cur is None:
            continue
        elif s.startswith("|"):
            cells = [c.strip() for c in plain(s).strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                if cur[1]:
                    cur[1].pop()                                # the row above a separator is the table header
            elif cells and cells[0]:
                cur[1].append(cells[0])
        elif re.match(r"^[-*] ", s):
            name = re.split(r" — | - |: ", plain(s[2:]), maxsplit=1)[0].strip()
            if name:
                cur[1].append(name)
    return cut(" ".join(f"{g}: {', '.join(n)}." for g, n in groups if n), 500)


def b_index(rel, raw):
    _, body = front(raw)
    title, _ = split_sections(body)
    text = compact("\n".join(l for l in body.splitlines() if not l.startswith("# ")), 1300)
    if not trivial(text):
        yield rel, "index", f"{clean_title(title) or rel} — overview, the full list\n{text}"
    names = index_names(body)
    lead = compact("\n".join(l for l in re.split(r"^#{2,3} ", body, maxsplit=1, flags=re.M)[0].splitlines() if not l.startswith("# ")), 260)
    lead = lead + " " if lead else ""                           # what the index says about itself, before its first heading
    if names:                                                   # a second, short memory: only what the index lists, by group
        yield rel + "#names", "index", f"{clean_title(title) or rel} — overview, the full list\n{lead}{names}"


def b_log(rel, raw, about=""):
    lines = [l.strip() for l in raw.splitlines() if re.match(r"^\d{4}-\d{2}-\d{2} ", l.strip())]
    if lines:
        newest = " • ".join(compact(l, 330) for l in reversed(lines[-5:]))
        name = rel.split('/')[1]
        title = f"{name}{' (' + about + ')' if about else ''} — latest work and recent changes, newest first"
        yield rel, "log", f"{title}\nThe most recent changes made to {name}, newest first: {cut(newest, 1000)}"
        yield rel + "#latest", "log", f"{title}\nThe last change made to {name}: {compact(lines[-1], 330)}"


def b_sections(rel, raw, label=""):
    meta, body = front(raw)
    title, secs = split_sections(body)
    title = clean_title(title) or pathlib.PurePath(rel).stem
    seen = {}
    for head, text in secs:
        if head.lower() in SKIP_HEADINGS:
            continue
        text = "\n".join(l for l in text.splitlines() if not l.startswith("> [!warning] Unverified") and not l.startswith("> Drafted "))
        t = compact(text, 800)
        if trivial(t):
            continue
        k = slug(head) or "intro"
        seen[k] = seen.get(k, 0) + 1
        key = f"{rel}#{k}" + (f"-{seen[k]}" if seen[k] > 1 else "")
        yield key, "section", f"{label}{title}" + (f" › {clean_title(head)}" if head else "") + f"\n{t}"


def b_claude_memory(path, raw):
    meta, body = front(raw)
    proj = re.sub(r"^-Users-[^-]+-", "", path.parent.parent.name)
    name = meta.get("name") or path.stem
    desc = meta.get("description", "")
    text = compact(body, 720)
    if trivial(text) and not desc:
        return
    yield f"claude-memory/{proj}/{path.name}", "claude-memory", f"Claude Code memory ({proj}) — {name}\n" + (desc.rstrip(".") + ". " if desc else "") + text


HINTS = {"when": {}, "about": {}}


def load_hints():
    # Plain wording that people already keep in the vault: the standards router says what each standard is read for,
    # the projects index says what each project is. Both go into the memories so everyday questions can match them.
    when, about = {}, {}
    f = VAULT / "_Standards" / "_Index.md"
    if f.exists():
        for line in read(f).splitlines():
            links = re.findall(r"\[\[([^\]|]+)", line)
            if line.startswith("|") and links:
                phrase = line.strip("|").split("|")[0].strip().rstrip("…")
                if phrase and "[[" not in phrase:
                    for l in links:
                        when.setdefault(l.strip(), []).append(phrase)
            elif line.startswith("[[") and "—" in line:
                when.setdefault(links[0].strip(), []).append(line.split("—", 1)[1].strip().rstrip("."))
    f = VAULT / "Projects" / "_Index.md"
    if f.exists():
        for m in re.finditer(r"^\|\s*([^|\n]+?)\s*\|\s*\[\[[^\]\n]+\]\]\s*\|\s*([^|\n]+?)\s*\|", read(f), re.M):
            about[m.group(1)] = m.group(2)
    return {"when": when, "about": about}


def read_for(r):
    rows = HINTS["when"].get(r[len("_Standards/"):-3])
    return "Read it for: " + "; ".join(rows) + ". " if rows else ""


def classify(rel):
    p = rel.parts
    if SKIP_PARTS.intersection(p):
        return None
    r = rel.as_posix()
    if rel.name == "_Index.md" or r == "000-Home.md":
        return b_index                                          # indexes answer the broad questions ("which projects", "what features")
    if rel.name == "Log.md":
        return (lambda a, b: b_log(a, b, HINTS["about"].get(p[1], ""))) if p[0] == "Projects" else None
    if r == "_System/OpenMemory-Seed.md":
        return b_seed
    if p[0] == "_System":
        return b_note if r in ("_System/Tooling.md", "_System/README.md") else None
    if p[0] == "_Standards":
        return lambda a, b: b_note(a, b, "" if "Workflows" in p else "Standard — ", read_for(r))
    if r in ("_AI-Rules.md", "Context.md") or p[0] == "Profile":
        return b_sections
    if p[0] == "Projects" and len(p) >= 3:
        if rel.name == "Testing.md":
            return b_sections
        if rel.name == "README.md" and len(p) == 3:
            return lambda a, b: b_readme(a, b, HINTS["about"].get(p[1], ""))
        if "Features" in p:
            return b_feature
        return b_note
    if p[0] in ("Decisions", "Issues", "Runbooks"):
        return b_note
    return None


def collect():
    items, skipped = {}, []
    HINTS.update(load_hints())
    cfg = json.loads(SOURCES.read_text()) if SOURCES.exists() else {}
    skip_vault = set(cfg.get("skip_vault", []))

    def take(gen, source):
        for key, kind, text in gen:
            if SECRET.search(text):
                skipped.append((key, "secret-looking string"))
                continue
            items[key] = (kind, f"{text.strip()} (source: {source})")

    for f in sorted(VAULT.rglob("*.md")):
        rel = f.relative_to(VAULT)
        build = classify(rel)
        if not build or rel.as_posix() in skip_vault:
            continue
        raw = read(f)
        if SECRET.search(raw):
            skipped.append((rel.as_posix(), "note contains a secret-looking string; skipped whole"))
            continue
        take(build(rel.as_posix(), raw), rel.as_posix())
    home = str(pathlib.Path.home())
    for entry in cfg.get("section_files", []):
        f = pathlib.Path(entry).expanduser()
        if not f.is_file():
            skipped.append((entry, "file not found"))
            continue
        raw = read(f)
        shown = str(f).replace(home, "~")
        if SECRET.search(raw):
            skipped.append((shown, "file contains a secret-looking string; skipped whole"))
            continue
        take(b_sections("ext:" + shown, raw, "" if ".claude" in f.parts else f"Repo guide ({f.parent.name}) — "), shown)
    for pattern in cfg.get("claude_memory_globs", []):
        for g in sorted(glob.glob(os.path.expanduser(pattern))):
            f = pathlib.Path(g)
            if f.name == "MEMORY.md":
                continue
            raw = read(f)
            shown = str(f).replace(home, "~")
            if SECRET.search(raw):
                skipped.append((shown, "file contains a secret-looking string; skipped whole"))
                continue
            take(b_claude_memory(f, raw), shown)
    return items, skipped


# ------------------------------------------------------------------ server access
def http(method, url, body=None, timeout=180):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode()
            return r.status, (json.loads(raw) if raw.strip()[:1] in "{[n\"" and raw.strip() else raw)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")[:300]
    except Exception as e:
        return 0, f"{type(e).__name__}: {e}"


def load_state():
    if STATE.exists():
        s = json.loads(STATE.read_text())
        if s.get("user") == USER:
            return s
    return {"user": USER, "items": {}}


def save_state(state):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=0, sort_keys=True))
    tmp.replace(STATE)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def server_embedder():
    """The embedding model the server uses now; None when the server does not answer."""
    st, out = http("GET", API + "/api/v1/config/mem0/embedder", timeout=5)
    return out["config"].get("model") if st == 200 and isinstance(out, dict) and isinstance(out.get("config"), dict) else None


def plan(items, state, embedder=None):
    """embedder: the server's current model. Vectors made by another model cannot be compared, so everything is redone."""
    old = state["items"]
    redo = bool(embedder) and state.get("embedder", LEGACY_EMBEDDER) != embedder
    add = [k for k, (_, t) in items.items() if redo or k not in old or old[k]["hash"] != digest(t) or not old[k].get("id")]
    again = set(add)
    drop = [k for k in old if k not in items or (k in again and old[k].get("id"))]
    return add, drop


def apply(items, state, embedder=None):
    add, drop = plan(items, state, embedder)
    ids = [state["items"][k]["id"] for k in drop if state["items"][k].get("id")]
    for i in range(0, len(ids), 40):
        st, out = http("DELETE", API + "/api/v1/memories/", {"memory_ids": ids[i:i + 40], "user_id": USER})
        if st != 200:
            sys.exit(f"delete failed: HTTP {st} {out}")
    for k in drop:                                              # forget them now: if the run stops here, the next one adds them again
        del state["items"][k]
    if embedder:
        state["embedder"] = embedder
    save_state(state)
    print(f"deleted {len(ids)} old memories; adding {len(add)} ...", flush=True)
    t0, bad, streak = time.time(), [], 0
    for n, k in enumerate(add, 1):
        kind, text = items[k]
        st, out = http("POST", API + "/api/v1/memories/", {"user_id": USER, "text": text, "infer": False, "app": APP, "metadata": {"key": k, "kind": kind}})
        if st == 200 and isinstance(out, dict) and out.get("id"):
            state["items"][k] = {"hash": digest(text), "id": out["id"]}
            streak = 0
        elif st == 200 and out is None:                      # the server judged it a duplicate of an existing memory
            state["items"][k] = {"hash": digest(text), "id": ""}
            streak = 0
        else:
            bad.append((k, f"HTTP {st} {str(out)[:160]}"))
            streak += 1
            if streak >= 5:
                save_state(state)
                print("\n".join(f"  failed: {a}: {b}" for a, b in bad))
                sys.exit("5 failures in a row; stopped. Fix the server and run --apply again (it resumes).")
        if n % 20 == 0 or n == len(add):
            save_state(state)
            print(f"  {n}/{len(add)} added  ({time.time() - t0:.0f}s)", flush=True)
    save_state(state)
    for a, b in bad:
        print(f"  failed: {a}: {b}")
    print(f"done: {len(add) - len(bad)} added, {len(bad)} failed, {len(ids)} deleted, {len(state['items'])} tracked")


RECENT = re.compile(r"\b(last|latest|lately|recent|recently|newest|what's new|whats new)\b", re.I)
OVERVIEW = re.compile(r"\b(overview|rundown|big picture|full picture|everything|all (of )?my|list (of )?all|in[- ]flight|in[- ]progress|ongoing|underway|on my plate)\b", re.I)
SAME_NOTE, RECENT_LOG, OVERVIEW_INDEX, INDEX_ALWAYS, ROOT_INDEX = 0.05, 0.05, 0.08, 0.01, 0.03    # keep in step with rerank_memories in openmemory-install.py


def rerank(query, hits):
    """Order results the way the server's search tool does: a note's second and later memories are pushed down a
    little, project logs are lifted when the question asks what changed last, index notes a little always and more when it asks for an overview, top-level indexes a little more than a project's own. hits: [(score, text)]."""
    recent, overview = bool(RECENT.search(query)), bool(OVERVIEW.search(query))

    def note(text):
        i = text.rfind("(source: ")
        return text[i:].strip() if i >= 0 else ""

    left, out, seen = list(hits), [], {}
    while left:
        def value(h):
            n = note(h[1])
            lift = RECENT_LOG if recent and n.endswith("/Log.md)") else 0
            if n.endswith(("_Index.md)", "000-Home.md)")):
                lift += OVERVIEW_INDEX if overview else INDEX_ALWAYS
                lift += ROOT_INDEX if n.count("/") <= 1 else 0    # projects index, vault home, standards router
            again = 0 if not n or n.endswith("OpenMemory-Seed.md)") else seen.get(n, 0)
            return h[0] + lift - SAME_NOTE * again
        best = max(left, key=value)
        left.remove(best)
        seen[note(best[1])] = seen.get(note(best[1]), 0) + 1
        out.append(best)
    return out


def find(query, n, model=None):
    """-> [(score, memory text)], the same lookup and ordering the chat-app tool does."""
    model = model or os.environ.get("OPENMEMORY_EMBEDDER") or server_embedder() or load_state().get("embedder", LEGACY_EMBEDDER)
    prompt = next((v for k, v in QUERY_PROMPTS.items() if model.startswith(k)), "")
    st, out = http("POST", OLLAMA + "/api/embed", {"model": model, "input": prompt + query}, timeout=60)
    if st != 200 or not out.get("embeddings"):
        sys.exit(f"embedding failed: HTTP {st} {str(out)[:200]}")
    flt = {"must": [{"key": "user_id", "match": {"value": USER}}]}
    st, res = http("POST", QDRANT + "/collections/openmemory/points/query", {"query": out["embeddings"][0], "limit": max(n, 40), "with_payload": True, "filter": flt})
    points = res["result"]["points"] if st == 200 else None
    if points is None:
        st, res = http("POST", QDRANT + "/collections/openmemory/points/search", {"vector": out["embeddings"][0], "limit": max(n, 40), "with_payload": True, "filter": flt})
        if st != 200:
            sys.exit(f"search failed: HTTP {st} {str(res)[:200]}")
        points = res["result"]
    return rerank(query, [(p["score"], p["payload"].get("data", "")) for p in points])[:n]


def search(query, n):
    hits = find(query, n)
    for score, text in hits:
        print(f"{score:.3f}  {text}\n")
    if not hits:
        print("no results")


def status():
    st, _ = http("GET", API + "/openapi.json", timeout=5)
    print(f"API {API}: {'up' if st == 200 else 'DOWN'}")
    st, col = http("GET", QDRANT + "/collections/openmemory", timeout=5)
    if st == 200:
        r = col["result"]
        print(f"Qdrant collection: {r.get('points_count')} points, {r['config']['params']['vectors'].get('size')} dims")
    else:
        print("Qdrant collection: not reachable or not created yet")
    st, page = http("GET", f"{API}/api/v1/memories/?user_id={USER}&size=1", timeout=15)
    if st == 200 and isinstance(page, dict):
        print(f"memories for '{USER}' (all apps): {page.get('total')}")
    print(f"tracked by this tool: {len(load_state()['items'])}  (state: {STATE})")
    print(f"embedding model: server uses {server_embedder()}, memories were made with {load_state().get('embedder', LEGACY_EMBEDDER)}")
    print(f"background sync: {agent_state()}")
    if LOG.exists():
        print("last event: " + (LOG.read_text("utf-8").strip().splitlines() or ["none"])[-1])


def log(msg):
    """One line per event; the same message is not repeated back to back; the file keeps its last 300 lines."""
    LOG.parent.mkdir(parents=True, exist_ok=True)
    lines = LOG.read_text("utf-8").splitlines() if LOG.exists() else []
    if lines and lines[-1].split("  ", 1)[-1] == msg:
        return
    lines.append(time.strftime("%Y-%m-%d %H:%M:%S") + "  " + msg)
    LOG.write_text("\n".join(lines[-300:]) + "\n", "utf-8")


def auto():
    if not (VAULT / "_System" / "OpenMemory-Seed.md").exists():
        return                                                  # vault not there (moved, not mounted): never treat that as "all notes deleted"
    STATE.parent.mkdir(parents=True, exist_ok=True)
    lock = open(STATE.with_suffix(".lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return                                                  # another run is still working
    items, _ = collect()
    state = load_state()
    embedder = server_embedder()
    if not embedder:
        return                                                  # OpenMemory is not running; try again next time
    add, drop = plan(items, state, embedder)
    gone = [k for k in drop if k not in items]
    if not add and not gone:
        return
    if time.time() - LAST_CHANGE[0] < SETTLE:
        return                                                  # a note is still being edited; the next run picks it up
    tracked = len(state["items"])
    if len(gone) > max(10, tracked // 5):
        return log(f"refused: {len(gone)} of {tracked} memories would be deleted. If that is intended, run: openmemory-sync.py --apply")
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            apply(items, state, embedder)
        log((out.getvalue().strip().splitlines() or ["done"])[-1])
    except SystemExit as e:
        log(f"failed: {e}")


def agent_state():
    if not PLIST.exists():
        return "not installed"
    r = subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{LABEL}"], capture_output=True, text=True)
    return f"installed, every {INTERVAL}s" + ("" if r.returncode == 0 else " (plist exists but the job is not loaded)")


def install_agent():
    import plistlib
    if sys.platform != "darwin":
        sys.exit("the background job is a macOS LaunchAgent; on other systems run `openmemory-sync.py --auto` from cron")
    STATE.parent.mkdir(parents=True, exist_ok=True)
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    out = str(STATE.with_suffix(".launchd.log"))
    PLIST.write_bytes(plistlib.dumps({
        "Label": LABEL,
        "ProgramArguments": [shutil.which("python3") or sys.executable, str(pathlib.Path(__file__).resolve()), "--auto"],
        "EnvironmentVariables": {"VAULT_DIR": str(VAULT), "OPENMEMORY_USER": USER},
        "StartInterval": INTERVAL, "RunAtLoad": True, "ProcessType": "Background", "LowPriorityIO": True,
        "StandardOutPath": out, "StandardErrorPath": out}))
    dom = f"gui/{os.getuid()}"
    subprocess.run(["launchctl", "bootout", f"{dom}/{LABEL}"], capture_output=True)
    r = subprocess.run(["launchctl", "bootstrap", dom, str(PLIST)], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"launchctl could not load {PLIST}: {r.stderr.strip() or r.stdout.strip()}")
    print(f"background sync installed: {PLIST}\nruns every {INTERVAL}s as `{LABEL}`; log: {LOG}\nremove with: openmemory-sync.py --uninstall-agent")


def uninstall_agent():
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    PLIST.unlink(missing_ok=True)
    print("background sync removed")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--auto" in a:
        auto()
        sys.exit(0)
    if "--install-agent" in a:
        install_agent()
        sys.exit(0)
    if "--uninstall-agent" in a:
        uninstall_agent()
        sys.exit(0)

    def opt(name, default=None):
        if name in a:
            i = a.index(name)
            v = a[i + 1]
            del a[i:i + 2]
            return v
        return default

    n, show, dump, only = int(opt("-n", 6)), int(opt("--show", 0)), opt("--dump"), opt("--only")
    q = opt("--search")
    if q:
        search(q, n)
        sys.exit(0)
    if "--status" in a:
        status()
        sys.exit(0)
    if "--apply" in a:                                          # wait for a background run to finish; it skips while this one works
        STATE.parent.mkdir(parents=True, exist_ok=True)
        held = open(STATE.with_suffix(".lock"), "w")
        fcntl.flock(held, fcntl.LOCK_EX)
    items, skipped = collect()
    if only:
        items = {k: v for k, v in items.items() if v[0] == only}
    state = load_state()
    kinds = {}
    for kind, text in items.values():
        kinds.setdefault(kind, []).append(text)
    print(f"vault: {VAULT}   user: {USER}   memories built: {len(items)}")
    for kind, texts in sorted(kinds.items()):
        print(f"  {kind:14} {len(texts):4}   avg {sum(map(len, texts)) // len(texts)} chars, longest {max(map(len, texts))}")
        for t in texts[:show]:
            print("      · " + t)
    for key, why in skipped:
        print(f"  skipped: {key}: {why}")
    if dump:
        pathlib.Path(dump).write_text("\n\n".join(f"[{v[0]}] {k}\n{v[1]}" for k, v in sorted(items.items())))
        print(f"wrote every memory to {dump}")
    embedder = server_embedder()
    add, drop = plan(items, state, embedder)
    if embedder and state["items"] and state.get("embedder", LEGACY_EMBEDDER) != embedder:
        print(f"the server's embedding model changed ({state.get('embedder', LEGACY_EMBEDDER)} -> {embedder}): every memory will be written again")
    print(f"plan: {len(add)} to add or replace, {len([k for k in drop if k not in items])} to delete, {len(items) - len(add)} unchanged")
    if "--apply" in a:
        if only:
            sys.exit("--apply cannot be combined with --only (it would delete the other kinds)")
        if not embedder:
            sys.exit(f"OpenMemory API is not reachable at {API}. Start it: cd ~/openmemory && docker compose up -d")
        apply(items, state, embedder)
    else:
        print("dry run. Add --apply to write to OpenMemory.")
