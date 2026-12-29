#!/usr/bin/env python3
"""Install or repair the local OpenMemory server (memory for chat apps).  Usage: python3 openmemory-install.py [--no-ui] [--rebuild]

OpenMemory was removed from mem0ai/mem0 in July 2026; the last version is kept read-only at
https://github.com/mem0ai/openmemory under openmemory-archive/. This script installs that snapshot into
~/openmemory with a few local changes (listed in ~/openmemory/NOTES-local.md) and runs it fully locally:
Ollama for the LLM and embeddings, Qdrant for vectors, SQLite for metadata. No cloud key is used.

Safe to re-run: an existing ~/openmemory is kept (only missing pieces are added), images are rebuilt only when
their inputs changed, containers are restarted when their settings changed, stored memories are untouched. Nothing here reads or writes secrets.
"""
import getpass
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

SRC = "https://github.com/mem0ai/openmemory.git"
HOME = pathlib.Path.home()
DEST = HOME / "openmemory"
API = "http://localhost:8765"
QDRANT = "http://localhost:6333"
OLLAMA_IN_DOCKER = "http://host.docker.internal:11434"
LLM, EMBEDDER, DIMS = "llama3.2", "embeddinggemma", 768    # embedder chosen by measurement: _System/tools/openmemory-eval.py
USER = os.environ.get("OPENMEMORY_USER") or getpass.getuser()
NO_UI = "--no-ui" in sys.argv

COMPOSE = """# Local OpenMemory. Upstream is archived; this file replaces the upstream compose file (kept as
# docker-compose.upstream.yml). Changes: ports on 127.0.0.1 only, restart policy, Qdrant data on the named
# volume (upstream mounted it at a path Qdrant does not use), one API worker, no code reload, mem0 usage
# telemetry off (it calls an outside service on every write).
services:
  mem0_store:
    image: qdrant/qdrant:latest
    restart: unless-stopped
    ports:
      - "127.0.0.1:6333:6333"
    volumes:
      - mem0_storage:/qdrant/storage
  openmemory-mcp:
    image: openmemory-mcp:local
    build: api/
    restart: unless-stopped
    env_file:
      - api/.env
    environment:                                    # these win over api/.env
      - MEM0_TELEMETRY=false
      # Category tagging runs a model call after every write, with no timeout. With a small local model it can hang
      # and freeze the whole API. Tags only decorate the dashboard. To try it anyway, put a model name here.
      - CATEGORIZATION_MODEL=off
      - EMBEDDER_MODEL=__EMBEDDER__
    depends_on:
      - mem0_store
    ports:
      - "127.0.0.1:8765:8765"
    extra_hosts:
      - "host.docker.internal:host-gateway"
    volumes:
      - ./api:/usr/src/openmemory
    command: uvicorn main:app --host 0.0.0.0 --port 8765
  openmemory-ui:
    image: openmemory-ui:local
    build:
      context: ui/
      dockerfile: Dockerfile
    restart: unless-stopped
    ports:
      - "127.0.0.1:3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8765
      - NEXT_PUBLIC_USER_ID=__USER__

volumes:
  mem0_storage:
"""

ENV = """# Local OpenMemory settings. No real key is needed: everything runs on Ollama.
USER=__USER__
# The API imports the OpenAI client at start-up, so a value must exist. It points at Ollama's OpenAI-compatible endpoint.
OPENAI_API_KEY=not-a-key-local-ollama
OPENAI_BASE_URL=__OLLAMA__/v1
LLM_PROVIDER=ollama
LLM_MODEL=__LLM__
EMBEDDER_PROVIDER=ollama
EMBEDDER_MODEL=__EMBEDDER__
OLLAMA_BASE_URL=__OLLAMA__
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
"""

AS_OF = "2026-07-30T00:00:00Z"                      # the archive snapshot is dated 2026-07-29
FIX_OLD = '''    def fix(text, action):
        pre = query if action == "search" else doc
        return text if not isinstance(text, str) or text.startswith(pre) else pre + text
'''
FIX = '''    def fix(text, action):
        if not isinstance(text, str):
            return text
        if action == "search":
            return text if text.startswith(query) else query + text
        title, sep, body = text.partition("\\n")                # a memory may carry its title on its first line
        if sep and len(title) <= 200 and "title: none" in doc:
            return doc.replace("title: none", "title: " + title) + body
        return text if text.startswith(doc) else doc + text
'''
PROMPTS_CODE = '''# Local addition: some embedding models expect a fixed prompt in front of stored texts and of queries.
_EMBED_PROMPTS = {"embeddinggemma": ("title: none | text: ", "task: search result | query: ")}


def _add_embedding_prompts(client):
    model = str(getattr(client.embedding_model.config, "model", "") or "")
    doc, query = next((v for k, v in _EMBED_PROMPTS.items() if model.startswith(k)), ("", ""))
    if not (doc or query):
        return
    embed, embed_batch = client.embedding_model.embed, client.embedding_model.embed_batch

''' + FIX + '''
    def embed_one(text, memory_action=None, *a, **k):
        return embed(fix(text, memory_action), memory_action, *a, **k)

    def embed_many(texts, memory_action=None, *a, **k):
        return embed_batch([fix(t, memory_action) for t in texts], memory_action, *a, **k)

    client.embedding_model.embed, client.embedding_model.embed_batch = embed_one, embed_many


'''
RERANK_ANCHOR = "# Local addition: some embedding models expect a fixed prompt in front of stored texts and of queries.\n"
RESULTS_END = '                    "score": score,\n                })\n'
RERANK_CALL = "\n            from app.utils.memory import rerank_memories\n            results = rerank_memories(query, results)[:10]\n"
RERANK_CODE = '''# Local addition: the order of search results for a chat app. A note's second and later memories are pushed down a
# little, so one long note cannot fill the list; project logs are lifted when the question asks what changed last,
# and index notes a little on every question and more when it asks for an overview or for the work in progress.
# Top-level index notes (projects index, vault home, standards router) get a little more than a project's own.
# openmemory-sync.py (rerank) does the same so that the evaluation sees what a chat app sees: change both together.
import re as _re

_RECENT = _re.compile(r"\\b(last|latest|lately|recent|recently|newest|what's new|whats new)\\b", _re.I)
_OVERVIEW = _re.compile(r"\\b(overview|rundown|big picture|full picture|everything|all (of )?my|list (of )?all|in[- ]flight|in[- ]progress|ongoing|underway|on my plate)\\b", _re.I)
_SAME_NOTE, _RECENT_LOG, _OVERVIEW_INDEX, _INDEX_ALWAYS, _ROOT_INDEX = 0.05, 0.05, 0.08, 0.01, 0.03


def rerank_memories(query, results):
    recent = bool(_RECENT.search(query or ""))
    overview = bool(_OVERVIEW.search(query or ""))

    def note(r):
        text = r.get("memory") or ""
        i = text.rfind("(source: ")
        return text[i:].strip() if i >= 0 else ""

    left, out, seen = list(results), [], {}
    while left:
        def value(r):
            n = note(r)
            lift = _RECENT_LOG if recent and n.endswith("/Log.md)") else 0
            if n.endswith(("_Index.md)", "000-Home.md)")):
                lift += _OVERVIEW_INDEX if overview else _INDEX_ALWAYS
                lift += _ROOT_INDEX if n.count("/") <= 1 else 0
            again = 0 if not n or n.endswith("OpenMemory-Seed.md)") else seen.get(n, 0)
            return (r.get("score") or 0) + lift - _SAME_NOTE * again
        best = max(left, key=value)
        left.remove(best)
        seen[note(best)] = seen.get(note(best), 0) + 1
        out.append(best)
    return out


'''
# What the chat app is told about the search tool. Without this it rewrites the question into a few keywords.
SEARCH_HELP = ("Search the user's stored memories: short notes about their projects, standards, profile and recent work, each ending with the note it came from. Call this every time the user asks anything. Pass the user's question as the query, in full and in their own words. Do not shorten it to keywords and do not add terms the user did not use: the search matches meaning, and the user's own wording works best.")
# Changes to an earlier local patch: applied where that patch is already in place, skipped otherwise.
UPGRADES = [
    ("api/app/utils/memory.py", FIX_OLD, FIX, "the first line of a memory is embedded as its title (embeddinggemma has a title slot)"),
    ("api/app/mcp_server.py", "top_k=10,", "top_k=40,", "search_memory fetches 40 results so it can reorder them"),
    ("api/app/mcp_server.py", 'description="Search through stored memories. This method is called EVERYTIME the user asks anything."',
     'description="' + SEARCH_HELP + '"',
     "search_memory tells the chat app to pass the question as asked (apps otherwise shorten it to keywords, which finds less)"),
]
# A local block whose text changed: what stands between its first line and the next block is replaced.
BLOCKS = [
    ("api/app/utils/memory.py", "# Local addition: the order of search results", RERANK_ANCHOR, RERANK_CODE,
     "order of search results updated (index notes are lifted for questions that ask for an overview or for the work in progress; top-level indexes get a little more)"),
]
PATCHES = [
    ("api/app/utils/memory.py", "def get_memory_client(custom_instructions: str = None):\n",
     PROMPTS_CODE + "def get_memory_client(custom_instructions: str = None):\n", "embedding prompts for models that need them (embeddinggemma)"),
    ("api/app/utils/memory.py", "                _memory_client = Memory.from_config(config_dict=config)\n",
     "                _memory_client = Memory.from_config(config_dict=config)\n                _add_embedding_prompts(_memory_client)\n",
     "apply the embedding prompts when the memory client is created"),
    ("api/requirements.txt", "mem0ai>=0.1.92", "mem0ai==2.0.14",
     "pin mem0ai to the last release before the archive date"),
    ("api/main.py", "import datetime\n", "import datetime\nimport os\n", "import os (for CORS_ORIGINS)"),
    ("api/main.py", 'allow_origins=["*"],',
     'allow_origins=[o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(",")],',
     "browser access only from the local dashboard (the API has no login)"),
    ("api/app/utils/categorization.py", "import logging\n", "import logging\nimport os\n", "import os (for CATEGORIZATION_MODEL)"),
    ("api/app/utils/categorization.py", 'model="gpt-4o-mini",', 'model=os.environ.get("CATEGORIZATION_MODEL", "gpt-4o-mini"),',
     "category tagging uses the local model"),
    ("api/app/utils/categorization.py", "def get_categories_for_memory(memory: str) -> List[str]:\n",
     'def get_categories_for_memory(memory: str) -> List[str]:\n    if os.environ.get("CATEGORIZATION_MODEL", "").lower() == "off":\n        return []\n',
     "CATEGORIZATION_MODEL=off disables category tagging"),
    ("api/requirements.txt", "mcp[cli]>=1.25.4\n", "mcp[cli]>=1.25.4,<2\n", "mcp 2.x renamed the server API this code imports"),
    ("api/app/mcp_server.py", "limit=10,", "top_k=40,", "search_memory (the chat-app tool) used an argument name mem0 2.x dropped; it fetches 40 and returns the best 10 after reordering"),
    ("api/app/utils/memory.py", RERANK_ANCHOR, RERANK_CODE + RERANK_ANCHOR,
     "order of search results: repeats from one note are pushed down, project logs are lifted for questions about the latest change"),
    ("api/app/mcp_server.py", RESULTS_END, RESULTS_END + RERANK_CALL, "search_memory reorders its results (rerank_memories) and returns ten"),
    ("api/app/mcp_server.py", "memory_client.get_all(user_id=uid)", 'memory_client.get_all(filters={"user_id": uid}, top_k=25)',
     "list_memories used an argument mem0 2.x dropped; capped at 25 so a chat app is not flooded (search is the normal route)"),
    ("api/Dockerfile", "RUN pip install -r requirements.txt",
     "RUN pip install --default-timeout=180 --retries 10 uv && UV_HTTP_TIMEOUT=300 uv pip install --system --exclude-newer " + AS_OF + " -r requirements.txt",
     "dependencies are resolved as they were on the archive date (upstream pins almost nothing, and newer releases break it); long timeouts for slow connections"),
]


def say(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def run(cmd, cwd=None, check=True, quiet=False):
    say("$ " + (cmd if isinstance(cmd, str) else " ".join(cmd)))
    r = subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if not quiet and r.stdout.strip():
        print("\n".join(r.stdout.strip().splitlines()[-25:]), flush=True)
    if check and r.returncode != 0:
        sys.exit(f"FAILED ({r.returncode}): {cmd}")
    return r


def http(method, url, body=None, timeout=120):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode()
            return r.status, (json.loads(raw) if raw.strip().startswith(("{", "[")) else raw)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")[:300]
    except Exception as e:
        return 0, f"{type(e).__name__}: {e}"


def apply_patches(root):
    done = []
    for rel, old, new, why in UPGRADES:
        f = root / rel
        s = f.read_text()
        if old in s:
            f.write_text(s.replace(old, new))
            done.append(f"- `{rel}`: {why}")
    for rel, start, end, code, why in BLOCKS:
        f = root / rel
        s = f.read_text()
        i, j = s.find(start), s.find(end)
        if 0 <= i < j and s[i:j] != code:
            f.write_text(s[:i] + code + s[j:])
            done.append(f"- `{rel}`: {why}")
    for rel, old, new, why in PATCHES:
        f = root / rel
        s = f.read_text()
        if new in s:
            continue
        if s.count(old) != 1:
            sys.exit(f"Cannot patch {rel}: expected text not found exactly once ({old!r}). Upstream changed; review by hand.")
        f.write_text(s.replace(old, new))
        done.append(f"- `{rel}`: {why}")
    return done


def fetch_source():
    if (DEST / "api" / "main.py").exists():
        say(f"{DEST} exists: keeping it")
        return None
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="openmemory-src-"))
    run(["git", "clone", "--depth", "1", SRC, str(tmp / "repo")], quiet=True)
    commit = run(["git", "-C", str(tmp / "repo"), "log", "-1", "--format=%H %cs"], quiet=True).stdout.strip()
    src = tmp / "repo" / "openmemory-archive"
    if not (src / "api" / "main.py").exists():
        sys.exit("openmemory-archive/ not found in the repository; the layout changed. Stop and review by hand.")
    shutil.copytree(src, DEST)
    shutil.rmtree(tmp, ignore_errors=True)
    say(f"copied archive snapshot {commit} to {DEST}")
    return commit


def configure_files(commit):
    done = apply_patches(DEST)
    dc = DEST / "docker-compose.yml"
    want = COMPOSE.replace("__USER__", USER).replace("__EMBEDDER__", EMBEDDER)
    if dc.read_text() != want:
        up = DEST / "docker-compose.upstream.yml"
        if not up.exists():
            shutil.copy2(dc, up)
        dc.write_text(want)
        done.append("- `docker-compose.yml`: replaced (upstream copy kept as `docker-compose.upstream.yml`)")
    env = DEST / "api" / ".env"
    if not env.exists():
        env.write_text(ENV.replace("__USER__", USER).replace("__OLLAMA__", OLLAMA_IN_DOCKER).replace("__LLM__", LLM).replace("__EMBEDDER__", EMBEDDER))
        done.append("- `api/.env`: created (local settings, no real key)")
    notes = DEST / "NOTES-local.md"
    if done or not notes.exists():
        head = "" if notes.exists() else ("# Local OpenMemory install\n\nInstalled by `_System/tools/openmemory-install.py` from the vault. "
                                         f"Source: {SRC} `openmemory-archive/`" + (f" at {commit}" if commit else "") + ". Upstream is archived and gets no fixes.\n\n## Local changes\n")
        with notes.open("a") as fh:
            fh.write(head + "".join(f"{line}  ({time.strftime('%Y-%m-%d')})\n" for line in done))
    say(f"files configured ({len(done)} changes)")
    return any("`api/app/" in line or "`api/main.py" in line for line in done)


def ensure_models():
    have = run("ollama list", quiet=True, check=False).stdout
    for m in (LLM, EMBEDDER):
        if m.split(":")[0] not in have:
            run(["ollama", "pull", m], quiet=True)
            say(f"pulled {m}")
        else:
            say(f"model present: {m}")


def start(code_changed=False):
    services = ["mem0_store", "openmemory-mcp"] + ([] if NO_UI else ["openmemory-ui"])
    have = run(["docker", "image", "ls", "--format", "{{.Repository}}:{{.Tag}}"], quiet=True).stdout.split()
    stamp = DEST / ".built-from"                                # the patched inputs the images were built from
    inputs = "".join((DEST / rel).read_text() for rel in ("api/requirements.txt", "api/Dockerfile"))
    fresh = stamp.exists() and stamp.read_text() == inputs and all(f"{name}:local" in have for name in services[1:])
    if fresh and "--rebuild" not in sys.argv:
        say("images are up to date: not rebuilding (pass --rebuild to force)")
    else:
        for attempt in (1, 2, 3):                               # a slow connection can time out mid-download; the cache keeps what finished
            if run(["docker", "compose", "build"] + services[1:], cwd=DEST, check=attempt == 3).returncode == 0:
                break
            say(f"build attempt {attempt} failed; retrying")
        stamp.write_text(inputs)
    run(["docker", "compose", "up", "-d", "--no-build"] + services, cwd=DEST)
    if code_changed:                                            # the API code is mounted from ./api and loaded once at start
        run(["docker", "compose", "restart", "openmemory-mcp"], cwd=DEST)
    for _ in range(90):
        if http("GET", API + "/openapi.json", timeout=5)[0] == 200:
            say("API is up")
            return
        time.sleep(2)
    run(["docker", "compose", "logs", "--tail", "60", "openmemory-mcp"], cwd=DEST, check=False)
    sys.exit("API did not come up on :8765")


def configure_server():
    cfg = {"openmemory": {"custom_instructions": None},
           "mem0": {"llm": {"provider": "ollama", "config": {"model": LLM, "temperature": 0.1, "max_tokens": 2000, "ollama_base_url": OLLAMA_IN_DOCKER}},
                    "embedder": {"provider": "ollama", "config": {"model": EMBEDDER, "ollama_base_url": OLLAMA_IN_DOCKER}},
                    "vector_store": {"provider": "qdrant", "config": {"collection_name": "openmemory", "host": "mem0_store", "port": 6333, "embedding_model_dims": DIMS}}}}
    def put_config():                                           # the archive's PUT /config/ handler saves nothing; the per-section ones work
        for part in ("llm", "embedder", "vector_store"):
            st, out = http("PUT", f"{API}/api/v1/config/mem0/{part}", cfg["mem0"][part])
            if st != 200:
                sys.exit(f"could not save {part} config: HTTP {st} {out}")

    put_config()
    say("server config saved (llm, embedder, vector_store)")
    st, col = http("GET", QDRANT + "/collections/openmemory")
    if st == 200:
        size = col["result"]["config"]["params"]["vectors"].get("size")
        points = col["result"].get("points_count", 0)
        say(f"qdrant collection: {size} dims, {points} points")
        if size != DIMS and not points:
            http("DELETE", QDRANT + "/collections/openmemory")
            put_config()
            say("empty collection had the wrong size; removed so it is recreated at 768")
        elif size != DIMS:
            sys.exit(f"collection has {points} memories at {size} dims, but the embedder gives {DIMS}. Not touching it; fix by hand.")


def smoke():
    t = time.time()
    st, out = http("POST", API + "/api/v1/memories/", {"user_id": USER, "text": "OpenMemory install smoke test: this memory is deleted right after it is written.",
                                                      "infer": False, "app": "install-check"}, timeout=180)
    took = time.time() - t
    if st != 200 or not isinstance(out, dict) or "id" not in out:
        run(["docker", "compose", "logs", "--tail", "60", "openmemory-mcp"], cwd=DEST, check=False)
        sys.exit(f"smoke test failed: HTTP {st} {out}")
    st2, col = http("GET", QDRANT + "/collections/openmemory")
    size = col["result"]["config"]["params"]["vectors"].get("size") if st2 == 200 else "?"
    say(f"smoke test: memory written in {took:.1f}s, vector size {size}")
    st4, _ = http("DELETE", API + "/api/v1/memories/", {"memory_ids": [out["id"]], "user_id": USER})
    say(f"smoke memory deleted: HTTP {st4}")
    if took > 8:
        say("NOTE: that write was slow. The first one loads the embedding model; later writes should take about a second.")


if __name__ == "__main__":
    say(f"OpenMemory local install for user id '{USER}' into {DEST}")
    for tool in ("docker", "ollama", "git"):
        if not shutil.which(tool):
            sys.exit(f"{tool} is not installed")
    if run("docker info", quiet=True, check=False).returncode != 0:
        sys.exit("Docker is not running. Start Docker Desktop and run this again.")
    commit = fetch_source()
    code_changed = configure_files(commit)
    ensure_models()
    start(code_changed)
    configure_server()
    smoke()
    run(["docker", "compose", "ps", "--format", "table {{.Service}}\t{{.Status}}\t{{.Ports}}"], cwd=DEST, check=False)
    say("DONE. Dashboard http://localhost:3000 · MCP (SSE) " + f"{API}/mcp/<client>/sse/{USER}")
