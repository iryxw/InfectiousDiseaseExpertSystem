% Transport only: JSON data is never read as Prolog source or called as a goal.
:- encoding(utf8).
:- ensure_loaded('rules.pl').
:- use_module(library(http/json)).
:- use_module(library(time)).
:- ensure_loaded('semantic_network.pl').

api_bridge_request(Codes, Reply) :-
    catch(call_with_time_limit(10, (api_dispatch_codes(Codes, Payload) -> true
                                   ; domain_error(api_request,invalid))),
          Error, api_error_payload(Error, Payload)),
    atom_json_dict(Reply, Payload, [as(atom),width(0)]).

api_dispatch_codes(Codes, Payload) :-
    atom_codes(Input, Codes),atom_json_dict(Input, Request, []),
    get_dict(operation,Request,Operation),
    api_operation(Operation,Request,Data),api_json_value(Data,JSON),
    Payload=_{ok:true,data:JSON}.

api_operation("diseases",_,Rows) :- !,
    findall(_{id:D,name:Label,scope:Scope,groups:Groups},
            (disease(D,Label,Scope),findall(G,member_of(D,G),Groups)),Rows).
api_operation("symptoms",_,Rows) :- !,
    findall(_{id:S,name:Label,input_group:Group,acquisition:Acquisition},
            symptom(S,Label,Group,Acquisition),Rows).
api_operation("tests",_,Rows) :- !,
    findall(_{id:T,name:Label,method:Method,specimens:Specimens,analytes:Analytes},
            (test_definition(T,Label,Method,Specimens),
             findall(_{id:A,target:Target,result_kind:Kind,unit:Unit},
                     test_analyte(T,A,Target,Kind,Unit),Analytes)),Rows).
api_operation("ping",_,true) :- !, 5 is 2+3.
api_operation("conditions",_,Rows) :- !,
    findall(_{id:Id,name:Name},chronic_condition(Id,Name),Rows).
api_operation("semantic_network",_,Data) :- !, semantic_network_payload(Data).
api_operation("explanation_reference",_,Data) :- !,
    findall(_{id:A,status:Status,sources:Sources},
            (knowledge_assertion(A,Status,_),assertion_sources(A,Sources)),Assertions),
    findall(_{id:Id,conditions:Conditions,conclusion:Conclusion},
            (production_rule(Id,C0,G0),copy_term(C0-G0,Conditions-Conclusion),
             numbervars(Conditions-Conclusion,0,_)),Rules),
    findall(_{assertion:A,required_context:Context},condition_risk(_,_,_,Context,A),Risks),
    findall(_{id:Id,name:N},explanation_name(Id,N),Names),
    knowledge_version(Version),
    Data=_{assertions:Assertions,rules:Rules,risks:Risks,names:Names,knowledge_version:Version}.
api_operation("explanation_components",Request,Rows) :- !,
    get_dict(case,Request,JSON),must_be(list,JSON),
    maplist(explanation_row,JSON,Rows).
api_operation("ui_reference",_,Data) :- !,
    knowledge_statistics(Statistics),
    findall(_{id:G,name:N},disease_group(G,N,_),Groups),
    findall(_{id:P,name:N},pathogen(P,N,_,_),Pathogens),
    findall(_{id:S,title:N,url:U,reviewed_at:Date},source(S,N,U,Date),Sources),
    findall(_{id:C,name:N},contraindication(C,N,_,_),Restrictions),
    findall(_{id:T,name:N,note:Note,restrictions:Rs,sources:Ss},
      (treatment_reference(T,N,_,Note),
       findall(R,(treatment_restriction(T,R,_,A),verified_assertion(A)),Rs),
       findall(S,(ui_treatment_assertion(T,A),verified_assertion(A),supported_by(A,S,_)),S0),sort(S0,Ss)),Treatments),
    findall(_{id:D,characteristics:C,treatments:Ts,sources:Ss},
      (disease(D,_,_),disease_characteristics(D,C),
       findall(T,(treatment_indication(D,T,_,A),verified_assertion(A)),Ts),
       findall(S,(ui_disease_assertion(D,A),verified_assertion(A),supported_by(A,S,_)),S0),sort(S0,Ss)),Diseases),
    Data=_{statistics:Statistics,groups:Groups,pathogens:Pathogens,sources:Sources,
           restrictions:Restrictions,treatments:Treatments,diseases:Diseases}.
api_operation("validate",Request,true) :- !,
    get_dict(case,Request,JSON),api_case(JSON,Case),validate_case(Case).
api_operation("diagnose",Request,Report) :- !,
    get_dict(case,Request,JSON),api_case(JSON,Case),inference_report(Case,Report).
api_operation("questions",Request,Questions) :- !,
    get_dict(case,Request,JSON),api_case(JSON,Case),clarification_questions(Case,Questions).
api_operation(Operation,_,_) :- domain_error(api_operation,Operation).

ui_disease_assertion(D,A) :- caused_by(D,_,A).
ui_disease_assertion(D,A) :- related_symptom(D,_,_,A).
ui_disease_assertion(D,A) :- related_test(D,_,_,_,A).
ui_disease_assertion(D,A) :- treatment_indication(D,_,_,A).
ui_treatment_assertion(T,A) :- treatment_indication(_,T,_,A).
ui_treatment_assertion(T,A) :- treatment_restriction(T,_,_,A).

% Presentation projections of existing components. No new diagnostic inference.
explanation_name(Id,N) :- disease(Id,N,_).
explanation_name(Id,N) :- symptom(Id,N,_,_).
explanation_name(Id,N) :- test_definition(Id,N,_,_).
explanation_name(Id,N) :- chronic_condition(Id,N).
explanation_name(Id,N) :- contraindication(Id,N,_,_).
explanation_name(Id,N) :- treatment_reference(Id,N,_,_).
explanation_name(Id,N) :- disease_group(Id,N,_).
explanation_name(Id,N) :- pathogen(Id,N,_,_).

explanation_row(J,_{disease:D,denominator:Z,groups:Groups}) :-
    api_atom(J.disease,D),require(disease(D,_,_),disease(D)),
    maplist(explanation_component,J.components,Components),
    findall(Cap,member(component(_,Cap,_,_,_),Components),Caps),sum_list(Caps,Z),
    maplist(explanation_component_row(Z),Components,Groups).
explanation_component(J,component(G,Cap,Contribution,Known,Used)) :-
    J.functor=="component",J.args=[GS,Cap,Contribution,Known,Items],
    api_atom(GS,G),maplist(must_be(number),[Cap,Contribution,Known]),
    maplist(explanation_evidence,Items,Used).
explanation_evidence(J,evidence(S,State,W,A)) :-
    J.functor=="evidence",J.args=[SS,VS,W,AS],
    api_atom(SS,S),api_atom(VS,State),api_atom(AS,A),
    require(state_factor(State,_),state(State)),must_be(number,W),require(W>0,weight(W)).
explanation_component_row(Z,component(G,Cap,C,K,Used),
                          _{group:G,cap:Cap,contribution:C,known_weight:K,features:Features}) :-
    findall(W,member(evidence(_,_,W,_),Used),Weights),sum_list(Weights,TotalWeight),
    maplist(explanation_feature(Z,Cap,TotalWeight),Used,Features).
explanation_feature(Z,Cap,TotalWeight,evidence(S,State,W,A),
                    _{symptom:S,state:State,weight:W,factor:F,group_contribution:C,
                      score_contribution:Points,assertion:A}) :-
    state_factor(State,F),C is Cap*W*F/TotalWeight,
    (Z=:=0 -> Points=0;Points is 100*C/Z).

api_error_payload(error(Formal,_),_{ok:false,error:Code}) :- !,
    ((Formal=domain_error(_,_);Formal=type_error(_,_);Formal==instantiation_error;
      Formal=syntax_error(_);Formal=existence_error(key,_,_)) -> Code=invalid_input
    ;Code=engine_error).
api_error_payload(_,_{ok:false,error:engine_error}).

% Explicit constructors, not atom_to_term/read_term. Python supplies the full shape.
api_case(JSON,case{observations:Observations,labs:Labs,conditions:Conditions,context:Context,asked:Asked}) :-
    maplist(api_observation,JSON.observations,Observations),
    maplist(api_lab,JSON.labs,Labs),maplist(api_condition,JSON.conditions,Conditions),
    maplist(api_context,JSON.context,Context),maplist(api_asked,JSON.asked,Asked).
api_atom(Value,Atom) :- atom_string(Atom,Value).
api_duration(null,unknown) :- !.
api_duration(N,hours(N)) :- number(N),!.
api_duration(JSON,hours(L,H)) :- L=JSON.min,H=JSON.max.
api_observation(J,obs(S,State,Severity,Duration)) :-
    api_atom(J.symptom_id,S),api_atom(J.state,State),api_atom(J.severity,Severity),
    api_duration(J.duration_hours,Duration).
api_condition(J,condition(Id,State)) :- api_atom(J.condition_id,Id),api_atom(J.state,State).
api_lab(J,lab(T,A,Specimen,Workflow,Value,Quality,Timing)) :-
    api_atom(J.test_id,T),api_atom(J.analyte_id,A),api_atom(J.specimen,Specimen),
    api_atom(J.workflow,Workflow),api_lab_value(J.value,Value),api_atom(J.quality,Quality),
    (J.timing=="reviewed"->Timing=reviewed;api_duration(J.timing,Timing)).
api_lab_value(null,unknown) :- !.
api_lab_value(J,numeric(N,Unit)) :- is_dict(J),!,N=J.number,api_atom(J.unit,Unit).
api_lab_value(String,Value) :- api_atom(String,Value).
api_context(J,ctx(Key,Value)) :-
    api_context_key(J,Key),api_atom(J.value,Value).
api_context_key(J,Key) :-
    api_atom(J.kind,Kind),
    (memberchk(Kind,[age_group,immunosuppression])->Key=Kind
    ;memberchk(Kind,[condition_reviewed,history,disease,stage]),api_atom(J.id,Id),
     compound_name_arguments(Key,Kind,[Id])).
api_asked(J,Term) :-
    api_atom(J.kind,Kind),api_atom(J.id,Id),
    (memberchk(Kind,[symptom,metadata,context])->compound_name_arguments(Term,Kind,[Id])
    ;Kind==lab,api_atom(J.analyte_id,A),Term=lab(Id,A)).

% Lossless JSON representation of proof terms; no string parsing in Python.
api_json_value(Value,Value) :- (number(Value);string(Value)),!.
api_json_value(List,JSON) :- is_list(List),!,maplist(api_json_value,List,JSON).
api_json_value(Value,Value) :- atom(Value),!.
api_json_value(Dict,JSON) :- is_dict(Dict),!,
    dict_pairs(Dict,_,Pairs),maplist(api_json_pair,Pairs,Converted),dict_pairs(JSON,json,Converted).
api_json_value(Term,_{functor:Name,args:Args}) :-
    compound_name_arguments(Term,Name,Values),maplist(api_json_value,Values,Args).
api_json_pair(Key-Value,Key-JSON) :- api_json_value(Value,JSON).
