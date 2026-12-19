"""Prompt A/B Evaluation: Streamlit UI."""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

import ui
from llm import MODEL, find_key
from evaluation import load, run_case, scoreboard

ui.setup("Prompt A/B Evaluation", ":material/compare_arrows:")
DATA = Path(__file__).parent / "data"
setup = json.loads((DATA / "setup.json").read_text(encoding="utf-8"))
COLORS = {"Prompt A": "#2F54EB", "Tie": "#CBD5E1", "Prompt B": "#0F766E"}

with st.sidebar:
    ui.brand("Prompt A/B Evaluation", "Evidence-based prompt decisions.")
    st.write("")
    key = st.text_input("Gemini API key", type="password", help="Optional. Without a key, a recorded evaluation is shown.") or find_key()
    st.markdown(ui.tag(f"Gemini · {MODEL}") if key else ui.tag("Recorded evaluation", "neutral"), unsafe_allow_html=True)
    ui.section("Methodology")
    st.markdown("<span class='ui-muted'>1. Both prompts respond to every test input.<br>"
                "2. An LLM judge compares the two responses against the rubric, then again with their order reversed.<br>"
                "3. A prompt wins a case only if both judgements agree; otherwise the case is recorded as a tie.<br><br>"
                "Reversing the order controls for position bias, the tendency of LLM judges to favour the first response.</span>",
                unsafe_allow_html=True)

ui.header("Product toolkit", "Prompt A/B Evaluation",
          "Compare two prompt variants on a fixed test set with a position-controlled LLM judge, "
          "and review win rate, response length and latency before shipping a change.")
st.markdown(f"**Task:** {setup['task']}")

a_col, b_col = st.columns(2, gap="large")
prompt_a = a_col.text_area("Prompt A", setup["prompt_a"], height=190, help="Use {input} where the test input is inserted.")
prompt_b = b_col.text_area("Prompt B", setup["prompt_b"], height=190)
rubric = st.text_area("Evaluation rubric", setup["rubric"], height=110)
with st.expander(f"Test set ({len(setup['inputs'])} inputs)"):
    inputs = st.data_editor(pd.DataFrame({"input": setup["inputs"]}), num_rows="dynamic", width="stretch", hide_index=True,
                            column_config={"input": st.column_config.TextColumn("Input", width="large")})["input"].dropna().tolist()

run = st.button(f"Run evaluation ({len(inputs)} inputs)", type="primary", icon=":material/play_arrow:", disabled=not (key and inputs))
if not key:
    st.caption("Add an API key to run a new evaluation. The results below are from a recorded run of the prompts shown.")

if run:
    cases, bar = [], st.progress(0.0, "Running evaluation...")
    try:
        for i, text in enumerate(inputs, 1):
            cases.append(run_case(text, prompt_a, prompt_b, rubric, key))
            bar.progress(i / len(inputs), f"Evaluated {i} of {len(inputs)}")
        st.session_state.cases, st.session_state.recorded = cases, False
    except Exception as exc:
        st.error(f"Evaluation stopped at input {len(cases) + 1} ({type(exc).__name__}).")

if "cases" not in st.session_state:
    st.session_state.cases, st.session_state.recorded = load(DATA / "sample_run.json")[1], True

cases = st.session_state.cases
board = scoreboard(cases)
ui.section("Results" + (" · recorded run" if st.session_state.recorded else ""))

n = board["cases"]
champ = {"A": "Prompt A", "B": "Prompt B", "tie": "No clear winner"}[board["champion"]]
cols = st.columns(4)
for col, label, value, note in [
    (cols[0], "Preferred variant", champ, f"{n} test inputs"),
    (cols[1], "Prompt A win rate", f"{board['win_rate']['A']:.0%}", f"{board['avg_words']['A']:.0f} words avg · {board['avg_latency']['A']:.1f}s"),
    (cols[2], "Prompt B win rate", f"{board['win_rate']['B']:.0%}", f"{board['avg_words']['B']:.0f} words avg · {board['avg_latency']['B']:.1f}s"),
    (cols[3], "Inconclusive", f"{board['win_rate']['tie']:.0%}", "judgements disagreed"),
]:
    with col, st.container(border=True):
        st.metric(label, value)
        st.caption(note)

segments = [("Prompt A", board["win_rate"]["A"]), ("Tie", board["win_rate"]["tie"]), ("Prompt B", board["win_rate"]["B"])]
bar = "".join(f'<div style="width:{share:.1%};background:{COLORS[name]}" title="{name}: {share:.0%}"></div>' for name, share in segments if share)
legend = " ".join(f'<span style="margin-right:18px"><span style="display:inline-block;width:10px;height:10px;border-radius:2px;'
                  f'background:{COLORS[name]};margin-right:6px"></span>{name} {share:.0%}</span>' for name, share in segments)
st.markdown(f'<div style="display:flex;height:14px;border-radius:7px;overflow:hidden;margin:8px 0 10px">{bar}</div>'
            f'<div class="ui-muted">{legend}</div>', unsafe_allow_html=True)

ui.section("Case detail")
LABEL = {"A": "Prompt A", "B": "Prompt B", "tie": "Tie"}
for c in cases:
    with st.expander(f"{LABEL[c.winner]}  ·  {c.input}"):
        left, right = st.columns(2, gap="large")
        left.markdown(f"**Prompt A** <span class='ui-muted'>· {c.latency_a:.1f}s</span>", unsafe_allow_html=True)
        left.markdown(c.output_a)
        right.markdown(f"**Prompt B** <span class='ui-muted'>· {c.latency_b:.1f}s</span>", unsafe_allow_html=True)
        right.markdown(c.output_b)
        st.markdown(f"<span class='ui-muted'><b>Judge rationale:</b> {c.reason}</span>", unsafe_allow_html=True)
