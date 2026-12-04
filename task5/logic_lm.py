"""Logic-LM (Pan et al., EMNLP Findings 2023) reimplemented on my course KB.

Pipeline, same as the paper:
  1. Problem Formulator  - LLM translates the English question into a Prolog query
  2. Symbolic Reasoner   - SWI-Prolog runs the query on the KB (deterministic)
  3. Self-Refiner        - if Prolog throws an error, send the error back to the LLM to fix
  4. Result Interpreter  - turn Prolog's output into an answer (rule-based here)

Also runs a baseline: the LLM answers the question directly from the KB text,
so I can compare "LLM alone" vs "LLM + solver".

Usage:
  export GEMINI_API_KEY=...        # from aistudio.google.com/apikey
  python logic_lm.py               # run on questions.json
  python logic_lm.py --mock        # no API key: uses the gold queries, tests the pipeline
"""
import argparse
import json
import os
import re
import time
from pathlib import Path

from prolog_engine import PrologEngine

HERE = Path(__file__).parent
KB_PATH = HERE / "courses.pl"
MAX_REFINE_ROUNDS = 3

FORMULATOR_PROMPT = """You translate English questions into SWI-Prolog queries over this knowledge base.

### Knowledge base
{kb}

### Instructions
- Use ONLY predicates that are defined in the knowledge base.
- Course codes and student names are lowercase atoms, e.g. cse101, maya.
- Variables start with an uppercase letter.
- Do not end the query with a period.
- If the question is yes/no, set "type" to "yes_no".
- If the question asks for a list of things, set "type" to "find" and name the variable to collect.

### Examples
Question: Has Krish completed CSE 30?
{{"type": "yes_no", "query": "completed(krish, cse30)"}}

Question: Which courses directly require CSE 20?
{{"type": "find", "query": "prereq(C, cse20)", "variable": "C"}}

### Your turn
Question: {question}
Respond with JSON only."""

REFINE_PROMPT = """Your previous Prolog query failed when it was run.

Question: {question}
Your query: {query}
Prolog error: {error}

Fix the query using only predicates in the knowledge base above. Respond with JSON only, same format."""

BASELINE_PROMPT = """Here is a Prolog knowledge base:
{kb}

Answer the question using only this knowledge base. Do not explain.
- For yes/no questions answer {{"answer": "yes"}} or {{"answer": "no"}}.
- For list questions answer {{"answer": ["item1", "item2"]}} using lowercase atoms like cse101.

Question: {question}
Respond with JSON only."""


# ---------------------------------------------------------------- LLM layer
class GeminiLLM:
    def __init__(self, model=None):
        from google import genai
        self.client = genai.Client()  # reads GEMINI_API_KEY from the environment
        self.model = model or os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

    def chat(self, messages):
        """messages: list of {"role": "user"|"model", "text": str}. Returns JSON dict."""
        from google.genai import types
        contents = [types.Content(role=m["role"], parts=[types.Part(text=m["text"])])
                    for m in messages]
        for attempt in range(5):
            try:
                resp = self.client.models.generate_content(
                    model=self.model,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        temperature=0, response_mime_type="application/json"),
                )
                return parse_json(resp.text)
            except Exception as e:  # rate limits (429) or overloaded model (503): wait and retry
                if any(code in str(e) for code in ("429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE")):
                    print(f"   (Gemini busy, retrying in {15 * (attempt + 1)}s...)")
                    time.sleep(15 * (attempt + 1))
                    continue
                raise
        raise RuntimeError("Gemini is still busy after 5 tries; wait a few minutes and rerun")


class MockLLM:
    """Pretends to be the LLM by returning the gold query. Used to test the pipeline
    without an API key. Breaks the first query on purpose to exercise self-refinement."""
    def __init__(self, questions):
        self.gold = {q["question"]: q["gold"] for q in questions}
        self.broke_once = False

    def chat(self, messages):
        first = messages[0]["text"]
        q = re.search(r"Question: (.*)\n(?:Respond|Your query)", messages[-1]["text"]) \
            or re.findall(r"Question: (.*)", first)
        question = q.group(1) if hasattr(q, "group") else q[-1]
        gold = dict(self.gold[question.strip()])
        if first.startswith("Here is a Prolog"):            # baseline call
            return {"answer": "unknown"}
        if not self.broke_once and len(messages) == 1:      # simulate a bad translation
            self.broke_once = True
            gold["query"] = gold["query"].replace("can_take", "can_enroll")
        return gold


def parse_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    return json.loads(text)


# ------------------------------------------------------------ Logic-LM stages
def run_query(engine, form):
    """Symbolic Reasoner: execute the formulation. Returns (answer, error)."""
    query = form["query"].strip().rstrip(".")
    try:
        if form["type"] == "yes_no":
            return ("yes" if engine.ask(query) else "no"), None
        return engine.find(query, form["variable"]), None
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"


def logic_lm(question, llm, engine, kb_text):
    trace = []
    messages = [{"role": "user",
                 "text": FORMULATOR_PROMPT.format(kb=kb_text, question=question)}]
    form = llm.chat(messages)                                  # 1. formulate
    for round_ in range(MAX_REFINE_ROUNDS + 1):
        answer, error = run_query(engine, form)               # 2. reason
        trace.append({"round": round_, "formulation": form, "error": error})
        if error is None:
            return interpret(answer), trace                    # 4. interpret
        if round_ == MAX_REFINE_ROUNDS:
            break
        messages += [{"role": "model", "text": json.dumps(form)},  # 3. self-refine
                     {"role": "user", "text": REFINE_PROMPT.format(
                         question=question, query=form.get("query"), error=error)}]
        form = llm.chat(messages)
    return "could not execute", trace


def interpret(answer):
    """Result Interpreter (rule-based, like the paper uses for most datasets)."""
    return answer if isinstance(answer, str) else sorted(answer)


def baseline(question, llm, kb_text):
    out = llm.chat([{"role": "user",
                     "text": BASELINE_PROMPT.format(kb=kb_text, question=question)}])
    ans = out.get("answer")
    if isinstance(ans, list):
        return sorted(str(a).lower() for a in ans)
    return str(ans).lower()


# ----------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true", help="test the pipeline without an API key")
    ap.add_argument("--questions", default=HERE / "questions.json")
    args = ap.parse_args()

    questions = json.loads(Path(args.questions).read_text())
    kb_text = KB_PATH.read_text()
    engine = PrologEngine(KB_PATH)
    llm = MockLLM(questions) if args.mock else GeminiLLM()
    print(f"Prolog backend: {engine.backend} | LLM: {'mock' if args.mock else llm.model}\n")

    results, ll_correct, base_correct, refined = [], 0, 0, 0
    for i, q in enumerate(questions, 1):
        gold_answer = interpret(run_query(engine, q["gold"])[0])
        ll_answer, trace = logic_lm(q["question"], llm, engine, kb_text)
        base_answer = baseline(q["question"], llm, kb_text)
        ll_ok, base_ok = ll_answer == gold_answer, base_answer == gold_answer
        ll_correct += ll_ok
        base_correct += base_ok
        refined += len(trace) > 1

        print(f"Q{i}: {q['question']}")
        for t in trace:
            status = "ok" if t["error"] is None else f"ERROR -> {t['error'][:90]}"
            print(f"   round {t['round']}: {t['formulation'].get('query')}   [{status}]")
        print(f"   Logic-LM: {ll_answer} {'✓' if ll_ok else '✗'} | "
              f"LLM alone: {base_answer} {'✓' if base_ok else '✗'} | gold: {gold_answer}\n")
        results.append({"question": q["question"], "gold": gold_answer,
                        "logic_lm": ll_answer, "baseline": base_answer, "trace": trace})
        if not args.mock:
            time.sleep(4)  # stay under the free-tier requests-per-minute limit

    n = len(questions)
    print(f"Logic-LM accuracy:  {ll_correct}/{n}")
    print(f"LLM-alone accuracy: {base_correct}/{n}")
    print(f"Questions that needed self-refinement: {refined}/{n}")
    (HERE / ("results_mock.json" if args.mock else "results.json")).write_text(
        json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
