"""Prompt A/B Evaluation: a blind comparison of two prompts, judged by an LLM.

The judge sees both answers twice, once in each order. A prompt only wins a case if the
judge picks it both times; otherwise the case is a tie. That removes most position bias.
"""
import json
import time
from dataclasses import asdict, dataclass

JUDGE = """You are a strict, impartial judge. Pick the better response to the task using only this rubric:
{rubric}

Task input: {input}

Response 1:
{first}

Response 2:
{second}

Return JSON: {{"winner": "1" | "2" | "tie", "reason": "one short sentence"}}"""


@dataclass
class Case:
    input: str
    output_a: str
    output_b: str
    latency_a: float
    latency_b: float
    winner: str  # "A", "B" or "tie"
    reason: str


def verdict(first_pass: str, swapped_pass: str) -> str:
    """first_pass judged (A, B); swapped_pass judged (B, A). Win only if both agree."""
    a1 = {"1": "A", "2": "B"}.get(first_pass, "tie")
    a2 = {"1": "B", "2": "A"}.get(swapped_pass, "tie")
    return a1 if a1 == a2 else "tie"


def run_case(text: str, prompt_a: str, prompt_b: str, rubric: str, key: str, generate=None, judge=None) -> Case:
    from llm import ask_json, ask_text

    generate = generate or (lambda p: ask_text(p, key))
    judge = judge or (lambda p: ask_json("You judge AI outputs.", p, key, temperature=0))
    outputs, latency = {}, {}
    for name, prompt in (("A", prompt_a), ("B", prompt_b)):
        start = time.perf_counter()
        outputs[name] = generate(prompt.replace("{input}", text))
        latency[name] = time.perf_counter() - start
    one = judge(JUDGE.format(rubric=rubric, input=text, first=outputs["A"], second=outputs["B"]))
    two = judge(JUDGE.format(rubric=rubric, input=text, first=outputs["B"], second=outputs["A"]))
    winner = verdict(str(one.get("winner")), str(two.get("winner")))
    reason = one.get("reason", "") if winner != "tie" else "Judge changed its mind when the order flipped, or called a tie."
    return Case(text, outputs["A"], outputs["B"], latency["A"], latency["B"], winner, reason)


def scoreboard(cases: list[Case]) -> dict:
    n = len(cases) or 1
    wins = {k: sum(c.winner == k for c in cases) for k in ("A", "B", "tie")}
    return {
        "cases": len(cases),
        "wins": wins,
        "win_rate": {k: v / n for k, v in wins.items()},
        "avg_words": {
            "A": sum(len(c.output_a.split()) for c in cases) / n,
            "B": sum(len(c.output_b.split()) for c in cases) / n,
        },
        "avg_latency": {"A": sum(c.latency_a for c in cases) / n, "B": sum(c.latency_b for c in cases) / n},
        "champion": max(("A", "B"), key=lambda k: wins[k]) if wins["A"] != wins["B"] else "tie",
    }


def save(path, setup: dict, cases: list[Case]) -> None:
    path.write_text(json.dumps({"setup": setup, "cases": [asdict(c) for c in cases]}, indent=2, ensure_ascii=False), encoding="utf-8")


def load(path) -> tuple[dict, list[Case]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["setup"], [Case(**c) for c in data["cases"]]
