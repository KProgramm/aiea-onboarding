# Task 5: Logic-LM on my course KB

Reimplementation of **Logic-LM** (Pan et al., *Findings of EMNLP 2023*) using Gemini and SWI-Prolog,
tested on the course prerequisite KB from Task 4.

| Logic-LM stage | Here |
|---|---|
| Problem Formulator | Gemini turns the English question into a Prolog query (JSON: type, query, variable) |
| Symbolic Reasoner | SWI-Prolog runs the query on `courses.pl` |
| Self-Refiner | If Prolog throws an error, the error is sent back to Gemini to fix (up to 3 rounds) |
| Result Interpreter | Rule-based: yes/no or a sorted list |

A **baseline** (Gemini answering directly from the KB text, no solver) runs on the same questions for comparison.

## Files
- `logic_lm.py`: the pipeline + evaluation
- `prolog_engine.py`: small wrapper around janus_swi (falls back to pyswip)
- `courses.pl`: Task 4 KB, plus a `student/1` rule (see below)
- `questions.json`: 10 English questions with gold Prolog queries
- `results.json`: output from my run

## Run
```bash
pip install google-genai janus-swi
export GEMINI_API_KEY=your_key_here
python logic_lm.py           # real run with Gemini
python logic_lm.py --mock    # no API key, tests the pipeline using the gold queries
```
Set `GEMINI_MODEL` to change the model (default `gemini-3.5-flash-lite`).

## KB fix found during this task
`can_take(S, cse101)` returned an unbound variable instead of `krish`. Prolog's `\+` (negation as failure)
doesn't work right when its variable isn't bound yet. Adding `student(S)` as the first goal of `can_take`
binds S before the negations run.
