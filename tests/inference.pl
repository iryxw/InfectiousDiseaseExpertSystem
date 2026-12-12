:- encoding(utf8).
:- use_module(library(plunit)).
:- ensure_loaded('../knowledge/rules.pl').

:- begin_tests(inference).

sample_case(case{observations:[obs(paroxysmal_cough,present,severe,hours(240)),
                              obs(posttussive_vomiting,present,moderate,hours(48))]}).
covid_lab(Value,lab(sars_cov2_naat,sars_cov_2,respiratory_swab,completed,Value,valid,reviewed)).

test(empty_input_insufficient) :-
    inference_report(case{},R),assertion(R.status==insufficient_data),
    assertion(R.investigations==[]),assertion(R.forward==[]),
    forall(member(H,R.ranking),(assertion(H.score==undefined),assertion(H.coverage=:=0))).

test(unknown_not_absent) :-
    symptom_score(case{},influenza,U,CU,_),
    symptom_score(case{observations:[obs(fever,unknown,unknown,unknown)]},influenza,U2,CU2,_),
    symptom_score(case{observations:[obs(fever,absent,unknown,unknown)]},influenza,A,CA,_),
    assertion(U==undefined),assertion(U2==undefined),assertion(CU=:=CU2),assertion(A<0),assertion(CA>0).

test(empty_and_unknown_have_same_normalization) :-
    effective_observation(case{},cough,unknown,[]),
    effective_observation(case{observations:[obs(cough,unknown,unknown,unknown)]},cough,unknown,_).

test(parent_presence_derived) :-
    effective_observation(case{observations:[obs(dry_cough,present,mild,hours(24))]},cough,present,E),
    assertion(E==[obs(dry_cough,present,mild,hours(24))]).

test(absent_subtype_does_not_negate_parent) :-
    effective_observation(case{observations:[obs(dry_cough,absent,unknown,unknown)]},cough,unknown,_).

test(explicit_contradiction) :-
    C=case{observations:[obs(cough,present,mild,hours(24)),obs(cough,absent,unknown,unknown)]},
    effective_observation(C,cough,conflicting,_),symptom_score(C,pertussis,undefined,0,_).

test(parent_child_contradiction) :-
    C=case{observations:[obs(cough,absent,unknown,unknown),obs(paroxysmal_cough,present,mild,hours(24))]},
    effective_observation(C,paroxysmal_cough,conflicting,_),
    effective_observation(C,cough,conflicting,_).

test(parent_plus_child_not_double_score) :-
    C=case{observations:[obs(dry_cough,present,mild,hours(24))]},
    C2=case{observations:[obs(dry_cough,present,mild,hours(24)),obs(cough,present,mild,hours(24))]},
    symptom_score(C,influenza,S,Cover,_),symptom_score(C2,influenza,S2,Cover2,_),
    assertion(S=:=S2),assertion(Cover=:=Cover2).

test(repeated_observation_not_double_score) :-
    O=obs(fever,present,mild,hours(24)),
    symptom_score(case{observations:[O]},influenza,S,C,_),
    symptom_score(case{observations:[O,O,O]},influenza,S2,C2,_),assertion(S=:=S2),assertion(C=:=C2).

test(explicit_input_completeness_without_derived_duplication) :-
    inference_report(case{observations:[obs(dry_cough,present,mild,hours(24))]},R),
    assertion(R.input_completeness==completeness(1,40,2.5)).

test(metadata_not_penalized_by_suppressed_parent) :-
    hypothesis(case{observations:[obs(dry_cough,present,mild,hours(24))]},influenza,_,R),
    assertion(R.metadata_completeness=:=100).

test(stage_is_explicit_not_guessed) :-
    C=case{context:[ctx(stage(pertussis),pertussis_paroxysmal)]},
    hypothesis(C,pertussis,_,R),
    assertion(R.stage_context=stage_context(pertussis_paroxysmal,partial,[_])),
    assertion(R.score==undefined).

test(score_and_coverage_separate) :-
    sample_case(C),symptom_score(C,pertussis,S,Cover,_),
    assertion(S>0),assertion(Cover>0),assertion(Cover<100).

test(score_bounds_for_all_diseases) :-
    C=case{observations:[obs(fever,present,severe,hours(72)),obs(cough,absent,unknown,unknown),
                          obs(rash,present,mild,hours(24)),obs(diarrhea,absent,unknown,unknown)]},
    rank_hypotheses(C,Rows),
    forall(member(R,Rows),(assertion(R.coverage>=0),assertion(R.coverage=<100),
                           (R.score==undefined->true;assertion(R.score>= -50),assertion(R.score=<100)))).

test(no_unverified_severity_multiplier) :-
    hypothesis(case{observations:[obs(fever,present,unknown,unknown)]},influenza,_,A),
    hypothesis(case{observations:[obs(fever,present,severe,hours(240))]},influenza,_,B),
    assertion(A.score=:=B.score),assertion(A.metadata_completeness=:=0),
    assertion(B.metadata_completeness=:=100).

test(duration_interval_is_supported) :-
    validate_case(case{observations:[obs(cough,present,mild,hours(24,48))]}).

test(unknown_context_is_not_applicable_adult_profile) :-
    hypothesis(case{observations:[obs(arthralgia,present,mild,hours(24))]},rubella,_,R),
    assertion(R.score==undefined),
    assertion(member(detail(arthralgia,unknown,_,_,unknown),R.missing)).

test(adult_context_enables_profile) :-
    symptom_score(case{observations:[obs(arthralgia,present,mild,hours(24))],
                      context:[ctx(age_group,adult)]},rubella,Score,_,_),assertion(Score>0).

test(single_common_sign_not_sufficient) :-
    inference_report(case{observations:[obs(fever,present,mild,hours(24))]},R),
    assertion(R.status==insufficient_data),
    forall(member(H,R.ranking),assertion(memberchk(H.data_status,[limited_evidence,insufficient_data]))).

test(negative_only_no_forced_hypothesis) :-
    inference_report(case{observations:[obs(fever,absent,unknown,unknown)]},R),
    assertion(R.status==insufficient_data),assertion(R.investigations==[]).

test(forward_multiple_rounds_and_all_groups) :-
    C=case{observations:[obs(fever,present,mild,hours(24))]},forward_closure(C,All,Rounds),
    assertion(Rounds>=3),assertion(member(derived(candidate(influenza),_),All)),
    assertion(member(derived(consider_group(respiratory),_),All)),
    assertion(member(derived(consider_group(intestinal),_),All)),
    findall(X,member(derived(X,_),All),Cs),sort(Cs,Unique),length(Cs,N),length(Unique,N).

test(forward_fixed_point_reproducible) :-
    sample_case(C),forward_closure(C,A,R),forward_closure(C,B,R2),assertion(A==B),assertion(R=:=R2).

test(backward_chain_proved) :-
    sample_case(C),backward_goal(C,consider_group(respiratory),proved,P),
    assertion(P=proof(r06_group,_)).

test(backward_not_proved_not_clinically_false) :-
    backward_goal(case{},candidate(measles),not_proved,missing_goal(candidate(measles))).

test(backward_wrong_goal_cannot_be_proved_by_another_disease) :-
    backward_goal(case{observations:[obs(tenesmus,present,mild,hours(24))]},candidate(varicella),not_proved,_).

test(backward_cycle_guard,
     [setup(assertz(user:production_rule(test_loop,[conclusion(test_cycle)],test_cycle))),
      cleanup(retractall(user:production_rule(test_loop,_,_)))]) :-
    backward_goal(case{},test_cycle,cycle,_).

test(forward_cycles_reach_fixed_point,
     [setup((assertz(user:production_rule(test_seed,[observation(fever,present)],loop_a)),
             assertz(user:production_rule(test_a,[conclusion(loop_a)],loop_b)),
             assertz(user:production_rule(test_b,[conclusion(loop_b)],loop_a)))),
      cleanup((retractall(user:production_rule(test_seed,_,_)),
               retractall(user:production_rule(test_a,_,_)),retractall(user:production_rule(test_b,_,_))))]) :-
    forward_closure(case{observations:[obs(fever,present,mild,hours(24))]},All,Rounds),
    assertion(member(derived(loop_a,_),All)),assertion(member(derived(loop_b,_),All)),assertion(Rounds<10).

test(backward_unknown_functor_not_executed) :- backward_goal(case{},halt,not_proved,_).

test(hypothesis_evidence_lists) :-
    C=case{observations:[obs(koplik_spots,present,unknown,unknown),obs(cough,absent,unknown,unknown)]},
    hypothesis(C,measles,_,R),assertion(member(detail(koplik_spots,present,_,_,_),R.supporting)),
    assertion(member(detail(cough,absent,_,_,_),R.contradicting)),
    assertion(member(detail(fever,unknown,_,_,_),R.missing)).

test(qualitative_positive_lab_support) :-
    covid_lab(detected,L),lab_support(case{labs:[L]},covid19,supports,_).

test(negative_lab_not_exclusion) :-
    covid_lab(not_detected,L),lab_support(case{labs:[L]},covid19,argues_against,E),
    assertion(E=laboratory_evidence(_,_,not_a_diagnosis)).

test(positive_and_negative_lab_conflict) :-
    covid_lab(detected,P),covid_lab(not_detected,N),lab_support(case{labs:[P,N]},covid19,conflicting,_).

test(pending_is_not_negative) :-
    L=lab(sars_cov2_naat,sars_cov_2,respiratory_swab,pending,unknown,unknown,unknown),
    lab_support(case{labs:[L]},covid19,indeterminate,_).

test(invalid_lab_no_support) :-
    L=lab(sars_cov2_naat,sars_cov_2,respiratory_swab,completed,detected,invalid,reviewed),
    lab_support(case{labs:[L]},covid19,indeterminate,_).

test(missing_lab_context_no_support) :-
    L=lab(sars_cov2_naat,sars_cov_2,unknown,completed,detected,valid,unknown),
    lab_support(case{labs:[L]},covid19,indeterminate,_).

test(repeated_marker_no_bonus) :-
    covid_lab(detected,L),lab_support(case{labs:[L]},covid19,S,_),
    lab_support(case{labs:[L,L]},covid19,S,_).

test(lab_does_not_add_numeric_bonus) :-
    O=[obs(fever,present,mild,hours(24))],covid_lab(detected,L),
    hypothesis(case{observations:O},covid19,_,A),
    hypothesis(case{observations:O,labs:[L]},covid19,_,B),
    assertion(A.score=:=B.score),assertion(B.laboratory==supports).

test(ebv_isolated_igg_not_acute_confirmation) :-
    L=lab(ebv_serology_panel,vca_igg,serum,completed,positive,valid,reviewed),
    lab_support(case{labs:[L]},ebv_mononucleosis,indeterminate,_).

test(ebv_marker_pattern) :-
    M=lab(ebv_serology_panel,vca_igm,serum,completed,positive,valid,reviewed),
    E=lab(ebv_serology_panel,ebna_igg,serum,completed,negative,valid,reviewed),
    lab_support(case{labs:[M,E]},ebv_mononucleosis,supports,_).

test(numeric_liver_marker_not_etiology) :-
    L=lab(liver_biochemistry_panel,alt,blood,completed,numeric(200,units_per_litre),valid,reviewed),
    lab_support(case{labs:[L]},hepatitis_a,indeterminate,_).

test(pertussis_pcr_duration_changes_interpretability) :-
    L=lab(pertussis_pcr,bordetella_pertussis,nasopharyngeal_swab,completed,not_detected,valid,unknown),
    lab_support(case{observations:[obs(cough,present,mild,hours(200))],labs:[L]},pertussis,argues_against,_),
    lab_support(case{observations:[obs(cough,present,mild,hours(800))],labs:[L]},pertussis,indeterminate,_).

test(pertussis_pcr_uncertain_interval) :-
    L=lab(pertussis_pcr,bordetella_pertussis,nasopharyngeal_swab,completed,not_detected,valid,hours(650,700)),
    lab_support(case{labs:[L]},pertussis,indeterminate,_).

test(conflicting_onset_does_not_authorize_lab_window) :-
    L=lab(pertussis_pcr,bordetella_pertussis,nasopharyngeal_swab,completed,not_detected,valid,unknown),
    C=case{observations:[obs(cough,present,mild,hours(200)),obs(cough,absent,unknown,unknown)],labs:[L]},
    lab_support(C,pertussis,indeterminate,_).

test(lab_only_forward_candidate) :-
    covid_lab(detected,L),forward_closure(case{labs:[L]},All,_),
    assertion(member(derived(candidate(covid19),proof(r13_laboratory_candidate,_)),All)).

test(gas_does_not_distinguish_scarlet_and_pharyngitis) :-
    L=lab(gas_radt,streptococcus_pyogenes,throat_swab,completed,positive,valid,reviewed),
    lab_support(case{labs:[L]},scarlet_fever,supports,_),
    lab_support(case{labs:[L]},gas_pharyngitis,supports,_).

test(emergency_priority_independent_of_ranking) :-
    C=case{observations:[obs(dyspnea,present,severe,hours(1)),obs(vesicular_rash,present,mild,hours(24))]},
    inference_report(C,R),assertion(R.safety.priority==emergency_assessment),
    assertion(R.safety.alerts\=[]),assertion(member(derived(priority(safety,_),_),R.forward)).

test(conflicting_emergency_sign_keeps_alert) :-
    C=case{observations:[obs(dyspnea,present,mild,unknown),obs(dyspnea,absent,unknown,unknown)]},
    safety_report(C,S),assertion(S.alerts\=[]).

test(known_allergy_restriction) :-
    C=case{context:[ctx(history(serious_beta_lactam_hypersensitivity),present)]},
    restriction_status(C,amoxicillin_reference,amoxicillin_serious_beta_lactam_hypersensitivity,triggered,_).

test(unknown_allergy_not_safe) :-
    restriction_status(case{},amoxicillin_reference,amoxicillin_serious_beta_lactam_hypersensitivity,unknown,_).

test(explicitly_absent_allergy_not_general_safety) :-
    C=case{context:[ctx(history(serious_beta_lactam_hypersensitivity),absent)]},
    restriction_status(C,amoxicillin_reference,amoxicillin_serious_beta_lactam_hypersensitivity,not_triggered,_),
    safety_report(C,S),assertion(S.treatment_safety==unknown).

test(bloody_stool_restriction) :-
    C=case{observations:[obs(blood_in_stool,present,unknown,unknown)]},
    restriction_status(C,loperamide_reference,loperamide_bloody_diarrhea,triggered,_).

test(child_varicella_restriction) :-
    C=case{context:[ctx(age_group,child),ctx(disease(varicella),present)]},
    restriction_status(C,aspirin_reference,aspirin_child_varicella,triggered,_).

test(hiv_not_automatically_immunosuppression) :-
    safety_report(case{conditions:[condition(hiv_infection,present)]},S),
    assertion(member(risk(influenza,hiv_infection,context_unresolved,_),S.chronic_risks)).

test(chronic_warning_and_forward_proof) :-
    C=case{observations:[obs(fever,present,mild,hours(24))],conditions:[condition(asthma,present)],
           context:[ctx(condition_reviewed(asthma),present)]},
    forward_closure(C,All,_),assertion(member(derived(risk_warning(influenza,asthma),_),All)).

test(chronic_subtype_context_not_silently_assumed) :-
    C=case{conditions:[condition(asthma,present)]},safety_report(C,S),
    assertion(member(risk(influenza,asthma,context_unresolved,_),S.chronic_risks)).

test(conflict_questions_before_discrimination) :-
    C=case{observations:[obs(cough,present,mild,hours(24)),obs(cough,absent,unknown,unknown)]},
    clarification_questions(C,[question(symptom(cough),1,0,resolve_conflict(_))|_]).

test(questions_distinguish_competitors) :-
    C=case{observations:[obs(fever,present,mild,hours(24))],context:[ctx(age_group,adult)]},
    clarification_questions(C,Q),assertion(member(question(symptom(_),3,Value,distinguish(_)),Q)),
    once(member(question(symptom(_),3,Value,_),Q)),assertion(Value>0).

test(asked_unknown_not_repeated) :-
    C=case{asked:[symptom(koplik_spots),context(age_group)]},clarification_questions(C,Q),
    assertion(\+member(question(symptom(koplik_spots),_,_,_),Q)),
    assertion(\+member(question(context(age_group),_,_,_),Q)).

test(investigations_are_limited_and_not_orders) :-
    sample_case(C),recommended_investigations(C,R),length(R,N),assertion(N>0),assertion(N=<3),
    forall(member(recommendation(_,_,_,Mode),R),assertion(Mode==clinician_decision_not_order)).

test(pending_component_not_recommended_again) :-
    L=lab(pertussis_pcr,bordetella_pertussis,nasopharyngeal_swab,pending,unknown,unknown,unknown),
    C=case{observations:[obs(paroxysmal_cough,present,mild,hours(48))],labs:[L]},
    recommended_investigations(C,R),assertion(\+member(recommendation(pertussis_pcr,_,_,_),R)).

test(case_isolation) :-
    sample_case(C),inference_report(C,_),inference_report(case{},R),assertion(R.forward==[]).

test(unknown_symptom_rejected,throws(error(domain_error(symptom(invented),_),_))) :-
    validate_case(case{observations:[obs(invented,present,mild,unknown)]}).
test(negative_duration_rejected,throws(error(domain_error(duration(hours(-1)),_),_))) :-
    validate_case(case{observations:[obs(cough,present,mild,hours(-1))]}).
test(inverted_duration_rejected,throws(error(domain_error(duration(hours(48,24)),_),_))) :-
    validate_case(case{observations:[obs(cough,present,mild,hours(48,24))]}).
test(absent_with_severity_rejected,throws(error(domain_error(severity_for_state(absent),_),_))) :-
    validate_case(case{observations:[obs(cough,absent,severe,unknown)]}).
test(unbound_case_rejected,throws(error(instantiation_error,_))) :- inference_report(_, _).
test(non_ground_case_rejected,throws(error(instantiation_error,_))) :- validate_case(case{observations:[_]}).
test(wrong_specimen_rejected,throws(error(domain_error(specimen(sars_cov2_naat,stool),_),_))) :-
    validate_case(case{labs:[lab(sars_cov2_naat,sars_cov_2,stool,completed,positive,valid,reviewed)]}).
test(unknown_target_rejected,throws(error(domain_error(test_analyte(sars_cov2_naat,invented),_),_))) :-
    validate_case(case{labs:[lab(sars_cov2_naat,invented,unknown,pending,unknown,unknown,unknown)]}).

:- end_tests(inference).
