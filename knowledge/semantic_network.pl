% Read-only projection. Medical relations retain their verified assertion and sources.
:- encoding(utf8).

semantic_network_payload(_{nodes:Nodes,edges:Edges,knowledge_version:Version}) :-
    findall(_{type:Type,local_id:Id,label:Label,attributes:Attrs},
            network_node(Type,Id,Label,Attrs),Nodes),
    findall(_{source_type:ST,source_id:S,target_type:TT,target_id:T,relation:R,
              predicate:Predicate,record_key:Key,assertion_id:A,status:Status,
              sources:Sources,attributes:Attrs},
            (network_link(ST,S,TT,T,R,Predicate,Key,A,Attrs),
             network_evidence(A,Status,Sources)),Edges),
    knowledge_version(Version).

network_node(disease,D,N,_{scope:Scope}) :- disease(D,N,Scope).
network_node(symptom,S,N,_{input_group:G,acquisition:Acq}) :- symptom(S,N,G,Acq).
network_node(disease_group,G,N,_{classification:Classification}) :- disease_group(G,N,Classification).
network_node(pathogen,P,N,_{kind:Kind,taxonomic_level:Level}) :- pathogen(P,N,Kind,Level).
network_node(lab_test,T,N,_{method:Method,specimens:Specimens,analytes:Analytes}) :-
    test_definition(T,N,Method,Specimens),
    findall(_{id:A,target:Target,result_kind:Kind,unit:Unit},test_analyte(T,A,Target,Kind,Unit),Analytes).
network_node(chronic_condition,C,N,_{}) :- chronic_condition(C,N).
network_node(treatment,T,N,_{kind:Kind,note:Note,restriction_coverage:Coverage}) :-
    treatment_reference(T,N,Kind,Note),restriction_coverage(T,Coverage).
network_node(contraindication,C,N,_{kind:Kind,condition:Condition}) :- contraindication(C,N,Kind,Condition).

network_evidence(none,structural,[]) :- !.
network_evidence(A,verified,Sources) :-
    verified_assertion(A),
    findall(_{id:S,title:Title,url:URL,locator:Locator},
            (supported_by(A,S,Locator),source(S,Title,URL,_)),Sources).

network_link(disease,D,symptom,S,has_symptom,'symptom_profile/7',Profile,A,
             _{stage:Stage,context:Context,educational_weight:W}) :-
    symptom_profile(Profile,D,Stage,S,Context,W,A).
network_link(disease,D,pathogen,P,caused_by,'caused_by/3',A,A,_{}) :- caused_by(D,P,A).
network_link(disease,D,disease_group,G,member_of,'member_of/2',membership(D,G),none,_{}) :- member_of(D,G).
network_link(disease,D,lab_test,T,investigated_by,'test_relevance/6',marker(A,Analyte),A,
             _{analyte_id:Analyte,role:Role,context:Context}) :- test_relevance(D,T,Analyte,Role,Context,A).
network_link(disease,D,chronic_condition,C,chronic_risk,'condition_risk/5',A,A,
             _{role:Role,required_context:Context}) :- condition_risk(D,C,Role,Context,A).
network_link(disease,D,treatment,T,treatment_reference,'treatment_indication/4',A,A,
             _{context:Context}) :- treatment_indication(D,T,Context,A).
network_link(treatment,T,contraindication,C,has_contraindication,'treatment_restriction/4',A,A,
             _{policy:Policy}) :- treatment_restriction(T,C,Policy,A).
network_link(symptom,Child,symptom,Parent,subtype_of,'symptom_parent/2',hierarchy(Child,Parent),none,_{}) :-
    symptom_parent(Child,Parent).
