# Task 4 - Build your own KB

My knowledge base is about UCSC CSE classes. It has which courses need which prerequisites and which classes two students (me and a made up student, maya) have taken.

Files:
- courses.pl is the knowledge base (20 facts and 4 rules)
- queries.pl runs some test queries in Prolog
- run_kb.py runs the same queries from Python using janus_swi

To run it:

```
swipl queries.pl
pip install janus-swi
python3 run_kb.py
```

Both should print the same results.

The rules:
- requires(C, P) means course C needs P, either directly or through a chain of prereqs
- missing_prereq(S, C, P) means student S hasn't taken prereq P for course C
- can_take(S, C) means S has all the prereqs for C and hasn't taken C yet
- intro_course(C) means C has no prereqs
