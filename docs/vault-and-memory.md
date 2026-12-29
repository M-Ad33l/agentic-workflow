# The vault and the memory

Agents forget everything between sessions. I give them two things: an Obsidian vault that holds what is known, and a local memory server that lets chat apps find it.

![Pipeline from an Obsidian note to an answer in a chat app](images/vault-to-memory.svg)

## The Obsidian vault

Plain Markdown that both of us read and write. Mine has 250 notes across my projects. This repo has a small copy with the same structure: open [vault/](../vault) in Obsidian to use the links and the graph.

![Graph of the sample vault](images/vault-graph.svg)

| Folder | Holds | Who may change it |
|---|---|---|
| `_Standards/` | How work is done well: 14 topics and 9 workflows | Me. Agents propose |
| `Projects/<name>/` | What is true about one project: how to run it, how to reach and test each feature, data model, decisions, issues, runbooks, a log | Agents and me |
| `_Templates/` | The shape of each kind of note | Me |
| `_System/tools/` | The checker and the memory tools | Me |

**Loading little, on purpose.** An agent starts at the [index](../vault/_Standards/_Index.md), which sends it to the two to four notes that fit the work. Reading everything makes agents worse, not better.

**The feature card is the most useful note.** It says how to reach a feature and how to test it, with the exact steps. The verifier agent works from the card alone, so a wrong card gets noticed. [Here is one.](../vault/Projects/example/Features/csv-export.md)

**Notes change with the code.** At the end of a task the `vault-keeper` agent updates the notes the change touched and adds one line to the project's log. If code changed and no note did, a hook asks about it once.

**When a note and the code disagree, the code wins** and the note gets fixed.

## OpenMemory, for apps that can't read files

Claude Code searches the vault directly. A chat app such as Claude Desktop can't, so a local [OpenMemory](https://github.com/mem0ai/openmemory) server gives it recall through MCP. It runs on Ollama, Qdrant and SQLite on my machine, with no cloud key.

[openmemory-sync.py](../vault/_System/tools/openmemory-sync.py) builds the memories from the notes. Each is a short gist that ends with the note it came from, so the app can answer and say where to read more. My store has 445 of them. Nobody writes knowledge into the memory by hand, so there is one source of truth and the store can be rebuilt.

### Making the search good

I treat memory search like any other feature: a fixed list of questions, a score before and after each change, and the change stays only if the score improves. The list has 451 questions.

The most useful finding: a chat app doesn't send what you typed. It shortens your question to a few keywords, and those found less. So I had three models write the queries they would send, tuned on one model's set, and kept the other two back as the check.

| Right note in the top three, of 104 | Before | After |
|---|---|---|
| Full questions | 103 | 104 |
| Keywords, set I tuned on | 96 | 103 |
| Keywords, held back, model 2 | 99 | 103 |
| Keywords, held back, model 3 | 89 | 96 |

What helped:

- The search tool's description now tells the app to pass the question as asked.
- Index notes rise when someone asks for an overview, and logs rise when they ask what changed.
- A few titles now say in plain words what the note is for.

I also tried other prompts for the embedding model, larger boosts and more trigger words. They made other questions worse, so they are not in.

These are search scores on my own notes, measured on 5 December 2026. They say the right note comes back, not that the chat app's final answer is right.

## Trying it

```bash
python3 vault/_System/tools/vault-lint.py                 # check the sample vault
python3 vault/_System/tools/openmemory-sync.py --show 2   # what would be loaded; writes nothing
```

The server is optional. [openmemory-install.py](../vault/_System/tools/openmemory-install.py) sets it up with Docker and Ollama. It installs an archived version that no longer gets fixes, with ports open to your own machine only. The API has no login, so keep it that way.
