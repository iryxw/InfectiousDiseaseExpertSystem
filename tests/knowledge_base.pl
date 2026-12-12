:- encoding(utf8).
:- use_module(library(plunit)).
:- ensure_loaded('../knowledge/rules.pl').

:- begin_tests(knowledge_base).

unique(Values) :- sort(Values, Unique), length(Values, N), length(Unique, N).

entity_id(disease, Id) :- disease(Id, _, _).
entity_id(group, Id) :- disease_group(Id, _, _).
entity_id(symptom, Id) :- symptom(Id, _, _, _).
entity_id(pathogen, Id) :- pathogen(Id, _, _, _).
entity_id(test, Id) :- test_definition(Id, _, _, _).
entity_id(condition, Id) :- chronic_condition(Id, _).
entity_id(stage, Id) :- disease_stage(Id, _, _, _, _).
entity_id(treatment, Id) :- treatment_reference(Id, _, _, _).
entity_id(restriction, Id) :- contraindication(Id, _, _, _).
entity_id(assertion, Id) :- knowledge_assertion(Id, _, _).
entity_id(source, Id) :- source(Id, _, _, _).
entity_id(profile, Id) :- symptom_profile(Id, _, _, _, _, _, _).

test(load_counts) :-
    knowledge_statistics(S),
    assertion(S.diseases =:= 15), assertion(S.symptoms =:= 40),
    assertion(S.tests =:= 15), assertion(S.symptom_links > 0).

test(unique_ids_per_entity) :-
    forall(member(Kind, [disease,group,symptom,pathogen,test,condition,stage,
                         treatment,restriction,assertion,source,profile]),
           (findall(Id, entity_id(Kind, Id), Ids), assertion(unique(Ids)))).

test(ground_fact_inventory_no_duplicates) :-
    forall(facts_predicate(Name/Arity),
           (functor(Goal, Name, Arity), findall(Goal, clause(Goal, true), Rows),
            assertion(Rows \= []), assertion(maplist(ground, Rows)), assertion(unique(Rows)))).

test(no_unlisted_fact_predicates) :-
    source_file(user:disease(_,_,_), File),
    forall((source_file(Head, File), functor(Head, Name, Arity), Name \= facts_predicate),
           assertion(facts_predicate(Name/Arity))).

test(unique_semantic_symptom_links) :-
    findall(D-Stage-S-C, symptom_profile(_, D, Stage, S, C, _, _), Keys),
    assertion(unique(Keys)).

test(group_and_pathogen_references) :-
    forall(member_of(D, G), (assertion(disease(D,_,_)), assertion(disease_group(G,_,_)))),
    forall(caused_by(D, P, _), (assertion(disease(D,_,_)), assertion(pathogen(P,_,_,_)))).

test(symptom_profile_references_and_weights) :-
    forall(symptom_profile(P,D,Stage,S,_,W,A),
           (assertion(disease(D,_,_)), assertion(symptom(S,_,_,_)),
            assertion((Stage == any_stage ; disease_stage(Stage,D,_,_,_))),
            assertion(memberchk(W,[1,2,3])), assertion(verified_assertion(A)),
            assertion(weight_basis(P,educational_expert_estimate,stage4_weight_policy_v1)))).

test(evidence_group_one_per_symptom) :-
    forall(symptom(S,_,_,_),
           (findall(G,evidence_group(S,G),Groups), assertion(Groups=[_]))),
    forall(evidence_group(S,_), assertion(symptom(S,_,_,_))).

test(symptom_hierarchy_integrity) :-
    forall(symptom_parent(C,P),
           (assertion(symptom(C,_,_,_)), assertion(symptom(P,_,_,_)), assertion(C \== P))),
    forall(symptom(S,_,_,_), (findall(A,symptom_ancestor(S,A),_), true)).

test(test_analyte_references) :-
    forall(test_analyte(T,_,Target,Kind,Unit),
           (assertion(test_definition(T,_,_,_)),
            assertion((pathogen(Target,_,_,_);Target==liver_markers)),
            assertion(memberchk(Kind,[qualitative,numeric])),
            assertion((Kind==numeric -> Unit \== not_applicable ; Unit==not_applicable)))),
    findall(T-A,test_analyte(T,A,_,_,_),Keys), assertion(unique(Keys)).

test(test_relation_references) :-
    forall(test_relevance(D,T,A,Role,_,Id),
           (assertion(disease(D,_,_)), assertion(test_definition(T,_,_,_)),
            assertion(test_analyte(T,A,_,_,_)), assertion(memberchk(Role,[etiologic,supportive])),
            assertion(verified_assertion(Id)))),
    forall(test_limit(T,_), assertion(test_definition(T,_,_,_))).

test(chronic_risk_references) :-
    forall(condition_risk(D,C,_,_,Id),
           (assertion(disease(D,_,_)),assertion(chronic_condition(C,_)),assertion(verified_assertion(Id)))),
    forall(member(C,[hiv_infection,malignancy]),
           assertion(condition_risk(influenza,C,_,immunosuppression_required,_))).

test(stage_references_and_order) :-
    forall(disease_stage(S,D,_,Order,Id),
           (assertion(disease(D,_,_)), assertion(integer(Order)),assertion(Order>0),
            assertion(verified_assertion(Id)), assertion(stage_coverage(D,partial)),
            findall(Other,disease_stage(Other,D,_,Order,_),SameOrder), assertion(SameOrder=[S]))),
    forall(stage_symptom(Stage,Sym,Id),
           (assertion(disease_stage(Stage,_,_,_,_)), assertion(symptom(Sym,_,_,_)),
            assertion(verified_assertion(Id)))).

test(incubation_units_and_statistic) :-
    forall(incubation_period(D,hours(L,H),Kind,_,Id),
           (assertion(disease(D,_,_)), assertion(number(L)),assertion(number(H)),
            assertion(L>=0),assertion(H>=L),assertion(verified_assertion(Id)),
            assertion(memberchk(Kind,[reported_range,typical_interval,approximate_interval,
                                      approximate_point,reported_median_interval])))),
    forall(incubation_note(D,_,A),(assertion(disease(D,_,_)),assertion(verified_assertion(A)))).

test(all_diseases_have_basic_knowledge) :-
    forall(disease(D,_,_),
           (assertion(member_of(D,_)), assertion(caused_by(D,_,_)),
            assertion(symptom_profile(_,D,_,_,_,_,_)),assertion(test_relevance(D,_,_,_,_,_)),
            assertion(incubation_period(D,_,_,_,_)),assertion(stage_coverage(D,_)),
            assertion(treatment_indication(D,_,_,_)),
            assertion(local_seasonality_status(D,russia,not_curated)))).

test(season_region_and_month_validity) :-
    forall(season_profile(D,R,P,_,Id),
           (assertion(disease(D,_,_)),assertion(atom(R)),assertion(verified_assertion(Id)),
            ((P=peak_months(M);P=frequent_outbreak_months(M)) ->
                assertion(M \= []), assertion(unique(M)),
                forall(member(Month,M),assertion(between(1,12,Month)))
            ; assertion(P=season_description(_))))).

test(treatment_and_restriction_references) :-
    forall(treatment_indication(D,T,_,Id),
           (assertion(disease(D,_,_)),assertion(treatment_reference(T,_,_,_)),assertion(verified_assertion(Id)))),
    forall(treatment_restriction(T,R,_,Id),
           (assertion(treatment_reference(T,_,_,_)), assertion(contraindication(R,_,_,_)),
            assertion(verified_assertion(Id)))),
    forall(contraindication(R,_,Kind,Condition),
           (assertion(memberchk(Kind,[absolute,relative,precaution])),
            assertion(ground(Condition)), assertion(treatment_restriction(_,R,_,_)))).

test(source_integrity) :-
    forall(medical_assertion_reference(Id), assertion(verified_assertion(Id))),
    forall(knowledge_assertion(Id,verified,_),
           (assertion(medical_assertion_reference(Id)),assertion(supported_by(Id,_,_)))),
    forall(supported_by(Id,Src,Locator),
           (assertion(knowledge_assertion(Id,_,_)),assertion(source(Src,_,_,_)),
            assertion(source_scope(Src,reviewed_page,_)),assertion(Locator \= ""))),
    forall(source(Src,_,URL,_),
           (assertion(sub_string(URL,0,8,_,"https://")),assertion(source_scope(Src,_,_)))).

test(states_are_distinct) :-
    findall(S,symptom_state(S),States), assertion(States == [present,absent,unknown]),
    assertion(\+ symptom_state(conflicting)), assertion(\+ symptom_state('')),
    assertion(\+ symptom_state(not_a_symptom)).

test(all_frames_valid_and_single_parent) :-
    findall(F,frame(F),Frames), assertion(unique(Frames)),
    forall(member(F,Frames), assertion(frame_lineage(F,_))),
    forall(frame_parent(F,P), (assertion(frame(F)),assertion(frame(P)))),
    forall(frame_slot(F,_,_),assertion(frame(F))).

test(no_duplicate_local_slots) :-
    findall(F-S,frame_slot(F,S,_),Keys), assertion(unique(Keys)).

test(inheritance_path, true(Path == [disease(measles),group(exanthematous),infection])) :-
    once(inherited_slot(disease(measles),clinical_use,educational_only,Path)).

test(local_override, true(Path == [disease(measles)])) :-
    once(inherited_slot(disease(measles),display_label,"Корь",Path)).

test(group_override, true(Path == [group(exanthematous)])) :-
    once(inherited_slot(group(exanthematous),display_label,"Инфекции с экзантемой",Path)).

test(missing_slot, fail) :- inherited_slot(disease(measles),invented_slot,_,_).
test(unknown_frame, fail) :- inherited_slot(disease(invented_disease),scope,_,_).
test(unbound_frame, throws(error(instantiation_error,_))) :- frame_lineage(_, _).

test(cycle_protection,
     [setup((assertz(user:frame(test_cycle)),assertz(user:frame_parent(test_cycle,test_cycle)))),
      cleanup((retractall(user:frame_parent(test_cycle,_)),retractall(user:frame(test_cycle)))),
      throws(error(cyclic_frame(test_cycle),_))]) :- frame_lineage(test_cycle,_).

test(multiple_parent_protection,
     [setup((assertz(user:frame(test_multi)),assertz(user:frame_parent(test_multi,entity)),
             assertz(user:frame_parent(test_multi,infection)))),
      cleanup((retractall(user:frame_parent(test_multi,_)),retractall(user:frame(test_multi)))),
      throws(error(ambiguous_frame_parents(test_multi),_))]) :- frame_lineage(test_multi,_).

test(gas_shared_etiology) :-
    assertion(known_relation(caused_by,scarlet_fever,streptococcus_pyogenes)),
    assertion(known_relation(caused_by,gas_pharyngitis,streptococcus_pyogenes)).

test(measles_symptoms) :-
    disease_symptoms(measles,Symptoms), assertion(memberchk(koplik_spots,Symptoms)),
    assertion(memberchk(conjunctivitis,Symptoms)),assertion(unique(Symptoms)).

test(panels_are_not_fictional_single_results) :-
    disease_tests(ebv_mononucleosis,Tests), assertion(Tests == [ebv_serology_panel]),
    findall(A,related_test(ebv_mononucleosis,ebv_serology_panel,A,_,_),Analytes),
    assertion(Analytes == [vca_igm,vca_igg,ebna_igg]).

test(unknown_relationship_is_not_absence,
     true(Status == unknown)) :- relation_status(symptom,measles,invented_symptom,Status).

test(unsupported_relation_no_code_execution,
     true(Status == unknown)) :- relation_status(halt,measles,cough,Status).

test(unknown_disease, fail) :- disease_characteristics(invented_disease,_).
test(empty_disease, fail) :- disease_characteristics('',_).

test(no_known_restriction_does_not_mean_safe,
     true(Status-Restrictions == unknown-known_restrictions([]))) :-
    treatment_safety(supportive_care,Status,Restrictions).

test(known_restrictions_are_reported_but_not_safety_confirmation) :-
    treatment_safety(amoxicillin_reference,Status,known_restrictions(R)),
    assertion(Status==unknown),assertion(memberchk(amoxicillin_serious_beta_lactam_hypersensitivity,R)),
    assertion(memberchk(amoxicillin_mono_warning,R)).

test(no_russian_season_assumption, fail) :- seasonal_reference(influenza,russia,_,_).
test(no_invented_stages,
     true(Coverage-Stages == not_curated-[])) :- disease_stages(covid19,Coverage,Stages).

test(disease_characteristics_complete) :-
    disease_characteristics(hepatitis_a,Info),
    assertion(Info.tests == [anti_hav_igm,liver_biochemistry_panel]),
    assertion(Info.incubation = [incubation(hours(360,1200),reported_range,clinical_illness,_) ]).

test(source_trace_is_available) :-
    assertion_sources(restriction_amoxicillin_serious_beta_lactam_hypersensitivity,Sources),
    assertion(Sources = [evidence(s43,_,_,"Section 4 CONTRAINDICATIONS")]).

:- end_tests(knowledge_base).
