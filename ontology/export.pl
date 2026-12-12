% Read-only projection; no patient data and no duplicated medical rules.
:- encoding(utf8).
:- ensure_loaded('../knowledge/rules.pl').
:- ensure_loaded('../knowledge/semantic_network.pl').
:- use_module(library(http/json)).

main :-
    semantic_network_payload(Network),
    findall(_{id:S,disease:D,label:N,order:O,assertion:A,sources:Sources},
      (disease_stage(S,D,N,O,A),verified_assertion(A),network_evidence(A,_,Sources)),Stages),
    findall(_{disease:D,low:L,high:H,kind:K,endpoint:E,assertion:A,sources:Sources},
      (incubation_period(D,hours(L,H),K,E,A),verified_assertion(A),network_evidence(A,_,Sources)),Incubation),
    api_json_value(_{network:Network,stages:Stages,incubation:Incubation},JSON),
    json_write_dict(current_output,JSON,[width(0)]).

% Encode compound metadata as readable Prolog terms, never as executable input.
api_json_value(V,J) :- is_dict(V),!,dict_pairs(V,T,Ps),maplist(json_pair,Ps,Js),dict_pairs(J,T,Js).
api_json_value(V,J) :- is_list(V),!,maplist(api_json_value,V,J).
api_json_value(V,V) :- atomic(V),!.
api_json_value(V,J) :- term_string(V,J,[quoted(true)]).
json_pair(K-V,K-J) :- api_json_value(V,J).
