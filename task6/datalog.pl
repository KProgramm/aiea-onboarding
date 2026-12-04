:- table requires/2.

prereq(cse30, cse20).
prereq(cse12, cse20).
prereq(cse101, cse30).
prereq(cse101, cse16).
prereq(cse101, cse12).
prereq(cse120, cse101).
prereq(cse130, cse101).

completed(krish, cse20).
completed(krish, cse30).
completed(krish, cse16).
completed(krish, cse12).
completed(maya, cse20).
completed(maya, cse16).

course(C) :- prereq(C, _).
course(C) :- prereq(_, C).
student(S) :- completed(S, _).

requires(C, P) :- requires(C, X), prereq(X, P).
requires(C, P) :- prereq(C, P).

missing(S, C, P) :- student(S), prereq(C, P), \+ completed(S, P).
can_take(S, C) :- student(S), course(C), \+ completed(S, C), \+ missing(S, C, _).
