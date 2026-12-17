#!/bin/bash
# Runs all 113 ParallelQA questions through LLMCompiler's own code.
#
# Usage (from the repo folder):
#   bash scripts/run.sh strict          their exact parser
#   bash scripts/run.sh loose           parser finds ```text anywhere (FIX3)
#   bash scripts/run.sh strict 3        only the first 3 questions, as a test
#   bash scripts/run.sh strict resume   continue a run that was stopped
#
# Why two modes: comparing strict vs loose shows how much of the score
# depends on the model's formatting rather than its reasoning.
#
# Model: gpt-4o. The paper used gpt-4-1106-preview, which OpenAI has retired
# (gpt-4 and gpt-4-turbo are retired too). gpt-4o is the oldest one still live.

MODE=${1:-strict}
ARG=${2:-}
MODEL=gpt-4o

# Full paths, so this works even if LLMCompiler is a link to another folder.
REPO="$(pwd)"
RESULTS="$REPO/results"
mkdir -p "$RESULTS"

if [ "$MODE" = "loose" ]; then
  export LOOSE_PARSER=1
else
  unset LOOSE_PARSER
fi

cd LLMCompiler

if [ "$ARG" = "resume" ]; then
  # Their code skips questions already saved in the store file,
  # so keeping the file and appending to the log picks up where it stopped.
  LIMIT=""
  OUT=">>"
else
  # Fresh run: delete old answers, or their code would skip those questions.
  rm -f "$RESULTS/answers_${MODE}.json"
  LIMIT=""
  if [ -n "$ARG" ]; then LIMIT="--N $ARG"; fi
  OUT=">"
fi

CMD="python run_llm_compiler.py --benchmark_name parallelqa --model_name $MODEL \
  --store \"$RESULTS/answers_${MODE}.json\" --logging $LIMIT"
eval "$CMD $OUT \"$RESULTS/log_${MODE}.txt\" 2>&1"

cd "$REPO"
python scripts/score.py $MODE
