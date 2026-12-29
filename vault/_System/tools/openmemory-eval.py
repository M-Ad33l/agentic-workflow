#!/usr/bin/env python3
"""Measure how well memory search answers a fixed list of questions.

  openmemory-eval.py            score every question in _System/openmemory-eval.json against the live store
  openmemory-eval.py -v         also print the first three sources returned for each question

A question passes at rank N when the Nth result is the first one that comes from a note named in its "expect" list.
Chat apps receive the first 10 results, so "found" (top 10) is what decides whether they can answer; top 1 and top 3
say how much noise comes before the right note. Run this before and after changing the embedding model, the prompts or
what the sync loads, and keep the change only if the numbers improve. Add your own questions to the JSON file.
"""
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("openmemory_sync", HERE / "openmemory-sync.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


def source(text):
    i = text.rfind("(source: ")
    return text[i + 9:-1] if i >= 0 else ""


if __name__ == "__main__":
    verbose = "-v" in sys.argv
    questions = json.loads((sync.VAULT / "_System" / "openmemory-eval.json").read_text("utf-8"))["questions"]
    model = sync.server_embedder()
    if not model:
        sys.exit(f"OpenMemory API is not reachable at {sync.API}")
    rows, low = {}, []
    for q in questions:
        srcs = [source(t) for _, t in sync.find(q["q"], 10, model)]
        rank = next((n for n, s in enumerate(srcs, 1) if any(e in s for e in q["expect"])), 0)
        rows.setdefault(q.get("kind", "other"), []).append(rank)
        if verbose or not 1 <= rank <= 3:
            low.append((rank, q["q"], srcs[:3]))
    print(f"embedding model: {model}   questions: {len(questions)}")
    for kind, ranks in rows.items():
        n = len(ranks)
        print(f"  {kind:9} top1 {sum(r == 1 for r in ranks)}/{n}   top3 {sum(1 <= r <= 3 for r in ranks)}/{n}   found (top 10) {sum(r > 0 for r in ranks)}/{n}")
    if low:
        print("\nall questions:" if verbose else "\nquestions whose first right note is below rank 3:")
        for rank, q, srcs in low:
            print(f"  {('rank ' + str(rank)) if rank else 'not found':9}  {q}")
            for s in srcs:
                print(f"               {s}")
