import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluation import load, run_case, scoreboard, verdict  # noqa: E402


class EvaluationTests(unittest.TestCase):
    def test_win_needs_both_orders_to_agree(self):
        self.assertEqual(verdict("1", "2"), "A")  # A first, then A second
        self.assertEqual(verdict("2", "1"), "B")
        self.assertEqual(verdict("1", "1"), "tie")  # position bias: always picks the first answer
        self.assertEqual(verdict("tie", "2"), "tie")

    def test_run_case_with_fakes(self):
        generate = lambda prompt: "short" if prompt.startswith("B") else "a much longer answer"
        # A consistent judge: always picks whichever position holds the short answer.
        judge = lambda prompt: {"winner": "1" if "Response 1:\nshort" in prompt else "2", "reason": "shorter"}
        case = run_case("x", "A {input}", "B {input}", "shorter is better", "key", generate, judge)
        self.assertEqual(case.winner, "B")
        self.assertEqual(case.output_b, "short")

    def test_recorded_run_loads(self):
        setup, cases = load(ROOT / "data" / "sample_run.json")
        board = scoreboard(cases)
        self.assertEqual(board["cases"], len(setup["inputs"]))
        self.assertEqual(sum(board["wins"].values()), board["cases"])

    def test_app_runs_offline(self):
        from streamlit.testing.v1 import AppTest

        for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
            os.environ.pop(name, None)
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
        at.run()
        self.assertFalse(at.exception)
        self.assertTrue(at.button[0].disabled)
        self.assertEqual(len(at.expander), 9)  # test set + 8 cases


if __name__ == "__main__":
    unittest.main()
