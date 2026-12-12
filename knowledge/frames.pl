% Учебная структура фреймов. Медицинские свойства не копируются из facts.pl.
:- encoding(utf8).
:- ensure_loaded('facts.pl').
:- use_module(library(error)).
:- dynamic frame/1, frame_parent/2, frame_slot/3.

frame(entity).
frame(infection).
frame(group(Group)) :- disease_group(Group, _, _).
frame(disease(Disease)) :- disease(Disease, _, _).

frame_parent(infection, entity).
frame_parent(group(Group), infection) :- disease_group(Group, _, _).
% Первый раздел — только основной раздел навигации. Все N:M связи остаются в member_of/2.
frame_parent(disease(Disease), group(Group)) :-
    disease(Disease, _, _), once(member_of(Disease, Group)).

frame_slot(entity, display_label, "Объект знаний").
frame_slot(entity, source_policy, verified_only).
frame_slot(infection, display_label, "Инфекционное заболевание").
frame_slot(infection, clinical_use, educational_only).
frame_slot(infection, treatment_policy, reference_only_no_prescription).
frame_slot(infection, safety_status, unknown).
frame_slot(infection, observation_policy, explicit_present_absent_unknown).
frame_slot(group(Group), display_label, Label) :- disease_group(Group, Label, _).
frame_slot(disease(Disease), display_label, Label) :- disease(Disease, Label, _).
frame_slot(disease(Disease), scope, Scope) :- disease(Disease, _, Scope).

% +Frame, -Path. Проверка полной цепочки, в том числе при наличии локального слота.
frame_lineage(Frame, Path) :-
    must_be(ground, Frame), frame(Frame), frame_lineage_(Frame, [], Path).

frame_lineage_(Frame, Seen, [Frame|Rest]) :-
    ( memberchk(Frame, Seen) ->
        throw(error(cyclic_frame(Frame), frame_lineage/2))
    ; frame(Frame),
      findall(Parent, frame_parent(Frame, Parent), Parents),
      ( Parents = [] -> Rest = []
      ; Parents = [Parent] -> frame_lineage_(Parent, [Frame|Seen], Rest)
      ; throw(error(ambiguous_frame_parents(Frame), frame_lineage/2))
      )
    ).

% +Frame, +Slot, -Value, -Path: ближайшее значение перекрывает значение предка.
inherited_slot(Frame, Slot, Value, Path) :-
    must_be(atom, Slot), frame_lineage(Frame, Lineage),
    nearest_slot(Lineage, Slot, Value, Path).

nearest_slot([Frame|Rest], Slot, Value, Path) :-
    ( once(frame_slot(Frame, Slot, Local)) -> Value = Local, Path = [Frame]
    ; nearest_slot(Rest, Slot, Value, Tail), Path = [Frame|Tail]
    ).

frame_characteristics(Frame, Slots) :-
    frame_lineage(Frame, Lineage),
    findall(Slot, (member(Ancestor, Lineage), frame_slot(Ancestor, Slot, _)), Names),
    sort(Names, Unique),
    findall(slot(Slot, Value, Path),
            (member(Slot, Unique), inherited_slot(Frame, Slot, Value, Path)), Slots).
