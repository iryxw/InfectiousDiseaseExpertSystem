% Синтетические технические примеры; не клинические случаи и не оценка точности.
:- encoding(utf8).
:- ensure_loaded('../knowledge/rules.pl').

inference_examples :-
    C=case{observations:[obs(paroxysmal_cough,present,severe,hours(240)),
                         obs(posttussive_vomiting,present,moderate,hours(48))]},
    forward_closure(C,Forward,Rounds),length(Forward,N),
    format('forward: ~w conclusions, ~w rounds~n',[N,Rounds]),
    backward_goal(C,consider_group(respiratory),Backward,_),format('backward: ~w~n',[Backward]),
    effective_observation(C,cough,State,_),format('recursive parent cough: ~w~n',[State]),
    hypothesis(C,pertussis,Status,H),
    format('pertussis: score=~2f coverage=~2f status=~w~n',[H.score,H.coverage,Status]),
    clarification_questions(C,Questions),length(Questions,Q),format('questions: ~w~n',[Q]),
    recommended_investigations(C,Investigations),writeln(Investigations),
    safety_report(case{observations:[obs(dyspnea,present,severe,hours(1))]},Safety),
    format('safety: ~w~n',[Safety.priority]),
    inference_report(case{},Empty),format('empty: ~w~n',[Empty.status]).
