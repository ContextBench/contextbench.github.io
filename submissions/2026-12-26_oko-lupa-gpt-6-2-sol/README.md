# Oko + Lupa (opencode) + GPT-6.2 Sol

Agent-systems submission (`system_type: agent`) on the 500 ContextBench tasks.
One run, December 20–21, 2026.

## System

[opencode](https://opencode.ai) is the agent and GPT-6.2 Sol is the LLM.
[Oko](https://github.com/bartlomein/oko) is a local code search tool. It searches the
repository with the issue text when the session starts and puts the code it finds in the
agent's first message. The agent can also call it as a tool (`oko_search`).
[Lupa](https://huggingface.co/bartlomein/lupa-68m) is a 68M-parameter reranker that orders
Oko's results. Oko and Lupa ran on the same machine as the agent.

| Setting | Value |
| --- | --- |
| Agent | opencode 1.18.34 |
| LLM | `openai/gpt-6.2-sol`, medium reasoning effort, other sampling settings at opencode's defaults |
| Oko | commit [`39fa1b9`](https://github.com/bartlomein/oko/commit/39fa1b934e82f6890958557c0df33f44c5708f29) (before the 1.0 release) |
| Lupa | revision [`5e0574b`](https://huggingface.co/bartlomein/lupa-68m/tree/5e0574bc1de314cdfcddb0d3394322b1498a0a89), score mapping `2.0192,14.8244` |
| Tools | read, glob, grep, edit (`apply_patch`), `oko_search`. No shell, no web, no test runs |
| Limit | 900 seconds per task. No session reached it (longest: 570 seconds) |
| Repository | the task's files at its base commit, without the `.git` folder |
| Machine | an Apple-silicon Mac for the agent, an x86-64 Linux server for the tests |

The prompt is `Fix this issue.` followed by the task's `problem_statement`. The agent's
instructions end with ContextBench's own context request, so each session finishes with a
`<PATCH_CONTEXT>` block of files and line ranges (`logs/context-request.md`). Two things
differ from the original request: paths are relative to the repository root, and the block
goes at the end of the final message because this agent has no shell. The exact prompt,
Oko's first message and the instructions for every task are in `trajectories/{id}.input.json`.

## Evaluation and reproduction

**Tasks.** The 500 in `data/selected_500_instances.csv` at
[EuniAI/ContextBench](https://github.com/EuniAI/ContextBench)
`1436c28a8eb95496da4ea69ad458b9f8a8eb7d61`: Verified 174, Multi 156, Poly 116, Pro 54.
The full list is `logs/instance_ids.tsv`. Every metric is divided by 500.

**Agent run.** Install Oko at the commit above, then in each task's repository:

```bash
oko setup --client opencode
opencode run --model openai/gpt-6.2-sol --variant medium "$PROMPT"
```

I ran it through a small private harness that isolates each session and records it. The
harness is not included. `logs/run-config.json` has its settings and the task order.

**Retrieval.** `convert.py` turned the sessions into `logs/cb_preds.jsonl.gz`. It is included
to show the rules and expects my local folder layout. The final context is exactly what the
agent declared in `<PATCH_CONTEXT>`. The steps are what the agent was shown, in order,
starting with Oko's first message. To score it again, from a clone of ContextBench:

```bash
gunzip -k cb_preds.jsonl.gz
python -m contextbench.evaluate --gold data/contextbench_verified.parquet \
  --pred cb_preds.jsonl --cache ./repos --out eval_final.jsonl
```

For these 500 tasks the rows in `contextbench_verified.parquet` and `full.parquet` are identical.

**Pass@1.** Each source benchmark's own harness, on the agent's patch as written:

| Slice | Tasks | Resolved | Harness |
| --- | --- | --- | --- |
| Verified | 174 | 144 | SWE-bench |
| Multi | 156 | 89 | multi-swe-bench `24f493f8` |
| Poly | 116 | 74 | SWE-PolyBench `87ffc60c` |
| Pro | 54 | 10 | SWE-bench_Pro-os `66f92766` |
| **Total** | **500** | **317** | |

The harness code was not edited. My wrapper around it, with a list of what it does
differently, is in `logs/harness/harness-wrapper.tar.gz`.

**Aggregation.** `python3 aggregate.py` rebuilds `results.json` from the logs and prints
`match`. F1 is computed per task and then averaged. Block is the evaluator's `symbol` level.

## Metrics

| Field | Value |
| --- | --- |
| file recall / precision / F1 | 0.7379 / 0.7735 / 0.6949 |
| block recall / precision / F1 | 0.5395 / 0.6859 / 0.5086 |
| line recall / precision / F1 | 0.4302 / 0.6055 / 0.3927 |
| pass_at_1 | 0.634 |
| avg_cost_per_instance | 0.0727 USD |

Cost is calculated from the logged tokens at OpenAI's standard list price ($2.00 input,
$0.10 cached input, $10.00 output per million tokens, reasoning counted as output; checked
December 26, 2026). It is not a billed amount. Lupa runs locally and has no fee. Token counts
per task are in `logs/cost.jsonl`. I did not submit the optional dynamics metrics.

## Failures and retries

- All 500 sessions finished. None was retried, dropped or replaced.
- Two sessions changed nothing and declared an empty context, so they count as unresolved and
  0 for retrieval: `alibaba__fastjson2-2559` and
  `instance_NodeBB__NodeBB-f48ed3658aab7be0f1165d4c1f89af48d7865189-v0495b863a912fbff5749c67e860612b91825407c`.
  `mui__material-ui-24202` also has an empty patch.
- **Restart before the run.** I stopped after the first few sessions because my wording of the
  context request was narrower than ContextBench's. I switched to theirs and started all 500
  again. The set-aside sessions of this system are in `trajectories/set-aside-first-wording/`.
- **One test run repeated.** My 45-minute limit on test containers stopped
  `ponylang__ponyc-4595`, whose reference fix alone takes about 79 minutes. I raised the limit
  to 150 minutes and tested the same patch again. The second result counts. The stopped one is
  in `logs/harness/first-judging-stopped/`.
- **Tasks that fail with the reference fix.** On my server, 7 of the 156 Multi tasks were not
  resolved by their own reference fix. They stay in the 500 and count as judged.

## Disclosures

- **Earlier use of these tasks.** I had run the 174 Verified tasks before, while building Oko
  and in my own SWE-bench Verified tests.
- **Settings.** I chose three Oko settings on a separate set of 100 bugs. 12 of them are also
  in these 500. The settings are: search with the whole issue, use shorter agent
  instructions, and show code before tests. I picked them by which files the agent edited.
- **Search tests.** I also measured Oko's search on public issue sets that share tasks with
  this one.
- **No special cases.** Oko has no rules for single tasks or repositories.
- **Training data.** No ContextBench repository is in Lupa's training data. I checked every
  training row against the repository names and searched the training questions for the
  issue titles. Neither turned up a real match. The issue text of three Verified tasks does appear inside two code pieces
  from other repositories' test files, which were never the right answer. This check does not cover Lupa's base model
  or GPT-6.2 Sol.
- **Gold context and fixes.** The agent, Oko and Lupa never received the gold context, the
  reference patches or the tests. I did not use ContextBench's gold context to tune anything.
- **A second run exists.** I also ran the same agent without Oko and Lupa on the same tasks, to
  compare. It resolved 297 of 500 with a line F1 of 0.3922. That run is not part of this entry.
- **Redactions.** Local folder paths were replaced with neutral ones (`/workspace`, `/session`,
  `/runs`, `/home/user`). I found no credentials. Names and email addresses
  that remain come from the public repositories.

## Artifacts

```text
logs/
  SHA256SUMS                  check with: cd logs && sha256sum -c SHA256SUMS
  instance_ids.tsv            original_inst_id, instance_id, slice, language
  cb_preds.jsonl.gz           patches, declared context and steps
  eval_final.jsonl.gz         ContextBench evaluator output per task
  eval_console.log.gz         ContextBench evaluator console output
  resolution.jsonl            Pass@1 per task
  cost.jsonl                  tokens, tool calls, seconds and cost per task
  run-config.json, context-request.md
  harness/{slice}/{id}.tar.gz what the test harness wrote for the task
  harness/batches/            harness summaries and console logs per batch
trajectories/
  SHA256SUMS
  {id}.input.json             prompt, Oko's first message, instructions
  {id}.events.jsonl.gz        opencode's event stream: messages, tool calls, outputs, tokens
```

Files are named by `original_inst_id`. Each `.tar.gz` holds plain text files; extract one with
`tar xzf`.
