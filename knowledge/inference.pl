% Pure case snapshots: no assert/retract of patient data, no arbitrary goal evaluation.
:- encoding(utf8).
:- use_module(library(lists)).
:- use_module(library(pairs)).
:- dynamic production_rule/3.
:- ensure_loaded('inference_context.pl').

case_list(Case, Key, Items) :- (get_dict(Key, Case, Items) -> true ; Items = []).

validate_case(Case) :-
    must_be(dict, Case), must_be(ground, Case),
    dict_pairs(Case, _, Pairs),
    forall(member(Key-_, Pairs), require(memberchk(Key,[observations,labs,conditions,context,asked]),case_key(Key))),
    forall(member(Key,[observations,labs,conditions,context,asked]),
           (case_list(Case,Key,Items),must_be(list,Items))),
    case_list(Case,observations,Obs), maplist(valid_observation,Obs),
    case_list(Case,labs,Labs), maplist(valid_lab,Labs),
    case_list(Case,conditions,Conditions), maplist(valid_condition,Conditions),
    case_list(Case,context,Context), maplist(valid_context,Context),
    case_list(Case,asked,Asked), maplist(valid_question_id,Asked).

require(Goal, Domain) :- (Goal -> true ; domain_error(Domain,invalid_value)).

valid_duration(unknown).
valid_duration(hours(N)) :- number(N), N>=0, N<1.0e12.
valid_duration(hours(L,H)) :- number(L),number(H),L>=0,H>=L,H<1.0e12.

valid_observation(obs(S,State,Severity,Duration)) :- !,
    require(symptom(S,_,_,_),symptom(S)), require(symptom_state(State),symptom_state(State)),
    require(severity_level(Severity),severity(Severity)),require(valid_duration(Duration),duration(Duration)),
    require((State==present; Severity==unknown),severity_for_state(State)).
valid_observation(Value) :- domain_error(observation,Value).

valid_condition(condition(Id,State)) :- !,
    require(chronic_condition(Id,_),condition(Id)),require(symptom_state(State),condition_state(State)).
valid_condition(Value) :- domain_error(condition,Value).

valid_context(ctx(age_group,V)) :- !, require(memberchk(V,[child,adult,unknown]),age_group(V)).
valid_context(ctx(immunosuppression,V)) :- !, require(symptom_state(V),immunosuppression(V)).
valid_context(ctx(condition_reviewed(C),V)) :- !,
    require(chronic_condition(C,_),condition(C)),require(symptom_state(V),condition_review(V)).
valid_context(ctx(history(serious_beta_lactam_hypersensitivity),V)) :- !, require(symptom_state(V),history_state(V)).
valid_context(ctx(disease(D),V)) :- !, require(disease(D,_,_),disease(D)),require(symptom_state(V),disease_state(V)).
valid_context(ctx(stage(D),Stage)) :- !, require(disease_stage(Stage,D,_,_,_),stage(D,Stage)).
valid_context(Value) :- domain_error(context,Value).

valid_question_id(symptom(S)) :- !, require(symptom(S,_,_,_),symptom(S)).
valid_question_id(metadata(S)) :- !, require(symptom(S,_,_,_),symptom(S)).
valid_question_id(context(_)) :- !.
valid_question_id(lab(T,A)) :- !, require(test_analyte(T,A,_,_,_),test_analyte(T,A)).
valid_question_id(Value) :- domain_error(question_id,Value).

% Public APIs validate once. Internal predicates carry a trailing underscore.
effective_observation(Case,S,State,Evidence) :-
    validate_case(Case), require(symptom(S,_,_,_),symptom(S)),
    effective_observation_(Case,S,State,Evidence).

descendant_or_self(S,S).
descendant_or_self(Child,Parent) :- symptom_ancestor(Child,Parent).

effective_observation_(Case,S,State,Evidence) :-
    case_list(Case,observations,Obs),
    findall(O,(member(O,Obs),O=obs(T,V,_,_),
               (T==S; V==present,descendant_or_self(T,S))),Raw),sort(Raw,Evidence),
    findall(V,member(obs(_,V,_,_),Evidence),States),
    ( memberchk(present,States),
      (memberchk(absent,States); ancestor_explicit_absent(S,Obs)) -> State=conflicting
    ; memberchk(present,States) -> State=present
    ; memberchk(absent,States) -> State=absent
    ; State=unknown ).

ancestor_explicit_absent(S,Obs) :-
    symptom_ancestor(S,Ancestor),memberchk(obs(Ancestor,absent,unknown,_),Obs).

profile_applicability(Case,adults_especially_women,Status) :- !,
    context_state(Case,age_group,Value),
    (Value==adult -> Status=applicable;Value==child -> Status=inapplicable;Status=unknown).
profile_applicability(_,_,applicable).

profile_entries(Case,D,Entries) :-
    findall(entry(S,W,G,A,Applicable),
            (symptom_profile(_,D,any_stage,S,Context,W,A),verified_assertion(A),
             profile_applicability(Case,Context,Applicable),Applicable\==inapplicable,
             evidence_group(S,G)),Entries).

entry_state(Case,entry(S,_,_,_,Applicable),State) :-
    (Applicable==unknown -> State=unknown;effective_observation_(Case,S,State,_)).

% Parent descriptors are replaced by known, more specific profile descriptors.
usable_entry(Case,Entries,E) :-
    member(E,Entries), E=entry(S,_,G,_,_), entry_state(Case,E,State),
    memberchk(State,[present,absent]),
    \+ (member(Other,Entries),Other=entry(Child,_,G,_,_),Child\==S,
        symptom_ancestor(Child,S),entry_state(Case,Other,ChildState),memberchk(ChildState,[present,absent])).

group_component(Case,Entries,G,component(G,Cap,Contribution,KnownWeight,Used)) :-
    findall(W,member(entry(_,W,G,_,_),Entries),Weights),max_list(Weights,Cap),
    ( member(Conflict,Entries),Conflict=entry(_,_,G,_,_),entry_state(Case,Conflict,conflicting) -> Used=[]
    ; findall(evidence(S,State,W,A),
              (usable_entry(Case,Entries,E),E=entry(S,W,G,A,_),entry_state(Case,E,State)),Used) ),
    findall(W,member(evidence(_,_,W,_),Used),Known),
    (Known=[] -> Contribution=0,KnownWeight=0
    ; max_list(Known,KnownWeight),sum_list(Known,Denom),
      findall(V,(member(evidence(_,State,W,_),Used),state_factor(State,F),V is W*F),Values),
      sum_list(Values,Sum),Contribution is Cap*Sum/Denom).

state_factor(present,1).
state_factor(absent,-0.5).

score_(Case,D,Score,Coverage,Components) :-
    profile_entries(Case,D,Entries),findall(G,member(entry(_,_,G,_,_),Entries),Gs),sort(Gs,Groups),
    maplist(group_component(Case,Entries),Groups,Components),
    findall(W,member(component(_,W,_,_,_),Components),Weights),sum_list(Weights,Z),
    findall(K,member(component(_,_,_,K,_),Components),Known),sum_list(Known,TotalKnown),
    findall(V,member(component(_,_,V,_,_),Components),Values),sum_list(Values,Total),
    ((Z=:=0;TotalKnown=:=0) -> Score=undefined,Coverage=0
    ; Score is 100*Total/Z,Coverage is 100*TotalKnown/Z).

symptom_score(Case,D,Score,Coverage,Components) :-
    validate_case(Case),require(disease(D,_,_),disease(D)),score_(Case,D,Score,Coverage,Components).

evidence_details(Case,Entries,Details) :-
    findall(detail(S,State,Metadata,A,Applicability),
            (member(E,Entries),E=entry(S,_,_,A,Applicability),entry_state(Case,E,State),
             observation_metadata(Case,S,Metadata)),Details).

observation_metadata(Case,S,Metadata) :-
    case_list(Case,observations,Obs),
    findall(attributes(Severity,Duration),member(obs(S,present,Severity,Duration),Obs),Raw),
    sort(Raw,Metadata).

positive_groups(Components,Count) :-
    findall(G,(member(component(G,_,_,_,Used),Components),member(evidence(_,present,_,_),Used)),Raw),
    sort(Raw,Groups),length(Groups,Count).

data_status(0,Lab,insufficient_data) :- Lab\==supports,!.
data_status(1,Lab,limited_evidence) :- Lab\==supports,!.
data_status(_,_,hypothesis_only_not_diagnosis).

hypothesis_(Case,D,Result) :-
    score_(Case,D,Score,Coverage,Components),profile_entries(Case,D,Entries),
    evidence_details(Case,Entries,Details),positive_groups(Components,Count),
    lab_support_(Case,D,Lab,LabEvidence),data_status(Count,Lab,Status),
    findall(detail(S,present,M,A,C),member(detail(S,present,M,A,C),Details),Supporting),
    findall(detail(S,absent,M,A,C),member(detail(S,absent,M,A,C),Details),Against),
    findall(detail(S,conflicting,M,A,C),member(detail(S,conflicting,M,A,C),Details),Conflicts),
    findall(detail(S,unknown,M,A,C),member(detail(S,unknown,M,A,C),Details),Missing),
    metadata_completeness(Case,Components,MetadataCoverage),stage_context(Case,D,StageContext),
    Result=hypothesis{disease:D,score:Score,coverage:Coverage,positive_groups:Count,
        data_status:Status,supporting:Supporting,contradicting:Against,conflicts:Conflicts,
        missing:Missing,components:Components,metadata_completeness:MetadataCoverage,
        laboratory:Lab,laboratory_evidence:LabEvidence,stage_context:StageContext}.

stage_context(Case,D,stage_context(State,Coverage,References)) :-
    context_state(Case,stage(D),State),stage_coverage(D,Coverage),
    findall(assertion(A),(disease_stage(State,D,_,_,A),verified_assertion(A)),References).

hypothesis(Case,D,Status,Result) :-
    validate_case(Case),require(disease(D,_,_),disease(D)),hypothesis_(Case,D,Result),Status=Result.data_status.

metadata_completeness(Case,Components,Percentage) :-
    findall(S,(member(component(_,_,_,_,Used),Components),member(evidence(S,present,_,_),Used)),Raw),
    sort(Raw,Symptoms),
    findall(K,(member(S,Symptoms),observation_metadata(Case,S,M),metadata_units(M,K)),Known),
    sum_list(Known,Total),length(Symptoms,N),
    (N=:=0 -> Percentage=0;Percentage is 100*Total/(2*N)).
metadata_units([attributes(Severity,Duration)],N) :- !,
    (Severity==unknown -> A=0;A=1),(Duration==unknown -> B=0;B=1),N is A+B.
metadata_units(_,0).

ranking_(Case,Ranked) :-
    findall(Key-Result,(disease(D,Label,_),hypothesis_(Case,D,Result),
                        (Result.score==undefined -> K=1000000;K is -Result.score),Key=K-Label),Pairs),
    keysort(Pairs,Sorted),pairs_values(Sorted,Rows),assign_ranks(Rows,none,0,Ranked).
assign_ranks([],_,_,[]).
assign_ranks([R|Rest],Previous,Rank,[Out|Tail]) :-
    (R.score==undefined -> NewRank=Rank,Out=R.put(rank,undefined)
    ; number(Previous),abs(R.score-Previous)<1.0e-9 -> NewRank=Rank,Out=R.put(rank,Rank)
    ; NewRank is Rank+1,Out=R.put(rank,NewRank)),
    assign_ranks(Rest,R.score,NewRank,Tail).

rank_hypotheses(Case,Ranked) :- validate_case(Case),ranking_(Case,Ranked).

% Declarative production schemas. All condition types are interpreted by a whitelist.
production_rule(r01_present,[observation(S,present)],sign(S,present)).
production_rule(r02_absent,[observation(S,absent)],sign(S,absent)).
production_rule(r03_conflict,[observation(S,conflicting)],unresolved(S)).
production_rule(r04_parent,[parent(C,P),conclusion(sign(C,present)),observation(P,present)],sign(P,present)).
production_rule(r05_candidate,[conclusion(sign(S,present)),profile(D,S)],candidate(D)).
production_rule(r06_group,[conclusion(candidate(D)),group(D,G)],consider_group(G)).
production_rule(r07_contrary,[conclusion(sign(S,absent)),profile(D,S)],contrary(D,S)).
production_rule(r08_laboratory,[conclusion(candidate(D)),lab_status(D,supports)],laboratory_support(D)).
production_rule(r09_emergency,[conclusion(sign(S,present)),safety_signal(S,Action)],alert(Action)).
production_rule(r10_safety_first,[conclusion(alert(Action))],priority(safety,Action)).
production_rule(r11_chronic,[conclusion(candidate(D)),chronic_risk(D,C)],risk_warning(D,C)).
production_rule(r12_clarify,[conclusion(unresolved(S))],request_clarification(S)).
production_rule(r13_laboratory_candidate,[lab_status(D,supports)],candidate(D)).
production_rule(r14_uncertain_emergency,[observation(S,conflicting),safety_signal(S,Action)],alert(Action)).

condition_evidence(Case,_,observation(S,State),observed(S,State,E)) :-
    symptom(S,_,_,_),effective_observation_(Case,S,State,E),State\==unknown.
condition_evidence(_,Known,conclusion(C),derived(C)) :- member(derived(C,_),Known).
condition_evidence(Case,_,profile(D,S),assertion(A)) :-
    disease(D,_,_),profile_entries(Case,D,Entries),member(entry(S,_,_,A,applicable),Entries).
condition_evidence(_,_,parent(C,P),hierarchy(C,P)) :- symptom_parent(C,P).
condition_evidence(_,_,group(D,G),membership(D,G)) :- member_of(D,G).
condition_evidence(Case,_,lab_status(D,Status),laboratory(E)) :- disease(D,_,_),lab_support_(Case,D,Status,E).
condition_evidence(_,_,safety_signal(S,Action),assertion(A)) :-
    medical_inference_policy(emergency_symptom,signal(S,Action),A),verified_assertion(A).
condition_evidence(Case,_,chronic_risk(D,C),assertion(A)) :-
    condition_risk(D,C,_,Context,A),verified_assertion(A),
    chronic_state(Case,C,present),risk_context(Case,C,Context,present).

conditions_hold(_,_,[],[]).
conditions_hold(Case,Known,[Condition|Rest],[Evidence|Tail]) :-
    condition_evidence(Case,Known,Condition,Evidence),conditions_hold(Case,Known,Rest,Tail).

forward_closure_(Case,Known,Round,All,Rounds) :-
    (Round>1000 -> resource_error(inference_rounds);true),
    findall(derived(C,proof(Id,E)),
            (production_rule(Id,Conditions,C),conditions_hold(Case,Known,Conditions,E)),Candidates),
    add_new_conclusions(Candidates,Known,Next),
    (Next==Known -> All=Known,Rounds=Round
    ; R1 is Round+1,forward_closure_(Case,Next,R1,All,Rounds)).
add_new_conclusions([],Known,Known).
add_new_conclusions([derived(C,P)|Rest],Known,All) :-
    (memberchk(derived(C,_),Known) -> Next=Known;append(Known,[derived(C,P)],Next)),
    add_new_conclusions(Rest,Next,All).

forward_closure(Case,Conclusions,Rounds) :-
    validate_case(Case),forward_closure_(Case,[],0,Conclusions,Rounds).
forward_conclusion(Case,Conclusion,Proof) :-
    forward_closure(Case,All,_),member(derived(Conclusion,Proof),All).

% Backward proving of the same production goals, with an explicit recursion stack.
backward_goal(Case,Goal,Status,Proof) :-
    validate_case(Case),must_be(ground,Goal),
    catch((once(prove_goal_(Case,Goal,[],P)) -> Status=proved,Proof=P
          ;Status=not_proved,Proof=missing_goal(Goal)),
          error(cyclic_goal(G),_), (Status=cycle,Proof=cycle(G))).
prove_goal_(_,Goal,Seen,_) :-
    member(Previous,Seen),Goal =@= Previous,!,throw(error(cyclic_goal(Goal),backward_goal/4)).
prove_goal_(Case,Goal,Seen,proof(Id,E)) :-
    production_rule(Id,Conditions,Goal),prove_conditions(Case,Conditions,[Goal|Seen],E).
prove_conditions(_,[],_,[]).
prove_conditions(Case,[conclusion(G)|Rest],Seen,[goal(G,P)|Tail]) :- !,
    prove_goal_(Case,G,Seen,P),prove_conditions(Case,Rest,Seen,Tail).
prove_conditions(Case,[C|Rest],Seen,[E|Tail]) :-
    condition_evidence(Case,[],C,E),prove_conditions(Case,Rest,Seen,Tail).

competitors(Ranked,Competitors) :-
    include(has_positive_evidence,Ranked,Supported),
    (Supported=[] -> Competitors=Ranked
    ; length(Supported,N),(N=<5 -> Competitors=Supported
      ; nth1(5,Supported,Fifth),include(at_least_rank(Fifth.rank),Supported,Competitors))).
has_positive_evidence(R) :- R.positive_groups>0;R.laboratory==supports.
at_least_rank(undefined,_) :- !.
at_least_rank(Limit,R) :- number(R.rank),R.rank=<Limit.

already_asked(Case,Id) :- case_list(Case,asked,Asked),memberchk(Id,Asked).

question_value(Case,Rows,S,Value) :-
    findall(V,(member(R,Rows),profile_entries(Case,R.disease,Entries),
               findall(G,member(entry(_,_,G,_,_),Entries),Gs),sort(Gs,Groups),
               findall(Cap,(member(G,Groups),findall(W,member(entry(_,W,G,_,_),Entries),Ws),max_list(Ws,Cap)),Caps),sum_list(Caps,Z),
               (member(entry(S,W,_,_,applicable),Entries),Z>0 -> V is W/Z;V=0)),Vs),
    max_list(Vs,Max),min_list(Vs,Min),
    (length(Rows,1) -> Value=Max; Value is Max-Min).

question_candidate(Case,_,question(symptom(S),1,0,resolve_conflict(E))) :-
    symptom(S,_,_,_),effective_observation_(Case,S,conflicting,E).
question_candidate(Case,Rows,question(symptom(S),3,Value,distinguish(Diseases))) :-
    symptom(S,_,_,_),effective_observation_(Case,S,unknown,_),
    question_value(Case,Rows,S,Raw),Raw>0,
    symptom(S,_,_,Acquisition),(Acquisition==examined -> Cost=2;Cost=1),Value is Raw/Cost,
    findall(D,(member(R,Rows),D=R.disease,related_symptom(D,S,_,_)),Diseases).
question_candidate(Case,Rows,question(metadata(S),2,0,clarify_severity_and_duration)) :-
    member(R,Rows),member(detail(S,present,M,_,_),R.supporting),
    (M\=[attributes(_,_)] ; M=[attributes(Sev,Dur)],(Sev==unknown;Dur==unknown)),
    \+already_asked(Case,metadata(S)).
question_candidate(Case,_,question(context(age_group),2,0,age_context_required)) :-
    context_state(Case,age_group,unknown).
question_candidate(Case,_,question(lab(T,A),2,0,clarify_lab_metadata)) :-
    case_list(Case,labs,Labs),member(L,Labs),L=lab(T,A,_,completed,_,_,_),
    lab_readiness(Case,L,State),State\==ready.

questions_(Case,Rows,Questions) :-
    competitors(Rows,Competitors),
    findall(Key-Q,(question_candidate(Case,Competitors,Q),Q=question(Id,P,V,_),
                    \+already_asked(Case,Id),Neg is -V,Key=P-Neg-Id),Raw),
    sort(Raw,Sorted),pairs_values(Sorted,Questions).
clarification_questions(Case,Questions) :-
    validate_case(Case),ranking_(Case,Rows),questions_(Case,Rows,Questions).

recommended_investigations(Case,Recommendations) :-
    validate_case(Case),ranking_(Case,Rows),investigations_(Case,Rows,Recommendations).
investigations_(Case,Rows,Recommendations) :-
    competitors(Rows,Candidates),include(has_positive_evidence,Candidates,Competitors),
    findall(Key-recommendation(T,Analytes,Diseases,clinician_decision_not_order),
            (test_definition(T,_,_,_),
             findall(D-A,(member(R,Competitors),D=R.disease,related_test(D,T,A,_,_),
                           \+component_already_available(Case,T,A)),Pairs),Pairs\=[],
             pairs_keys_values(Pairs,Ds,As),sort(Ds,Diseases),sort(As,Analytes),
             length(Diseases,N),Neg is -N,
             findall(Rank,(member(H,Competitors),memberchk(H.disease,Diseases),
                           Rank=H.rank,number(Rank)),Ranks),
             (Ranks=[] -> Best=1000000;min_list(Ranks,Best)),Key=Best-Neg-T),Raw),
    keysort(Raw,Sorted),pairs_values(Sorted,All),take_at_most(3,All,Recommendations).
take_at_most(0,_,[]) :- !.
take_at_most(_,[],[]).
take_at_most(N,[H|T],[H|R]) :- N>0,M is N-1,take_at_most(M,T,R).
component_already_available(Case,T,A) :-
    case_list(Case,labs,Labs),member(lab(T,A,_,Workflow,_,_,_),Labs),
    memberchk(Workflow,[pending,completed]).

inference_report(Case,Report) :-
    validate_case(Case),safety_report_(Case,Safety),ranking_(Case,Ranked),
    forward_closure_(Case,[],0,Forward,Rounds),questions_(Case,Ranked,Questions),
    investigations_(Case,Ranked,Investigations),
    (member(R,Ranked),R.positive_groups>=2 -> Status=educational_hypotheses_only
    ;member(R,Ranked),R.laboratory==supports -> Status=laboratory_evidence_requires_review
    ;Status=insufficient_data),
    input_completeness(Case,InputCompleteness),knowledge_version(KnowledgeVersion),
    Report=report{status:Status,safety:Safety,ranking:Ranked,forward:Forward,rounds:Rounds,
        questions:Questions,investigations:Investigations,input_completeness:InputCompleteness,
        version:stage5_v1,knowledge_version:KnowledgeVersion,clinical_probability:false},!.

input_completeness(Case,completeness(Known,Total,Percentage)) :-
    case_list(Case,observations,Obs),
    findall(S,(member(obs(S,_,_,_),Obs),effective_observation_(Case,S,State,_),
               memberchk(State,[present,absent])),Raw),sort(Raw,Ids),length(Ids,Known),
    findall(S,symptom(S,_,_,_),All),length(All,Total),Percentage is 100*Known/Total.
