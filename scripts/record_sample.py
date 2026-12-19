"""Runs the sample test against Gemini and saves it as data/sample_run.json (the offline demo)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import json  # noqa: E402

from llm import MODEL, find_key  # noqa: E402
from evaluation import run_case, save, scoreboard  # noqa: E402

key = find_key()
if not key:
    sys.exit("Set GEMINI_API_KEY first.")
setup = json.loads((ROOT / "data" / "setup.json").read_text(encoding="utf-8"))
setup["model"] = MODEL
cases = []
for text in setup["inputs"]:
    cases.append(run_case(text, setup["prompt_a"], setup["prompt_b"], setup["rubric"], key))
    print(f"{cases[-1].winner:>3}  {text}")
save(ROOT / "data" / "sample_run.json", setup, cases)
print(scoreboard(cases)["wins"])
