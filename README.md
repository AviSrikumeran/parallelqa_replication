# Replicating LLMCompiler on ParallelQA

We reran the ParallelQA benchmark from LLMCompiler (Kim et al., ICML 2024,
arXiv 2312.04511) with the authors' own code, to check one thing: does the
score tell you which part of the system worked?

The paper splits its failures into planner 8%, executor 64%, final answer
28%. The paper calls it "a qualitative analysis" and gives no method for
assigning blame. This repo checks
whether the benchmark could ever back up a split like that.

## Short answer

```
                                 strict           loose
                                 (their parser)   (finds formula anywhere)
accuracy                         84/113 = 74.3%   97/113 = 85.8%   paper: 89.38%
math calls                       461              465
math calls that never finished   395  (86%)       56  (12%)
right answers, no math finished  46 of 84         1 of 97
```

Model: gpt-4o (the paper's model is retired). Every math failure in both
runs is the same error: `unknown format from LLM`.

1. **One formatting rule moves the score 11.5 points** (13 questions).
2. **With their parser, 86% of math calls fail and the score is still 74%**,
   because join reads the failed replies and works out the answer itself.
3. **So a right answer doesn't say which part worked**, and the 8 / 64 / 28
   split can't be trusted.

Full write up with the trace and examples: `notes/parallelqa_replication_notes.pdf`.
Every finding with its evidence: [FINDINGS.md](FINDINGS.md).

## How to rerun it

You need: a Mac or Linux machine, [conda](https://docs.conda.io), git, and an
OpenAI API key with a few dollars of credit.

**1. Get this repo**
```
git clone https://github.com/AviSrikumeran/parallelqa_replication.git
cd parallelqa_replication
```

**2. Set everything up** (Python 3.12 environment, libraries, and a check
that our 4 fixes are in place). Takes a few minutes. Safe to run twice.
```
bash scripts/setup.sh
```
It should end with `FIX0 already applied` through `FIX3 already applied`,
then `Setup done`.

**3. Turn on the environment and set your key** (in the terminal only, never
in a file you commit)
```
conda activate llmc
export OPENAI_API_KEY=your_key_here
```

**4. Quick test, 3 questions** (about a minute)
```
bash scripts/run.sh strict 3
```
It prints a summary. If every answer is `ERROR`, your key or model access is
the problem, not the code.

**5. Full runs**
```
bash scripts/run.sh strict
bash scripts/run.sh loose
```
Nothing prints while it runs. Loose took us about 15 minutes, strict about
20 (more failures, so more replanning). Each prints its summary at the end.

**6. Check progress from another terminal** (number of questions done)
```
grep -c " <> " results/log_strict.txt
```

**If a run freezes** (the count stops moving for 5+ minutes), press Ctrl+C,
then continue where it stopped:
```
bash scripts/run.sh strict resume
```

**What each run writes to `results/`**

* `answers_<mode>.json`: every question, the right answer, the model's answer
* `log_<mode>.txt`: everything every stage printed
* `summary_<mode>.txt`: the numbers in the table above, plus every wrong answer

Our own outputs are already in `results/`, so you can compare, or rescore
them without spending anything:
```
python scripts/score.py strict
```

## Their code

Their full code is in this repo, in the `LLMCompiler/` folder. It is their
GitHub repo at commit `a00c9d3` (MIT licensed, their LICENSE file included),
with our 4 fixes already applied and marked `PATCH`.

Every line we changed, as a diff against their original:
`patches/changes_to_their_code.diff`

Browse it directly: https://github.com/SqueezeAILab/LLMCompiler/tree/a00c9d35507507da70e8c637eee64efc8c1857ae

The exact lines this replication is about (links go to their original, unchanged code):

* **The parser rule that rejects Reply B**:
  [src/chains/llm_math_chain.py, line 219](https://github.com/SqueezeAILab/LLMCompiler/blob/a00c9d35507507da70e8c637eee64efc8c1857ae/src/chains/llm_math_chain.py#L219)
* **Where the "unknown format" error is raised**:
  [src/chains/llm_math_chain.py, line 231](https://github.com/SqueezeAILab/LLMCompiler/blob/a00c9d35507507da70e8c637eee64efc8c1857ae/src/chains/llm_math_chain.py#L231)
* **The math tool's prompt**:
  [src/chains/llm_math_chain.py, line 26](https://github.com/SqueezeAILab/LLMCompiler/blob/a00c9d35507507da70e8c637eee64efc8c1857ae/src/chains/llm_math_chain.py#L26)
* **How the math tool is built for ParallelQA** (and the crash, FIX0):
  [configs/parallelqa/tools.py, lines 81 to 87](https://github.com/SqueezeAILab/LLMCompiler/blob/a00c9d35507507da70e8c637eee64efc8c1857ae/configs/parallelqa/tools.py#L81-L87)
* **The extra rules given to the math LLM** (units, no variables):
  [configs/parallelqa/tools.py, line 43](https://github.com/SqueezeAILab/LLMCompiler/blob/a00c9d35507507da70e8c637eee64efc8c1857ae/configs/parallelqa/tools.py#L43)
* **The freeze** (a tool error skips line 122, so join waits forever, FIX2):
  [src/llm_compiler/task_fetching_unit.py, lines 117 to 122](https://github.com/SqueezeAILab/LLMCompiler/blob/a00c9d35507507da70e8c637eee64efc8c1857ae/src/llm_compiler/task_fetching_unit.py#L117-L122)
* **The Wikipedia search with no User-Agent** (FIX1):
  [src/docstore/wikipedia.py, lines 158 to 159](https://github.com/SqueezeAILab/LLMCompiler/blob/a00c9d35507507da70e8c637eee64efc8c1857ae/src/docstore/wikipedia.py#L158-L159)
* **The scoring rule** (numbers within 10%):
  [src/utils/evaluation_utils.py, line 63](https://github.com/SqueezeAILab/LLMCompiler/blob/a00c9d35507507da70e8c637eee64efc8c1857ae/src/utils/evaluation_utils.py#L63)
* **The 113 questions**:
  [datasets/parallelqa_dataset.json](https://github.com/SqueezeAILab/LLMCompiler/blob/a00c9d35507507da70e8c637eee64efc8c1857ae/datasets/parallelqa_dataset.json)
* **The main run script**:
  [run_llm_compiler.py](https://github.com/SqueezeAILab/LLMCompiler/blob/a00c9d35507507da70e8c637eee64efc8c1857ae/run_llm_compiler.py)

In this repo, the patched lines are a few lines lower than in the links,
because of the added `PATCH` comments.

## What matches the paper, and what can't

Same as the paper: their repo at commit `a00c9d3`, their 113 questions, their
prompts, their math tool, their scoring code.

Can't be matched anymore:

* **Model.** The paper used `gpt-4-1106-preview`. OpenAI has retired it, and
  `gpt-4` and `gpt-4-turbo` too. We use `gpt-4o`, the oldest one still live.
* **Wikipedia.** Page text has changed since 2023.
* **Library versions.** Their pins no longer install. We use Python 3.12 and
  the closest versions that do (see `scripts/setup.sh`).

So this is the closest replication possible today, not an exact one.

## What broke, and what we did

Their code would not run as shipped. In the order we hit them:

1. **Crashed before question 1.** `configs/parallelqa/tools.py` passes
   `api_key=` (not accepted) and leaves out `model_name` (required). **FIX0**
2. **Model not found.** Retired. Switched to gpt-4o.
3. **Libraries wouldn't install on Python 3.13.** Their langchain needs numpy
   1.x, which has no Mac build for 3.13. Used Python 3.12.
4. **Wikipedia returned 403.** Their search sends no User-Agent. The code
   doesn't report it, so the math tool just got empty text. **FIX1**
5. **The run froze forever.** One tool error and join waits forever. **FIX2**
6. **Good formulas rejected.** Their parser only accepts a reply that
   *starts* with ` ```text `. **FIX3**, off unless you run `loose`.
7. **Their `evaluate_results.py` crashes** without `--do_benchmark`. We score
   with `scripts/score.py` instead, using their exact scoring rule.

Every fix is marked `PATCH` in the code and explained in
`patches/apply_patches.py`. None change their prompts, planner, tools or
scoring. `strict` uses fixes 0 to 2 only, so it is as close to their setup as
possible. `loose` adds fix 3, only for the comparison.

## What ParallelQA is

113 questions. Per the paper, they were generated by GPT-4 from the
authors' criteria, then labeled by humans. Each one takes real facts,
changes them hypothetically, then asks to compare or compute. The paper says
every question is answerable from the first paragraph of Wikipedia. Example: "If
Mariana Trench was 20% shallower and the Puerto Rico Trench was 20% deeper,
which one would be shallower?"

LLMCompiler answers in four stages:

1. **Planner** (LLM) writes the steps: `search(...)`, `math(...)`, `join()`
2. **Search** pulls the first part of a Wikipedia page
3. **Math tool**: an LLM writes a formula from the text, a calculator runs it
4. **Join** (LLM) reads the results and gives the answer

Scoring (from their code, `src/utils/evaluation_utils.py`): 73 number
answers count as right within 10%. 40 name answers must match after
lowercasing and removing punctuation. Each name question picks among 2 to 5
entities (10 questions each), so a guess has a real chance.

## The math problem, traced through one question

Q1 (Mariana vs Puerto Rico), gpt-4o, strict, from our 3 question test run:

1. **Planner** writes `search`, `math`, `search`, `math`, `join`. Fine.
2. **Search** finds Mariana "10,935 ± 6 meters" and Puerto Rico "between
   8,376 metres and 8,740 metres". Fine.
3. **Math LLM** replies "To find the depth... The current maximum depth is
   given as 10,935 meters. Therefore, we need to compute:" then the formula.
   Right number, right idea. Fine.
4. **Parser** needs the reply to *start* with ` ```text `. It starts with
   "To find", so it raises `unknown format from LLM`.
5. **Join** gets no numbers, replans, gets the same, returns blank. Scored wrong.

The rule that does it, in `src/chains/llm_math_chain.py`:
```
re.search(r"^```text(.*?)```", llm_output, re.DOTALL)
```
The `^` means "at the very start". With `loose`, the same question comes
out right (Puerto Rico 8,740 × 1.2 = 10,488).

Nothing in the reasoning failed. A formatting rule did, and the paper's
split would count it as "executor", the same bucket as reading the wrong
number.

In the full strict run, Q1 came out right, but both of its math calls
failed there too. Join read the error text and answered on its own. So the
same question, with the same failed tools, was scored wrong once and right
once.

## More examples from the logs

* **Q13, right with no tool working (strict).** Both math calls failed. The
  error text still held "9,200,000 square kilometers" and "260,000 square
  kilometers", so join computed 40.97 itself. Label 40.9. Scored right.
* **Q52, right function, wrong input (loose).** Asked for "population of
  Texas + population of Florida", the math LLM wrote `695660 + 170312`.
  Those are the areas. The calculator was right, the answer ended as
  "Insufficient data".
* **Q19, questionable answer key (loose).** "Ratio of the largest ocean to the
  smallest." The key, 7.84, is Atlantic / Arctic. The model said 13.83,
  Pacific / Arctic. The Pacific is the largest ocean, so the model's reading
  is arguably right, and it's scored wrong.
* **Q2, fact not on the page.** With search working, the falcon text returned had no speed in it.
  The model still said "up to 389 km/h", from memory.

## Thesis

ParallelQA measures the final answer, not the tools. Its score moves 11.5
points on one formatting rule, stays at 74% when 86% of math calls fail, and
marks at least one arguably correct answer wrong. It can give a rough end to
end accuracy. It can't support claims about which component fails, so it is
not a good benchmark for testing planning: a bad plan, a formatting rule, a
misread number, a memory answer and a wrong answer key all look the same in
the score.

A better test needs gold values for every step, an output format the model
can't break (what SynCode does, on an open model), name answers that can't
be guessed, and audited answer keys.

## Next

1. Test the SOTERIA paper's benchmark, tau2 bench (airline and retail), the
   same way: rerun it and check what its grader actually looks at
2. Written blame rules on every ParallelQA failure, then hand check a sample
3. Repeat runs (the paper averaged 3) to see how much results move

## Repo layout

```
README.md                  this file
FINDINGS.md                every finding with its evidence
LLMCompiler/               their code at commit a00c9d3, with our fixes marked PATCH
patches/apply_patches.py   the 4 fixes, each explained
patches/changes_to_their_code.diff   every line we changed in their code
scripts/setup.sh           environment, libraries, fixes check
scripts/run.sh             runs the benchmark: strict, loose, test, resume
scripts/score.py           scores a run and counts where it broke
results/                   our answers, logs and summaries for both runs
notes/                     PDF notes on this replication, LLMCompiler, SOTERIA
```
