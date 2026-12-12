:- encoding(utf8).
:- use_module(library(plunit)).
:- ensure_loaded('../knowledge/api_bridge.pl').

:- begin_tests(api_bridge).

request(JSON,Reply) :- atom_json_dict(A,JSON,[]),atom_codes(A,Codes),
    api_bridge_request(Codes,Output),atom_json_dict(Output,Reply,[]).
empty_case(_{observations:[],labs:[],conditions:[],context:[],asked:[]}).

test(catalog_count) :- request(_{operation:"diseases"},R),assertion(R.ok==true),length(R.data,15).
test(unicode_catalog) :- request(_{operation:"diseases"},R),member(D,R.data),D.id=="influenza",!,assertion(D.name=="Сезонный грипп").
test(semantic_network_counts) :-
    semantic_network_payload(R),length(R.nodes,114),length(R.edges,194).
test(semantic_network_has_no_dangling_links) :-
    semantic_network_payload(R),
    forall(member(E,R.edges),
           (member(S,R.nodes),S.type==E.source_type,S.local_id==E.source_id,
            member(T,R.nodes),T.type==E.target_type,T.local_id==E.target_id)).
test(semantic_network_medical_sources) :-
    semantic_network_payload(R),
    forall((member(E,R.edges),E.status==verified),
           (verified_assertion(E.assertion_id),E.sources\==[])).
test(semantic_network_json_transport) :-
    request(_{operation:"semantic_network"},R),assertion(R.ok==true),
    member(N,R.data.nodes),N.local_id=="influenza",!,assertion(N.type=="disease").
test(explanation_reference_is_existing_knowledge) :-
    request(_{operation:"explanation_reference"},R),assertion(R.ok==true),
    length(R.data.rules,14),member(A,R.data.assertions),A.id=="sym_influenza_fever",!,
    assertion(A.sources\==[]).
test(explanation_feature_decomposition) :-
    explanation_component_row(6,component(cough_group,3,1.5,2,
        [evidence(cough,present,2,a),evidence(dry_cough,absent,1,b)]),R),
    R.features=[First,Second],assertion(First.group_contribution=:=2),
    assertion(Second.group_contribution=:= -0.5),
    assertion(First.factor=:=1),assertion(Second.factor=:= -0.5).
test(explanation_components_transport) :-
    request(_{operation:"explanation_components",case:[_{disease:"influenza",components:[
        _{functor:"component",args:["cough_group",3,3,1,[
            _{functor:"evidence",args:["cough","present",1,"sym_influenza_cough"]}]]}]}]},R),
    assertion(R.ok==true),R.data=[Row],assertion(Row.denominator=:=3),
    Row.groups=[Group],Group.features=[Feature],assertion(Feature.score_contribution=:=100).
test(empty_case) :- empty_case(C),request(_{operation:"diagnose",case:C},R),assertion(R.ok==true),
    assertion(R.data.status=="insufficient_data"),assertion(R.data.forward==[]).
test(compound_serialization) :- api_json_value(proof(test,[unknown]),J),
    assertion(J.functor==proof),assertion(J.args==[test,[unknown]]).
test(invalid_operation) :- request(_{operation:"halt"},R),assertion(R.ok==false),assertion(R.error=="invalid_input").
test(malformed_json) :- atom_codes('{',Codes),api_bridge_request(Codes,A),atom_json_dict(A,R,[]),assertion(R.ok==false).
test(failed_dispatch_is_validation_error) :- request(_{operation:"diagnose",case:_{}},R),assertion(R.ok==false).
test(injection_is_an_atom_not_code) :-
    empty_case(C),Bad=C.put(observations,[_{symptom_id:"cough),assertz(stage6_injected),halt.%",state:"present",severity:"unknown",duration_hours:null}]),
    request(_{operation:"diagnose",case:Bad},R),assertion(R.error=="invalid_input"),
    assertion(\+current_predicate(stage6_injected/0)).

:- end_tests(api_bridge).
