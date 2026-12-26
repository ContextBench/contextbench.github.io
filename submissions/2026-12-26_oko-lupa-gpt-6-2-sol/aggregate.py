#!/usr/bin/env python3
"""Rebuild results.json from the raw logs in this folder (standard library only).

  python3 aggregate.py          # exit 0 when the rebuilt numbers match results.json
  python3 aggregate.py --write  # overwrite results.json

Every number is a mean over the 500 tasks in logs/instance_ids.tsv.
Retrieval: logs/eval_final.jsonl.gz, final.file / final.symbol (= block) / final.line; recall is the evaluator's
"coverage". F1 is computed per task, then averaged. A task with no final context counts as 0.
Pass@1: logs/resolution.jsonl. Cost: logs/cost.jsonl.
"""
import csv, gzip, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOGS = HERE / "logs"


def f1(m):
    c, p = m["coverage"], m["precision"]
    return 2 * c * p / (c + p) if c + p else 0.0


def main():
    tasks = list(csv.DictReader(open(LOGS / "instance_ids.tsv"), delimiter="\t"))
    n = len(tasks)
    ev = {e["instance_id"]: e.get("final") or {} for e in map(json.loads, gzip.open(LOGS / "eval_final.jsonl.gz", "rt"))}
    solved = {r["original_inst_id"]: r["resolved"] for r in map(json.loads, open(LOGS / "resolution.jsonl"))}
    cost = {r["original_inst_id"]: r["cost_usd"] for r in map(json.loads, open(LOGS / "cost.jsonl"))}
    perf = {}
    for level, name in (("file", "file"), ("symbol", "block"), ("line", "line")):
        got = [m for m in (ev[t["instance_id"]].get(level) for t in tasks) if m]
        perf[name] = {
            "recall": round(sum(m["coverage"] for m in got) / n, 4),
            "precision": round(sum(m["precision"] for m in got) / n, 4),
            "f1": round(sum(map(f1, got)) / n, 4),
        }
    perf["pass_at_1"] = round(sum(solved[t["original_inst_id"]] for t in tasks) / n, 4)
    path = HERE / "results.json"
    current = json.loads(path.read_text())
    rebuilt = {
        "model": current["model"],
        "performance": perf,
        "patterns": {"avg_cost_per_instance": round(sum(cost[t["original_inst_id"]] for t in tasks) / n, 4)},
    }
    if "--write" in sys.argv:
        path.write_text(json.dumps(rebuilt, indent=2) + "\n")
        print("wrote", path)
        return 0
    print("match" if rebuilt == current else f"MISMATCH\nrebuilt   {rebuilt}\ncommitted {current}")
    return 0 if rebuilt == current else 1


if __name__ == "__main__":
    sys.exit(main())
