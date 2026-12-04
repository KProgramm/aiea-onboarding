# Task 6 - Datalog

For this task I picked Datalog. It's basically a smaller version of Prolog. You write facts and rules the same way, but it has some extra restrictions so that every query will always finish.

The main differences from Prolog:

- No function symbols. You can only use simple values like cse101 or maya, not stuff like pair(a, b).
- Every variable in a rule has to show up in a normal (not negated) part of the rule. This is called safety. So something like `can_take(S, C) :- \+ completed(S, C).` isn't allowed because S and C never get a value before the `\+`.
- You can use not (`\+`), but a rule can't depend on its own not.

Prolog answers a question by starting from the question and working backward through the rules. Datalog starts from the facts and keeps making new facts until nothing new comes out. That's pretty much the same thing as the infer loop from Task 3.

## How to run it

You don't need to install anything. SWI-Prolog has something called tabling that makes it act like Datalog. You just add this line at the top of the file:

```prolog
:- table requires/2.
```

## Example 1: left recursion

In loop.pl the requires rule calls itself first:

```prolog
requires(C, P) :- requires(C, X), prereq(X, P).
requires(C, P) :- prereq(C, P).
```

If you run it in normal Prolog:

```
swipl loop.pl
?- requires(cse120, P).
```

it just keeps calling itself and crashes with `Stack limit (1.0Gb) exceeded`.

datalog.pl has the same rule but with the table line at the top. With that it finishes and gives all 5 courses that cse120 needs (cse101, cse30, cse16, cse12, cse20). The order can be different from normal Prolog since tabling builds the answers from the bottom up.

## Example 2: safety

In Task 5, asking `can_take(S, cse101)` gave a weird answer because the `\+` ran before S had a value. Datalog wouldn't even allow that rule. In datalog.pl I put `student(S)` and `course(C)` before the `\+` parts so it's safe:

```prolog
can_take(S, C) :- student(S), course(C), \+ completed(S, C), \+ missing(S, C, _).
```

## Running everything

```
swipl run.pl
```

Output:

```
Everything cse120 requires:              [cse101,cse12,cse16,cse20,cse30]
Courses krish can take:                  [cse101]
Courses maya can take:                   [cse12,cse30]
Who can take cse101:                     [krish]
```

## When to use it

Datalog is good when you have a lot of facts and recursive rules, like prerequisites or family trees, and you want every query to finish. Prolog is better if you need lists or nested terms or more control over how it searches.
