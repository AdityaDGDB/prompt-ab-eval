# Prompt A/B Evaluation

Compare two prompt variants on a fixed test set with a position-controlled LLM judge.

[![Open the live app](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://prompt-ab-test.streamlit.app)

**Live demo:** [prompt-ab-test.streamlit.app](https://prompt-ab-test.streamlit.app). No sign-in or API key needed.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-app-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![shadcn/ui](https://img.shields.io/badge/shadcn%2Fui-components-18181B?style=flat-square&logo=shadcnui&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-API-8E75B2?style=flat-square&logo=googlegemini&logoColor=white)
![Evaluation](https://img.shields.io/badge/method-LLM--as--judge-2F54EB?style=flat-square)
![Tests](https://img.shields.io/badge/tests-4%20passing-2EA44F?style=flat-square)

![Prompt A/B Evaluation](docs/screenshot.png)

## Overview

Both prompts respond to every input in a test set. An LLM judge compares each pair of responses
against a rubric twice, with the order reversed the second time. A prompt wins a case only if both
judgements agree; otherwise the case is recorded as inconclusive. The report shows the preferred
variant, win rates, average response length, latency and the judge's rationale for every case.

## Why it matters

A prompt change is a product change, yet it is often approved after reading a handful of outputs.
A repeatable evaluation on a fixed test set gives the same discipline as an A/B test: a defined
success criterion, a controlled comparison and a record of the decision.

## Findings from the recorded run

The included run compares a minimal prompt (A) with a constrained, brand-specific prompt (B) for
food delivery push notifications, across eight scenarios.

| Outcome | Cases |
|---|---|
| Prompt B preferred | 5 of 8 |
| Prompt A preferred | 1 of 8 |
| Inconclusive | 2 of 8 |

| | Prompt A | Prompt B |
|---|---|---|
| Average length | 122 words | 20 words |
| Average latency | 4.6 s | 4.6 s |

Case-level review surfaced two rubric gaps:

- Prompt A usually returned several alternative notifications, and in its one win the judge
  credited that variety even though the product needs a single message. The rubric should state
  "exactly one notification".
- Prompt B added details that were not in the event: a "$5 off" offer for a lapsed customer and a
  pound sign on a refund given without a currency. The rubric does not check faithfulness, so the
  judge did not penalise this. A criterion such as "uses only facts from the event" is needed
  before Prompt B ships.

Prompt B is about six times shorter, so it costs less per call at the same latency.

## Methodology

```mermaid
sequenceDiagram
    participant T as Test input
    participant A as Prompt A
    participant B as Prompt B
    participant J as Judge
    T->>A: Generate
    T->>B: Generate
    A-->>J: Response A
    B-->>J: Response B
    J->>J: Compare (A, B) against rubric
    J->>J: Compare (B, A) against rubric
    Note over J: Consistent verdict: win<br/>Otherwise: inconclusive
```

LLM judges tend to favour the response they read first. Evaluating both orders and treating
disagreement as inconclusive controls for that bias; the inconclusive rate also indicates how
decisive the result is.

| Component | File |
|---|---|
| Generation, judging, verdict logic, scoreboard | `evaluation.py` |
| Default task, prompts, rubric and test set | `data/setup.json` |
| Recorded run | `data/sample_run.json` |
| Interface | `app.py`, `ui.py` |

## Getting started

```bash
pip install -r requirements.txt
streamlit run app.py
```

Without an API key the application displays the recorded run. With `GEMINI_API_KEY` set (see below),
prompts, rubric and test set can be edited and a
new evaluation run. Re-record the sample with `python scripts/record_sample.py`.

```bash
python -m unittest discover tests
```

## Deploy on Streamlit Community Cloud

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub and choose **Create app**.
2. Pick this repository, branch `main` and main file `app.py`.
3. Open **Advanced settings > Secrets** and paste your key (the format is in
   `.streamlit/secrets.toml.example`):

   ```toml
   GEMINI_API_KEY = "your-key"
   ```

4. Deploy. Visitors never see or enter the key; the sidebar shows **AI mode** when it is set
   and **Demo mode** when it is not. To change the key later, edit it under the app's
   **Settings > Secrets**.

Locally, put the same line in `.streamlit/secrets.toml` or a `.env` file; both are excluded from Git.

## Roadmap

- Multiple judges from different model families, with majority voting
- Cost per 1,000 calls alongside win rate
- Persisted runs to track prompt versions over time
