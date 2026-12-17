# Findings

Each finding says what happened and where the evidence is.

## Full runs (113 questions, gpt-4o)

```
                                 strict           loose
                                 (their parser)   (finds formula anywhere)
accuracy                         84/113 = 74.3%   97/113 = 85.8%   paper: 89.38%
math calls                       461              465
math calls that never finished   395  (86%)       56  (12%)
right answers, no math finished  46 of 84         1 of 97
```

All math failures in both runs are `unknown format from LLM`. No other kind.

**A. Loose parser lands close to the paper.** 85.8% vs 89.38%, with a newer
model and changed Wikipedia text.

**B. Their exact parser drops it to 74.3%.** Net 13 fewer right (11.5 points)
from one regex.

**C. With their parser, 86% of math calls fail.** gpt-4o almost never starts
its reply with ` ```text `.

**D. 46 of the 84 right answers had no math call finish.** 28 of those 46 are
number answers. Join did the arithmetic itself, because the error message
includes the math LLM's full reply, so join still sees the number it read.
The other 18 are name answers, where join can also compare the numbers in
the error text, or guess among the 2 to 5 options.

**E. So a right answer doesn't say which part worked.** It could be the math
tool, join redoing the math from the error text, or a guess. This is exactly
what the paper's hand made 8 / 64 / 28 split can't see.

**F. Even with the loose parser, 56 of 465 calls (12%) never finished**: the
reply had no ` ```text ` block at all. 30 of 113 questions hit at least one.

**G. The 16 loose parser wrong answers:**
* 9 wrong numbers: Q19, 21, 32, 42, 49, 70, 72, 101, 111
* 4 wrong names: Q28, 53, 62, 91
* 2 refusals ("Insufficient data", "cannot be determined"): Q52, 83
* 1 blank: Q112

**Correction.** An earlier version of these notes said 202 format failures
(43%) and 15 lucky answers. That counted each error message, and each one is
printed twice in the log. The fixed `score.py` counts math calls that never
finished instead: 56 (12%) and 1.

## Running their code

**1. The shipped ParallelQA code crashes before the first question.**
`configs/parallelqa/tools.py` calls `get_model()` with `api_key=`, which it
doesn't accept, and without `model_name`, which it requires. Fixed as FIX0.

**2. The model in the paper no longer exists.**
`gpt-4-1106-preview` returns "model has been deprecated". So do `gpt-4` and
`gpt-4-turbo`. The paper can't be rerun as published. We use `gpt-4o`.

**3. Their search tool is silently broken today.**
Wikipedia returns 403 to their requests, because they send no User-Agent.
The code doesn't report this. The math tool just gets an empty "Context:".
Fixed as FIX1.

**4. With empty context, the math LLM answered from memory, or refused.**
Same question, same empty context, two runs:
* Run A: "let's assume the commonly known depth of the Mariana Trench, which
  is approximately 10,994 meters"
* Run B: "the context does not provide this information, I cannot calculate"

So a search failure can be hidden inside a "correct" answer, and the behavior
isn't even consistent between runs.

**5. One failed tool freezes the whole run.**
If a tool raises an error, its task is never marked done, and join waits
forever. Fixed as FIX2.

**6. Their own results script crashes.**
`evaluate_results.py` expects timing stats that only exist with
`--do_benchmark`, so it crashes after printing accuracy.

## What the benchmark measures

**7. Their parser rejects correct formulas.**
The parser only accepts a math reply that starts with ` ```text `. gpt-4o
writes one sentence first. In the 3 question test, all 12 math calls were
rejected ("unknown format"), even though the numbers it read were right
(10,935 m for Mariana, 8,740 m for Puerto Rico).

**8. Right answers with no working tools.**
In that same test, with every math call failed, 2 of 3 answers were still
scored correct. Join just picked a name. Both were picks between 2.
So ParallelQA accuracy can't tell "the tools worked" apart from a guess.

**9. The loose parser fixes some formatting, not all.**
With FIX3 on, the same 3 questions went to 3/3, and the math tool produced
real values (8,740 x 1.2 = 10,488; 900,000 x 3.5 = 3,150,000). Some calls
still failed because the reply had no ` ```text ` block at all.

**10. Not every fact is in the first paragraph.**
ParallelQA says every fact is in Wikipedia's first paragraph, so search can't
fail. But the peregrine falcon text returned had no speed in it. The model
still got the answer, which points back to memory (finding 4).

**11. Some "facts" are ranges.**
Puerto Rico Trench: "between 8,376 metres and 8,740 metres". The math tool has
to pick one, and the choice can flip a comparison.

**12. The same question can pass or fail between runs.**
Q1 failed in our 3 question strict test (blank answer) and passed in the
full strict run. Same model, same code, temperature 0. Both math calls
failed both times. In the full run join answered from the error text anyway.
One run per setting is not enough to trust a single question's result.

**13. The paper's results can't be checked question by question.**
They report only totals (89.38%, and the 8 / 64 / 28 split). No list of which
questions failed, so nobody can compare their failures to a rerun.

## What this means for the 8 / 64 / 28 split

The "executor" bucket (64%) mixes at least four different causes that look the
same in the final score:

* search returned nothing or the wrong text
* the math LLM read the wrong number, or a different end of a range
* the math LLM's formula was right but the parser rejected it
* the math LLM used memory instead of the text

None of these are separated in the paper. Our `score.py` counts the
formatting and empty search cases automatically.

## Next

1. ~~Full 113, strict and loose~~ done: 74.3% and 85.8%.
2. Written blame rules on every failure, then hand check a sample to see if
   the rules agree with a human.
3. Repeat runs (the paper did 3) to see how much results move between runs.
4. New questions: facts not in the first paragraph, 3 or 4 name choices
   instead of 2, new topics. Does accuracy hold?
5. SynCode on the math reply: does it close the 11.5 point gap?
