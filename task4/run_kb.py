"""Run the same queries as queries.pl, but from Python.

Uses janus_swi (SWI-Prolog's official Python bridge). Falls back to pyswip
if janus isn't available.
"""
from pathlib import Path

KB = str(Path(__file__).with_name("courses.pl"))

try:
    import janus_swi as janus

    janus.consult(KB)

    def ask(goal):
        """True/False for a yes-or-no query."""
        return janus.query_once(goal)["truth"]

    def all_answers(goal, var):
        """Every value of `var` that makes `goal` true (sorted, no duplicates)."""
        return sorted({sol[var] for sol in janus.query(goal)})

    backend = "janus_swi"
except ImportError:
    from pyswip import Prolog

    prolog = Prolog()
    prolog.consult(KB)

    def ask(goal):
        return bool(list(prolog.query(goal, maxresult=1)))

    def all_answers(goal, var):
        return sorted({str(sol[var]) for sol in prolog.query(goal)})

    backend = "pyswip"

print(f"Backend: {backend}\n")
results = [
    ("Does cse120 require cse20 (chain)?", [str(ask("requires(cse120, cse20)")).lower()]),
    ("Everything cse120 requires:", all_answers("requires(cse120, P)", "P")),
    ("Courses krish can take now:", all_answers("can_take(krish, C)", "C")),
    ("Courses maya can take now:", all_answers("can_take(maya, C)", "C")),
    ("What maya is missing for cse101:", all_answers("missing_prereq(maya, cse101, P)", "P")),
    ("Intro courses (no prereqs):", all_answers("intro_course(C)", "C")),
]
for label, answer in results:
    print(f"{label:<45} [{','.join(answer)}]")
