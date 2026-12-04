:- consult(datalog).
:- initialization(main, main).

show(Label, Goal, T) :-
    findall(T, Goal, R0), sort(R0, R),
    format("~w~t~40| ~w~n", [Label, R]).

main :-
    show("Everything cse120 requires:", requires(cse120, P), P),
    show("Courses krish can take:", can_take(krish, C1), C1),
    show("Courses maya can take:", can_take(maya, C2), C2),
    show("Who can take cse101:", can_take(S, cse101), S).
