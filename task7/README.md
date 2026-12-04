# Task 7 - Backward chaining

I wrote a backward chaining system for first order logic in Python from scratch. It reads a Prolog style knowledge base and answers queries by starting from the question and working backward through the rules until it hits facts.

Files:
- backward.py is the backward chainer
- kb.pl is my course KB (same one from Task 4 and 5)
- test_backward.py runs 12 test queries and checks the answers

How it works:
- load_kb reads the .pl file and splits it into facts and rules
- unify tries to match two terms and gives back the variable bindings
- rename gives each rule new variable names every time it's used so variables from different rules don't mix up
- prove takes a goal and tries every rule whose head matches it, then tries to prove the rule's body
- prove_all proves a list of goals one by one, passing the bindings along
- for \+ (not), it tries to prove the goal and only succeeds if it can't
- it also builds a proof tree so you can see why it got an answer

To run the tests:

```
python3 test_backward.py
```

To ask your own query:

```
python3 backward.py kb.pl "can_take(maya, C)"
python3 backward.py kb.pl "can_take(maya, C)" --why
```

The --why flag prints the proof for the first answer, like this:

```
can_take(maya, cse30)
  student(maya)
    completed(maya, cse20)
  course(cse30)
  not completed(maya, cse30)
  not missing_prereq(maya, cse30, _)
```

All 12 tests pass and the answers match what SWI-Prolog gives for the same KB.

Limits: it only handles plain values (no lists or nested terms), it has a depth limit of 50 so a left recursive rule (the one that crashed plain Prolog in Task 6) still finishes, but a really long chain of rules could get cut off, and \+ only works right if its variables already have values (same problem as Task 5).
