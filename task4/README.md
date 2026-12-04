# Task 4: Build Your Own KB

A small Prolog knowledge base of UCSC CSE courses, prerequisites, and what students have completed.

- `courses.pl`: the KB (20 facts, 4 rules)
- `queries.pl`: runs the test queries in SWI-Prolog
- `run_kb.py`: runs the same queries from Python through `janus_swi`

## Run

```bash
swipl queries.pl          # Prolog
pip install janus-swi
python run_kb.py          # Python, should print the same results
```

## Rules

| Rule | Meaning |
|---|---|
| `requires(C, P)` | C needs P, directly or through a chain of prerequisites (recursive) |
| `missing_prereq(S, C, P)` | student S hasn't completed direct prerequisite P of C |
| `can_take(S, C)` | S has every direct prerequisite of C and hasn't taken C yet |
| `intro_course(C)` | C has no prerequisites |
