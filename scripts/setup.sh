#!/bin/bash
# Sets up everything needed to rerun LLMCompiler on ParallelQA.
# Run once from the repo folder:   bash scripts/setup.sh
#
# Why each step:
#   1. Python 3.12, not 3.13. Their langchain version needs numpy 1.x,
#      and numpy 1.x has no ready made build for 3.13 on a Mac.
#   2. Clone their repo at a fixed commit, so everyone runs the same code.
#   3. Install versions that still work today (their pins no longer install).
#   4. Apply our 3 marked fixes (see patches/apply_patches.py).

set -e

REPO="$(pwd)"

COMMIT=a00c9d35507507da70e8c637eee64efc8c1857ae

# 1. Python 3.12 environment (needs conda). Skipped if it already exists.
eval "$(conda shell.bash hook)"
if ! conda env list | grep -q "^llmc "; then
  conda create -y -n llmc python=3.12
fi
conda activate llmc

# 2. Their code. It is already in this repo (LLMCompiler/, commit a00c9d3
#    with our fixes applied). Only download it if the folder is missing.
if [ ! -d LLMCompiler ]; then
  git clone https://github.com/SqueezeAILab/LLMCompiler.git
  (cd LLMCompiler && git checkout $COMMIT)
fi
cd LLMCompiler

# 3. Libraries
pip install "numpy<2" bs4==0.0.2 langchain==0.2.6 langchain-community==0.2.6 \
  openai==1.3.7 httpx==0.27.2 numexpr tiktoken

# 4. Our fixes. Fix 0 (tools.py) is applied inside the same script.
python "$REPO/patches/apply_patches.py"

echo ""
echo "Setup done. Next:"
echo "  conda activate llmc"
echo "  export OPENAI_API_KEY=your_key"
echo "  bash scripts/run.sh strict"
