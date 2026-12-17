"""
Scores a run and counts where things broke.
Usage:   python scripts/score.py strict     (or loose)

Reads:   results/answers_<mode>.json   (answers, saved by their code)
         results/log_<mode>.txt        (everything printed during the run)
Writes:  results/summary_<mode>.txt

WHAT IT COUNTS, AND WHY
  accuracy          same rule as their code: numbers within 10%, names
                    must match after lowercasing and removing punctuation.
                    This is the number to compare with the paper's 89.38%.
  math calls        how many times the math tool started
                    (log line "Entering new LLMMathChain chain")
  math failures     math calls that never finished (no "Finished chain").
                    Counted this way because each failure's error text is
                    printed TWICE in the log (once as the tool output, once
                    inside the join prompt), so counting the error text
                    would double count.
  empty searches    searches that returned no Wikipedia text
  lucky correct     questions scored RIGHT even though NO math call finished.
                    These show the score can be right without the tools working.

HOW THE LOG IS SPLIT BY QUESTION
  Their code prints one line "<answer> <> <label>" at the end of each question
  (run_llm_compiler.py line 215). We cut the log at those lines.
"""

import json
import re
import string
import sys

mode = sys.argv[1] if len(sys.argv) > 1 else "strict"
answers = json.load(open(f"results/answers_{mode}.json"))
log = open(f"results/log_{mode}.txt", errors="ignore").read()


# Their scoring, copied from LLMCompiler src/utils/evaluation_utils.py
def normalize_answer(s):
    s = s.lower()
    s = "".join(ch for ch in s if ch not in set(string.punctuation))
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def compare_answer(answer, label):
    try:
        label_num = float(label)
    except ValueError:
        return normalize_answer(answer) == normalize_answer(label)
    try:
        return label_num * 0.9 < float(answer) < label_num * 1.1
    except ValueError:
        return False


# Cut the log into one chunk per question
chunks = re.split(r"\n[^\n]* <> [^\n]*\n", log)

ids = list(answers.keys())
rows = []
for i, qid in enumerate(ids):
    a = answers[qid]
    chunk = chunks[i] if i < len(chunks) else ""
    math_calls = chunk.count("Entering new LLMMathChain chain")
    finished = chunk.count("Finished chain")
    math_fails = math_calls - finished
    empty_search = len(re.findall(r"Context:\n\s*\n\s*\nQuestion:", chunk))
    correct = compare_answer(a["answer"], a["label"])
    lucky = correct and math_calls > 0 and finished == 0
    rows.append(dict(id=qid, correct=correct, math_calls=math_calls,
                     math_fails=math_fails, empty_search=empty_search, lucky=lucky))

total = len(rows)
right = sum(r["correct"] for r in rows)
lines = [
    f"mode: {mode}",
    f"questions: {total}",
    f"accuracy: {right}/{total} = {100 * right / max(total, 1):.1f}%   (paper: 89.38%)",
    f"math calls: {sum(r['math_calls'] for r in rows)}",
    f"math failures: {sum(r['math_fails'] for r in rows)}",
    f"empty searches: {sum(r['empty_search'] for r in rows)}",
    f"lucky correct (right answer, no math call finished): {sum(r['lucky'] for r in rows)}",
    "",
    "wrong answers (id | label | answer):",
]
for r in rows:
    if not r["correct"]:
        a = answers[r["id"]]
        lines.append(f"  {r['id']} | {a['label']} | {a['answer']}")

open(f"results/summary_{mode}.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
