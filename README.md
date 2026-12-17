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
| One failure traced end to end | done (Q1, below) |
| Full 113, loose parser | done: **97/113 = 85.8%** (paper 89.38%) |
| Full 113, their parser | done: **84/113 = 74.3%**, 86% of math calls failed |
| Full 113, strict parser | to do |
| Blame rules applied to failures | to do |
| New questions to test variety | to do |

Findings so far are in [FINDINGS.md](FINDINGS.md).

## Results (full 113, gpt-4o)

```
                                 their parser     loose parser
accuracy                         84/113 = 74.3%   97/113 = 85.8%   paper: 89.38%
math calls                       461              465
math calls that never finished   395  (86%)       56  (12%)
right answers, no math finished  46 of 84         1 of 97
empty searches                   0                0
```

Every math failure in both runs is the same error: `unknown format from LLM`.

**1. One regex costs 13 questions (11.5 points).** Same model, same code,
same questions. Only the parser rule changed.

**2. With their parser, 86% of math calls fail, and the score is still 74%.**
46 of the 84 right answers had no math call finish. 28 of those 46 are
number answers, so join did the arithmetic itself. It could, because the
error message carries the math LLM's whole reply (the number it read and
its reasoning) into join's prompt.

**3. So the score can't tell you which part did the work.** A right answer
might come from the math tool, from join redoing the math, or from a guess
between 2 names. The paper's 8 / 64 / 28 split assumes you can tell.

## Examples from the logs

* **Q13, right with no tool working.** Both math calls failed on format.
  The error text still held "9,200,000 square kilometers" and "260,000
  square kilometers", so join computed 40.97 itself. Label 40.9. Scored right.
* **Q52, right function, wrong input.** Asked for "population of Texas +
  population of Florida", the math LLM wrote `695660 + 170312`. Those are the
  areas. Calculator correct, answer ends as "Insufficient data".
* **Q19, questionable answer key.** "Ratio of the largest ocean to the
  smallest." The key, 7.84, is Atlantic / Arctic. The model said 13.83,
  Pacific / Arctic. The Pacific is the largest ocean, so the model's reading
  is arguably right, and it is scored wrong.

## Thesis

ParallelQA measures the final answer, not the tools. Its score moves 11.5
points on one formatting rule, stays at 74% when 86% of math calls fail, and
marks at least one arguably correct answer wrong. It can give a rough end to
end accuracy. It can't support claims about which component fails, like the
paper's 8 / 64 / 28 split.

A better test would need gold values for every step, an output format the
model can't break (what SynCode does), more than 2 choices for name answers,
and audited answer keys.

## What ParallelQA is

ParallelQA is 113 questions written by the LLMCompiler authors. Each one changes some real facts hypothetically, then asks for a
comparison or a number. Example: "If Mariana Trench was 20% shallower and the
Puerto Rico Trench was 20% deeper, which one would be shallower?"

LLMCompiler answers in four stages:

1. **Planner** (LLM) writes a plan: `search(...)`, `math(...)`, `join()`
2. **Search** pulls the first part of a Wikipedia page
3. **Math tool**: an LLM writes a formula from the text, then a calculator runs it
4. **Join** (LLM) reads the results and gives the answer

Scoring: numbers count as right within 10%. Names must match after lowercasing
and removing punctuation. 40 of 113 answers are names, mostly a pick between 2.

## The math problem, traced through one question

Q1 (Mariana vs Puerto Rico), gpt-4o, their exact parser, search fixed:

1. **Planner** writes `search`, `math`, `search`, `math`, `join`. Fine.
2. **Search** returns the right pages: Mariana "10,935 ± 6 meters", Puerto
   Rico "between 8,376 metres and 8,740 metres". Fine.
3. **Math LLM** replies "To find the depth... The current maximum depth is
   given as 10,935 meters. Therefore, we need to compute:" and then the
   formula. Right number, right idea. Fine.
4. **Parser** requires the reply to *start* with ` ```text `. It starts with
   "To find", so it raises `unknown format from LLM` and the tool output
   becomes ERROR.
5. **Join** gets no numbers, replans once, gets the same thing, and returns
   a blank answer. Scored wrong.

Nothing about the reasoning failed. A formatting rule did. In the paper's
split, this counts as an "executor" failure, the same bucket as reading the
wrong number. With the loose parser the same question comes out right.

The other direction also happens: on Q2 and Q3 every math call failed and
the answers were still scored right, because join can pick between 2 names.

## Roadblocks we hit, in order

1. Their ParallelQA code crashed before question 1 (`tools.py` bug). FIX0.
2. Their model is retired. Switched to gpt-4o.
3. Python 3.13 couldn't install their libraries (numpy 1.x). Dropped to 3.12.
4. Wikipedia blocked their search (403, no User-Agent). FIX1.
5. One tool error froze the whole run. FIX2.
6. Their parser threw out valid formulas. FIX3, optional.
7. Their `evaluate_results.py` crashes without `--do_benchmark`.

Step by step notes with the full trace: `notes/parallelqa_replication_notes.pdf`.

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
* `summary_<mode>.txt`: accuracy, math calls, math calls that never finished,
  empty searches, and "lucky correct" (right answer with no math finished)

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
