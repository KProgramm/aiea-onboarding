:- consult(courses).

show(Label, Goal, Template) :-
    findall(Template, Goal, Raw), sort(Raw, Results),
    format("~w~t~45| ~w~n", [Label, Results]).

:- initialization(main, main).
main :-
    show("Does cse120 require cse20 (chain)?",   (requires(cse120, cse20) -> X = true ; X = false), X),
    show("Everything cse120 requires:",          requires(cse120, P1), P1),
    show("Courses krish can take now:",          can_take(krish, C1), C1),
    show("Courses maya can take now:",           can_take(maya, C2), C2),
    show("What maya is missing for cse101:",     missing_prereq(maya, cse101, P2), P2),
    show("Intro courses (no prereqs):",          intro_course(C3), C3).
