% Laboratory and safety context. Medical constants live in facts.pl.
:- encoding(utf8).

valid_lab(lab(T,A,Specimen,Workflow,Value,Quality,Timing)) :- !,
    require(test_analyte(T,A,_,Kind,_),test_analyte(T,A)),
    test_definition(T,_,_,Specimens),
    require((Specimen==unknown;memberchk(Specimen,Specimens)),specimen(T,Specimen)),
    require(memberchk(Workflow,[not_done,pending,completed,cancelled]),workflow(Workflow)),
    require(memberchk(Quality,[valid,invalid,unknown]),quality(Quality)),
    require((Timing==reviewed;valid_duration(Timing)),timing(Timing)),
    require(valid_lab_value(Kind,Value),lab_value(Value)),
    require((Workflow==completed;Value==unknown),value_before_completion).
valid_lab(Value) :- domain_error(lab,Value).

valid_lab_value(_,unknown).
valid_lab_value(_,inconclusive).
valid_lab_value(_,invalid).
valid_lab_value(qualitative,V) :- memberchk(V,[positive,negative,detected,not_detected]).
valid_lab_value(numeric,numeric(N,Unit)) :- number(N),N>=0,N<1.0e12,atom(Unit).

context_state(Case,Key,State) :-
    case_list(Case,context,Context),findall(V,(member(ctx(Key,V),Context),V\==unknown),Vs),
    sort(Vs,Unique),merged_state(Unique,State).
chronic_state(Case,C,State) :-
    case_list(Case,conditions,Conditions),findall(V,(member(condition(C,V),Conditions),V\==unknown),Vs),
    sort(Vs,Unique),merged_state(Unique,State).
merged_state([],unknown).
merged_state([Value],Value).
merged_state([_,_|_],conflicting).

risk_context(Case,_,immunosuppression_required,State) :- !,context_state(Case,immunosuppression,State).
risk_context(Case,Condition,condition_subtype_and_activity_required,State) :-
    context_state(Case,condition_reviewed(Condition),State).

lab_readiness(Case,lab(T,_,Spec,Workflow,Value,Quality,Timing),State) :-
    (Workflow\==completed -> State=Workflow
    ; memberchk(Value,[invalid,inconclusive,unknown]) -> State=Value
    ; Spec==unknown -> State=unknown_specimen
    ; Quality\==valid -> State=quality(Quality)
    ; test_timing_status(Case,T,Timing,TimingStatus),
      (TimingStatus==appropriate -> State=ready;State=TimingStatus)).

test_timing_status(Case,T,Timing,Status) :-
    (medical_inference_policy(test_timing,window(T,S,MaxHours),A),verified_assertion(A) ->
        (Timing==unknown -> symptom_duration(Case,S,Duration);Duration=Timing),
        (Duration==reviewed -> Status=appropriate
        ;duration_bounds(Duration,L,H) ->
            (H=<MaxHours -> Status=appropriate;L>MaxHours -> Status=outside_documented_window;Status=uncertain_window)
        ;Status=unknown_timing)
    ; Timing==reviewed -> Status=appropriate
    ; Status=unknown_timing).

symptom_duration(Case,S,Duration) :-
    (effective_observation_(Case,S,present,_),observation_metadata(Case,S,[attributes(_,D)]) ->
        Duration=D;Duration=unknown).
duration_bounds(hours(N),N,N).
duration_bounds(hours(L,H),L,H).

positive_value(positive).
positive_value(detected).
negative_value(negative).
negative_value(not_detected).

% A repeated/contradictory marker is one item, not an accumulating bonus.
marker_state(Case,T,A,State,Rows) :-
    case_list(Case,labs,Labs),include(matches_marker(T,A),Labs,Raw),sort(Raw,Rows),
    findall(Sign,(member(L,Rows),lab_readiness(Case,L,ready),L=lab(_,_,_,_,V,_,_),
                  (positive_value(V)->Sign=positive;negative_value(V),Sign=negative)),Signs),sort(Signs,Unique),
    (Unique=[negative,positive] -> State=conflicting
    ;Unique=[positive] -> State=positive
    ;Unique=[negative] -> State=negative
    ;Rows=[] -> State=not_assessed
    ;State=indeterminate).
matches_marker(T,A,lab(T,A,_,_,_,_,_)).

lab_item(Case,D,item(T,A,Status,Rows,Assertion)) :-
    related_test(D,T,A,Role,Assertion),marker_state(Case,T,A,Marker,Rows),
    (Marker==not_assessed -> Status=not_assessed
    ;T==ebv_serology_panel -> Status=panel_component(Marker)
    ;test_definition(T,_,Method,_),
     (Role==supportive -> Status=indeterminate
     ;Marker==conflicting -> Status=conflicting
     ;memberchk(Method,[naat,pcr,rt_pcr,pcr_panel,culture,culture_panel,antigen]) ->
        (Marker==positive->Status=supports;Marker==negative->Status=argues_against;Status=Marker)
     ;Status=indeterminate)).

lab_support_(Case,D,Status,Evidence) :-
    findall(Item,lab_item(Case,D,Item),Items),
    (D==ebv_mononucleosis -> ebv_support(Case,Status,Extra)
    ;findall(S,member(item(_,_,S,_,_),Items),States),combine_lab_status(States,Status),Extra=[]),
    Evidence=laboratory_evidence(Items,Extra,not_a_diagnosis).

combine_lab_status(States,conflicting) :-
    (memberchk(conflicting,States);memberchk(supports,States),memberchk(argues_against,States)),!.
combine_lab_status(States,supports) :- memberchk(supports,States),!.
combine_lab_status(States,argues_against) :- memberchk(argues_against,States),!.
combine_lab_status(States,not_assessed) :- States\=[],forall(member(S,States),S==not_assessed),!.
combine_lab_status(_,indeterminate).

ebv_support(Case,Status,[assertion(A)]) :-
    medical_inference_policy(ebv_recent_pattern,markers(First,ExpectedFirst,Second,ExpectedSecond),A),verified_assertion(A),
    marker_state(Case,ebv_serology_panel,First,FirstState,_),
    marker_state(Case,ebv_serology_panel,Second,SecondState,_),
    findall(State,(test_analyte(ebv_serology_panel,Analyte,_,_,_),
                  marker_state(Case,ebv_serology_panel,Analyte,State,_)),States),
    (memberchk(conflicting,States) -> Status=conflicting
    ;FirstState==ExpectedFirst,SecondState==ExpectedSecond -> Status=supports
    ;forall(member(State,States),State==not_assessed) -> Status=not_assessed
    ;Status=indeterminate).

lab_support(Case,D,Status,Evidence) :-
    validate_case(Case),require(disease(D,_,_),disease(D)),lab_support_(Case,D,Status,Evidence).

% Four-state conditions; incomplete context is never converted to false/safe.
restriction_condition(Case,history(Key),State) :- !,context_state(Case,history(Key),State).
restriction_condition(Case,age_group(Group),State) :- !,
    context_state(Case,age_group,Actual),
    (Actual==unknown ->State=unknown;Actual==conflicting->State=conflicting;Actual==Group->State=present;State=absent).
restriction_condition(Case,disease_context(D),State) :- !,context_state(Case,disease(D),State).
restriction_condition(Case,symptom_context(S),State) :- !,effective_observation_(Case,S,State,_).
restriction_condition(Case,all(Conditions),State) :-
    maplist(restriction_condition(Case),Conditions,States),
    (memberchk(conflicting,States)->State=conflicting
    ;memberchk(absent,States)->State=absent
    ;memberchk(unknown,States)->State=unknown
    ;State=present).

restriction_status_(Case,T,R,Status,proof(A,Condition,State)) :-
    treatment_restriction(T,R,_,A),verified_assertion(A),contraindication(R,_,_,Condition),
    restriction_condition(Case,Condition,State),
    (State==present->Status=triggered;State==absent->Status=not_triggered;Status=State).
restriction_status(Case,T,R,Status,Proof) :-
    validate_case(Case),restriction_status_(Case,T,R,Status,Proof).

safety_report_(Case,Safety) :-
    findall(alert(Action,S,proof(A,E)),
            (medical_inference_policy(emergency_symptom,signal(S,Action),A),verified_assertion(A),
             effective_observation_(Case,S,State,E),memberchk(State,[present,conflicting])),Alerts),
    findall(restriction(T,R,Status,P),restriction_status_(Case,T,R,Status,P),Restrictions),
    findall(risk(D,C,Status,A),
            (condition_risk(D,C,_,Context,A),verified_assertion(A),chronic_state(Case,C,State),
             memberchk(State,[present,conflicting]),risk_context(Case,C,Context,ContextState),
             (State==conflicting->Status=conflicting;ContextState==present->Status=known_risk_context;Status=context_unresolved)),Risks),
    (Alerts\=[]->Priority=emergency_assessment
    ;member(restriction(_,_,S,_),Restrictions),memberchk(S,[triggered,conflicting])->Priority=review_restrictions
    ;Risks\=[]->Priority=review_risk_context
    ;Priority=no_detected_alert_not_safety_confirmation),
    Safety=safety{priority:Priority,alerts:Alerts,restrictions:Restrictions,chronic_risks:Risks,
                  treatment_safety:unknown,coverage:partial}.
safety_report(Case,Safety) :- validate_case(Case),safety_report_(Case,Safety).
