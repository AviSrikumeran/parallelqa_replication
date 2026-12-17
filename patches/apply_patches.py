"""
Four small fixes so LLMCompiler's ParallelQA code runs today.
Run from inside the LLMCompiler folder:   python ../patches/apply_patches.py

Every fix is marked "PATCH FIXn" in the file it changes, so anyone can see
exactly what was touched. None of them change their method: prompts, planner,
tools and scoring are all theirs. Running this twice is safe.

FIX0  ParallelQA crashed before the first question.
      configs/parallelqa/tools.py called get_model() with api_key=, which
      get_model() does not accept, and left out model_name, which it requires.

FIX1  Wikipedia search returned 403 (blocked), so every context was empty.
      Wikipedia now rejects requests that don't say who is calling.
      We add a User-Agent header. Environment fix only.

FIX2  One crashed tool froze the whole run forever.
      If a tool raised an error, the task was never marked done, so the join
      step waited forever. Now the error text becomes the tool's output and the
      task is marked done, so that question fails and the run moves on.

FIX3  Their parser only accepts a math reply that STARTS with ```text.
      Newer models write a sentence first, so a correct formula is thrown away.
      OFF by default, so a normal run uses their exact parser.
      Turn on with:   export LOOSE_PARSER=1
      Running both ways measures how many failures are pure formatting.
"""

import sys


def patch(path, old, new, name):
    text = open(path).read()
    if "PATCH " + name in text:
        print(name, "already applied")
        return
    if old not in text:
        sys.exit(name + " failed: run this from inside the LLMCompiler folder")
    open(path, "w").write(text.replace(old, new))
    print(name, "applied")


# FIX0
patch(
    "configs/parallelqa/tools.py",
    """    llm_math_chain = get_model(
        model_type=args.model_type,
        api_key=args.api_key,""",
    """    # PATCH FIX0: original passed api_key= (not accepted) and no model_name (required)
    llm_math_chain = get_model(
        model_type=args.model_type,
        model_name=model_name,""",
    "FIX0",
)

# FIX1 (several call sites in one file, so done by hand)
path = "src/docstore/wikipedia.py"
text = open(path).read()
if "PATCH FIX1" in text:
    print("FIX1 already applied")
else:
    text = text.replace(
        "import aiohttp",
        "import aiohttp\n# PATCH FIX1: Wikipedia blocks requests with no User-Agent\n"
        "WIKI_HEADERS = {'User-Agent': 'LLMCompiler-replication/0.1 (student research)'}",
        1,
    )
    text = text.replace("requests.get(search_url)", "requests.get(search_url, headers=WIKI_HEADERS)")
    text = text.replace("session.get(search_url)", "session.get(search_url, headers=WIKI_HEADERS)")
    open(path, "w").write(text)
    print("FIX1 applied")

# FIX2
patch(
    "src/llm_compiler/task_fetching_unit.py",
    """        if not task.is_join:
            observation = await task()
            task.observation = observation""",
    """        # PATCH FIX2: tool errors used to freeze the run
        if not task.is_join:
            try:
                observation = await task()
            except Exception as e:
                observation = f"ERROR: {e}"
            task.observation = observation""",
    "FIX2",
)

# FIX3
patch(
    "src/chains/llm_math_chain.py",
    """        text_match = re.search(r"^```text(.*?)```", llm_output, re.DOTALL)""",
    """        # PATCH FIX3: default is their exact parser. LOOSE_PARSER=1 finds ```text anywhere
        import os
        pattern = r"```text(.*?)```" if os.environ.get("LOOSE_PARSER") == "1" else r"^```text(.*?)```"
        text_match = re.search(pattern, llm_output, re.DOTALL)""",
    "FIX3",
)
