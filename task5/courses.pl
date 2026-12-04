% UCSC course knowledge base for AIEA onboarding (Tasks 4+)
% Facts: which courses exist, prerequisites, and what students have completed.

% course(Code).
course(cse20).
course(cse30).
course(cse16).
course(cse12).
course(cse101).
course(cse120).
course(cse130).

% prereq(Course, Prerequisite): Course directly requires Prerequisite.
prereq(cse30, cse20).
prereq(cse12, cse20).
prereq(cse101, cse30).
prereq(cse101, cse16).
prereq(cse101, cse12).
prereq(cse120, cse101).
prereq(cse130, cse101).

% completed(Student, Course).
completed(krish, cse20).
completed(krish, cse30).
completed(krish, cse16).
completed(krish, cse12).
completed(maya, cse20).
completed(maya, cse16).

% --- Rules ---

% student(S): anyone who has completed at least one course.
% (Fix from Task 5: can_take needs S bound before using \+, see README.)
student(S) :- distinct(S, completed(S, _)).

% requires(C, P): C needs P directly or through a chain of prerequisites.
requires(C, P) :- prereq(C, P).
requires(C, P) :- prereq(C, X), requires(X, P).

% missing_prereq(S, C, P): student S has not completed direct prerequisite P of C.
missing_prereq(S, C, P) :- prereq(C, P), \+ completed(S, P).

% can_take(S, C): S has every direct prerequisite of C and has not taken C yet.
can_take(S, C) :- student(S), course(C), \+ completed(S, C), \+ missing_prereq(S, C, _).

% intro_course(C): a course with no prerequisites.
intro_course(C) :- course(C), \+ prereq(C, _).
