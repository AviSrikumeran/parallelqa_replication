# Replicating LLMCompiler on ParallelQA

Goal: rerun the ParallelQA benchmark from LLMCompiler (Kim et al., ICML 2024,
arXiv 2312.04511) with the authors' own code, and check whether its score
actually tells us that the planner and tools worked.

Why: the paper says the planner causes only 8% of failures and the executor
64%, but that split was labeled by hand with no written rules. If the benchmark
can't separate "the tools worked" from "the answer happened to be right", that
split can't be trusted either.

## Status

| Step | State |
|---|---|
| Run their code at all | done, needed 4 small fixes (see `patches/`) |
| 3 question test, strict parser | done: 2/3 right, every math call failed |
| 3 question test, loose parser | done: 3/3 right, math works on some calls |
| Full 113, loose parser | running |
| Full 113, strict parser | to do |
| Blame rules applied to failures | to do |
| New questions to test variety | to do |

Findings so far are in [FINDINGS.md](FINDINGS.md).

## What ParallelQA is

113 made up questions. Each one changes some real facts, then asks for a
comparison or a number. Example: "If Mariana Trench was 20% shallower and the
Puerto Rico Trench was 20% deeper, which one would be shallower?"

LLMCompiler answers in four stages:

1. **Planner** (LLM) writes a plan: `search(...)`, `math(...)`, `join()`
2. **Search** pulls the first part of a Wikipedia page
3. **Math tool**: an LLM writes a formula from the text, then a calculator runs it
4. **Join** (LLM) reads the results and gives the answer

Scoring: numbers count as right within 10%. Names must match after lowercasing
and removing punctuation. 40 of 113 answers are names, mostly a pick between 2.

## What is the same as the paper, and what isn't

Same: their code (fixed commit), their 113 questions, their prompts, their
math tool, their scoring.

Different, and impossible to avoid today:

* **Model.** The paper used `gpt-4-1106-preview`. OpenAI has retired it, and
  `gpt-4` and `gpt-4-turbo` too. We use `gpt-4o`, the oldest one still live.
* **Wikipedia.** Page text has changed since 2023.
* **4 fixes** just to make it run. None change their method.

So this is the closest replication possible today, not an exact one.

## How to rerun it

Needs a Mac or Linux machine, conda, and an OpenAI key.

```
bash scripts/setup.sh
conda activate llmc
export OPENAI_API_KEY=your_key
bash scripts/run.sh strict 3     # quick test, 3 questions
bash scripts/run.sh strict       # all 113, their exact parser
bash scripts/run.sh loose        # all 113, parser finds the formula anywhere
```

Each run writes to `results/`:

* `answers_<mode>.json`: every question, the right answer, the model's answer
* `log_<mode>.txt`: everything every stage printed
* `summary_<mode>.txt`: accuracy, math calls, format failures, empty searches,
  and "lucky correct" (right answer even though every math call failed)

A full run takes 20 to 40 minutes on gpt-4o.

## Repo layout

```
patches/apply_patches.py   the 4 fixes, each explained
scripts/setup.sh           environment + their code + fixes
scripts/run.sh             runs the benchmark, strict or loose
scripts/score.py           scores a run and counts where it broke
results/                   outputs of each run
notes/                     reading notes on LLMCompiler and SOTERIA
```
