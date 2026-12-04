prereq(cse30, cse20).
prereq(cse12, cse20).
prereq(cse101, cse30).
prereq(cse101, cse16).
prereq(cse101, cse12).
prereq(cse120, cse101).
prereq(cse130, cse101).

requires(C, P) :- requires(C, X), prereq(X, P).
requires(C, P) :- prereq(C, P).
