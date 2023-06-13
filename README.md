# ai_code_shop

An early-2023 experiment in multi-agent LLM software generation: give a chain of
GPT-3.5/GPT-4 agents a design document, and have them produce a technical design
document, then module names, then abstract interfaces, then per-module designs,
then actual implementations written out as Python files on disk.

All of this was written between roughly April and June 2023, against the OpenAI
completion and chat APIs as they existed at the time. It predates LangChain
agents being widely usable, function calling, structured outputs, and essentially
every framework that later made this kind of thing routine. Everything here —
prompt chaining, work-unit caching, AST-based context management, rate limiting —
is hand-rolled, because in early 2023 there was nothing to hand-roll it with.

This is an archival import of the original working directory. It was never under
version control at the time; the code is preserved as it was last left in June
2023, including the dead ends.

## The idea

The premise was that a single model call can't hold a whole software project in
its head, but a *pipeline* of narrowly-scoped calls might. Each stage takes the
accumulated project state, does one well-defined transformation, and merges its
output back. The hard problem turns out not to be generation — it's context: how
do you tell the agent implementing module 7 just enough about modules 1–6 to
write code that actually links up, without blowing the 4k/8k token budget?

Most of the interesting machinery here is aimed at that question.

## Three generations

The directory contains three successive attempts at the same idea. They were
developed by copying files rather than branching, so all three are present.

### Generation 1 — `ai_code_shop.py`

The original sketch, and the source of the project name. Loads a set of job roles
from `agents.yaml` (Software Developer, Project Manager, Software Architect —
each with goals, tasks, prompts, and input/output artifacts), runs each task
through `text-davinci-002`, writes the results as Markdown artifacts, and commits
them to a GitLab repo so that later agents can pull earlier agents' work.

The Git integration is stubbed out — every `GitAgent` method begins with a bare
`return` — so the "agents collaborate through a shared repo" premise never
actually ran. Roughly 80 lines, and mostly of interest as a statement of intent.

### Generation 2 — `codeMaker.py` → `codeMaker_rev2.py`

The first version that really worked. Thread-pool based, with:

- SQLite checkpointing, so a crashed run could resume instead of re-paying for
  every token
- AST-based splitting and reassembly of generated code, down to class and
  function level
- token counting via `tiktoken` to keep prompts inside the model's window

`codeMaker_rev2_tmpCheckpoint.py` is a mid-edit scratch copy left in place.

The `codeMakerTDD_rev*.txt` files are the design documents for this system,
written by the system's own prompts — the experiment was pointed at itself early
on, and those documents were then fed back in as input.

### Generation 3 — `ai_agents.py` + `powerhouse.py`

Where the work stopped, and by far the most developed. Fully async, built on
`aiohttp` with `aiolimiter` for rate limiting against the per-minute token and
request caps in `config.yaml.gpt3` / `config.yaml.gpt4`.

`ai_agents.py` defines a `WorkUnit` base class and a chain of stages built on it:

| Stage | Job |
| --- | --- |
| `TDDMaker` | design document → technical design document |
| `ModuleNameGenerator` | TDD → canonical module/file names |
| `AbstractInterfacesMaker` / `ModuleAbstractInterfacesMaker` | TDD → interface definitions per module |
| `ModuleTDDMaker` | one TDD → a targeted TDD per module implementer |
| `ModuleImplementer` | interfaces + targeted TDD → implementation |
| `ModuleCodeSplitter` | split code into sections by type, to class/function level |
| `ModuleCodeMethodTargetedSummaryMaker` | per-method summaries of coupled code |
| `ModuleCodeErrorAuditor` | review pass over generated code |
| `ModuleSerializer` | write the result out to `output/` |

Two ideas in here are worth pointing at:

**Source-hash caching.** Each `WorkUnit` hashes its own source code and stores
results in a per-class `<StageName>_history.db`, keyed by that hash plus a hash of
its inputs. Edit a stage's prompt and only that stage re-runs; leave it alone and
its cached result is reused. With GPT-4 at 2023 prices and a pipeline that made
hundreds of calls per run, this was less an optimization than a requirement.

**Targeted context via AST analysis.** `getExternalDependenciesOfMethod` and the
`Spotlight*` functions parse generated code and build a reduced view of a module —
one method shown in full, everything else collapsed to signatures and docstrings —
so an agent editing one function sees the shape of the rest without paying for it
in tokens. This was the main line of attack on the context problem.

`powerhouse.py` is the driver. It runs the chain end to end, and includes a
`ClassWatcher` that SHA-hashes `ai_agents.py` and hot-reloads the module when the
file changes, so stages could be rewritten while a run was in flight — combined
with the caching, this made for a fairly tight edit loop against a slow pipeline.
The test input embedded in `main()` is a design document for a turn-based fantasy
RPG.

## How far it got

The last run was 2023-06-13. It made it through module name generation — the
tail of `ai_agents.log` shows it emitting `main.py, game.py, player.py,
location.py, item.py, enemy.py, quest.py, view.py, controller.py` for the RPG
design — and stopped there. `ModuleAbstractInterfacesMaker_history.db` exists but
holds zero rows, so the interfaces stage was entered and never completed, and no
`output/` directory was ever produced.

Work in progress at the time it was set down:

- `getExternalDependenciesOfMethod` is defined three times in `ai_agents.py`
  (lines 480, 552, 642) — three successive rewrites, only the last one live
- `ModuleCodeErrorAuditor` is commented out of the chain in `powerhouse.py`
- a `TODO` for a feedback loop to iteratively improve the TDD, never built

`calculator.py` is a surviving sample of generated output from an earlier run —
a small, clean, fully type-hinted and docstringed module, which was a genuinely
encouraging result at the time.

## Other files

- **`guiChat.py`** (revs 2–5) — a wxPython chat GUI, used as the front end for
  hand-driving prompts during development
- **`nodeEditor.py`** (revs 2–3) — a wxPython node graph editor, intended for
  wiring agent pipelines visually; never connected to the rest
- **`utilityPrompts.py`** / **`theDecider.py`** — a library of reusable analysis
  prompts (SWOT, feasibility, stakeholders, ROI, risk). `processListRev1.json` is
  the prompt used to generate the list of prompts.
- **`countTokens.py`** — a standalone `tiktoken` CLI, file or paste mode. Still
  useful on its own.
- **`agents.yaml`** — the generation-1 job/goal/task/artifact definitions
- **`tmp.py`** — a scratch experiment in call-graph extraction via `pycg`
- **`'`** — a file literally named with a single apostrophe, an earlier snapshot
  of `ai_agents.py` created by a shell accident. Preserved for authenticity.

## Running it

Not recommended without changes; kept as a historical record. If you want to try:

```
pip install openai pyyaml tiktoken aiohttp aiolimiter wxPython
python3 powerhouse.py
```

Note that this targets the pre-1.0 `openai` Python package and the June 2023 chat
completion API, and names models (`gpt-4`, `gpt-3.5-turbo-16k`,
`text-davinci-002`) that have since changed or been retired.

The API key in `config.yaml`, `config.yaml.gpt3`, and `config.yaml.gpt4` has been
replaced with `sk-XXXX...` placeholder text. The original key was revoked long
ago. `ai_code_shop.py` reads its key from the `OPENAI_API_KEY` environment
variable instead, which is the better pattern of the two.

The included `ai_agents.log` is the transcript of that final June 2023 run. The
larger transcripts from earlier runs are excluded from the repo for size.
