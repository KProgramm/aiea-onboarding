course(cse20).
course(cse30).
course(cse16).
course(cse12).
course(cse101).
course(cse120).
course(cse130).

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

student(S) :- distinct(S, completed(S, _)).

requires(C, P) :- prereq(C, P).
requires(C, P) :- prereq(C, X), requires(X, P).

missing_prereq(S, C, P) :- prereq(C, P), \+ completed(S, P).

can_take(S, C) :- student(S), course(C), \+ completed(S, C), \+ missing_prereq(S, C, _).

intro_course(C) :- course(C), \+ prereq(C, _).
