#!/bin/bash
# Runs all 113 ParallelQA questions through LLMCompiler's own code.
#
# Usage (from the repo folder):
#   bash scripts/run.sh strict     their exact parser
#   bash scripts/run.sh loose      parser finds ```text anywhere (FIX3)
#   bash scripts/run.sh strict 5   only the first 5 questions, for a test
#
# Why: comparing strict vs loose shows how much of the score depends on the
# model's formatting rather than its reasoning.
#
# Model: gpt-4o. The paper used gpt-4-1106-preview, which OpenAI has retired
# (gpt-4 and gpt-4-turbo are retired too). gpt-4o is the oldest one still live.

MODE=${1:-strict}
N=${2:-}
MODEL=gpt-4o

if [ "$MODE" = "loose" ]; then
  export LOOSE_PARSER=1
else
  unset LOOSE_PARSER
fi

LIMIT=""
if [ -n "$N" ]; then LIMIT="--N $N"; fi

cd LLMCompiler
# Their code skips questions already in the store file, so start clean.
rm -f ../results/answers_${MODE}.json
python run_llm_compiler.py \
  --benchmark_name parallelqa \
  --model_name $MODEL \
  --store ../results/answers_${MODE}.json \
  --logging $LIMIT > ../results/log_${MODE}.txt 2>&1

cd ..
python scripts/score.py $MODE
