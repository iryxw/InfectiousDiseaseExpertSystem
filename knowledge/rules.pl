% Справочные запросы и подключение учебного вывода. Назначений лечения нет.
:- encoding(utf8).
:- ensure_loaded('facts.pl').
:- ensure_loaded('frames.pl').
:- use_module(library(error)).

verified_assertion(Id) :-
    knowledge_assertion(Id, verified, _),
    once((supported_by(Id, Source, _), source_scope(Source, reviewed_page, _))).

assertion_sources(Id, Sources) :-
    knowledge_assertion(Id, _, _),
    findall(evidence(Source, Title, URL, Locator),
            (supported_by(Id, Source, Locator), source(Source, Title, URL, _)), Sources).

related_symptom(Disease, Symptom, Weight, Assertion) :-
    disease(Disease, _, _), symptom(Symptom, _, _, _),
    symptom_profile(_, Disease, any_stage, Symptom, _, Weight, Assertion),
    verified_assertion(Assertion).

disease_symptoms(Disease, Symptoms) :-
    disease(Disease, _, _),
    findall(Symptom, related_symptom(Disease, Symptom, _, _), Found),
    sort(Found, Symptoms).

related_test(Disease, Test, Analyte, Role, Assertion) :-
    disease(Disease, _, _), test_definition(Test, _, _, _),
    test_relevance(Disease, Test, Analyte, Role, _, Assertion),
    test_analyte(Test, Analyte, _, _, _), verified_assertion(Assertion).

disease_tests(Disease, Tests) :-
    disease(Disease, _, _),
    findall(Test, related_test(Disease, Test, _, _, _), Found), sort(Found, Tests).

disease_stages(Disease, Coverage, Stages) :-
    disease(Disease, _, _), stage_coverage(Disease, Coverage),
    findall(stage(Stage, Label, Order),
            (disease_stage(Stage, Disease, Label, Order, Id), verified_assertion(Id)), Stages).

disease_characteristics(Disease, Characteristics) :-
    disease(Disease, Label, Scope),
    findall(Group, member_of(Disease, Group), Groups),
    findall(Pathogen, (caused_by(Disease, Pathogen, Id), verified_assertion(Id)), Pathogens),
    disease_symptoms(Disease, Symptoms), disease_tests(Disease, Tests),
    disease_stages(Disease, StageCoverage, Stages),
    findall(incubation(Period, Kind, Endpoint, Id),
            (incubation_period(Disease, Period, Kind, Endpoint, Id), verified_assertion(Id)), Incubation),
    Characteristics = disease_info{label:Label, scope:Scope, groups:Groups,
        pathogens:Pathogens, symptoms:Symptoms, tests:Tests, stages:Stages,
        stage_coverage:StageCoverage, incubation:Incubation}.

% Белый список отношений; call/1 с пользовательским вводом отсутствует.
known_relation(member_of, Disease, Group) :- member_of(Disease, Group).
known_relation(caused_by, Disease, Pathogen) :-
    caused_by(Disease, Pathogen, Id), verified_assertion(Id).
known_relation(symptom, Disease, Symptom) :- related_symptom(Disease, Symptom, _, _).
known_relation(test, Disease, Test) :- disease_tests(Disease, Tests), member(Test, Tests).
known_relation(stage, Disease, Stage) :-
    disease_stage(Stage, Disease, _, _, Id), verified_assertion(Id).
known_relation(treatment_reference, Disease, Treatment) :-
    treatment_indication(Disease, Treatment, _, Id), verified_assertion(Id).
known_relation(restriction, Treatment, Restriction) :-
    treatment_restriction(Treatment, Restriction, _, Id), verified_assertion(Id).

% Недоказанность связи — unknown, а не клиническое отрицание.
relation_status(Type, Left, Right, Status) :-
    must_be(atom, Type), must_be(atom, Left), must_be(atom, Right),
    ( once(known_relation(Type, Left, Right)) -> Status = documented
    ; Status = unknown
    ).

seasonal_reference(Disease, Region, Pattern, Assertion) :-
    season_profile(Disease, Region, Pattern, _, Assertion), verified_assertion(Assertion).

% Полнота справочника; оценка безопасности для пациента не выполняется.
treatment_safety(Treatment, unknown, known_restrictions(Restrictions)) :-
    treatment_reference(Treatment, _, _, _),
    findall(Restriction,
            (treatment_restriction(Treatment, Restriction, _, Id), verified_assertion(Id)),
            Restrictions).

symptom_ancestor(Child, Ancestor) :-
    must_be(atom, Child), symptom(Child, _, _, _),
    symptom_ancestor_(Child, Ancestor, [Child]).

symptom_ancestor_(Child, Ancestor, Seen) :-
    symptom_parent(Child, Parent),
    ( memberchk(Parent, Seen) ->
        throw(error(cyclic_symptom_hierarchy(Parent), symptom_ancestor/2))
    ; ( Ancestor = Parent
      ; symptom_ancestor_(Parent, Ancestor, [Parent|Seen])
      )
    ).

% Перечень ссылок на утверждения для аудита источников.
medical_assertion_reference(Id) :- caused_by(_, _, Id).
medical_assertion_reference(Id) :- symptom_profile(_, _, _, _, _, _, Id).
medical_assertion_reference(Id) :- incubation_period(_, _, _, _, Id).
medical_assertion_reference(Id) :- incubation_note(_, _, Id).
medical_assertion_reference(Id) :- test_relevance(_, _, _, _, _, Id).
medical_assertion_reference(Id) :- condition_risk(_, _, _, _, Id).
medical_assertion_reference(Id) :- disease_stage(_, _, _, _, Id).
medical_assertion_reference(Id) :- stage_symptom(_, _, Id).
medical_assertion_reference(Id) :- season_profile(_, _, _, _, Id).
medical_assertion_reference(Id) :- treatment_indication(_, _, _, Id).
medical_assertion_reference(Id) :- treatment_restriction(_, _, _, Id).
medical_assertion_reference(Id) :- etiology_context(_, _, Id).
medical_assertion_reference(Id) :- medical_inference_policy(_, _, Id).

knowledge_statistics(Statistics) :-
    findall(D, disease(D, _, _), Diseases), length(Diseases, DiseaseCount),
    findall(S, symptom(S, _, _, _), Symptoms), length(Symptoms, SymptomCount),
    findall(T, test_definition(T, _, _, _), Tests), length(Tests, TestCount),
    findall(P, symptom_profile(P, _, _, _, _, _, _), Profiles), length(Profiles, ProfileCount),
    findall(A, knowledge_assertion(A, _, _), Assertions), length(Assertions, AssertionCount),
    findall(Src, source(Src, _, _, _), Sources), length(Sources, SourceCount),
    Statistics = statistics{diseases:DiseaseCount, symptoms:SymptomCount,
        tests:TestCount, symptom_links:ProfileCount, assertions:AssertionCount, sources:SourceCount}.

:- ensure_loaded('inference.pl').
