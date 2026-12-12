"""NetworkX projection of Prolog knowledge and explicitly selected synthetic records."""

from collections import Counter
from copy import deepcopy
import hashlib
import json

import networkx as nx

from models.diagnosis import InputValidationError
from services.prolog import PrologExecutionError
from services.records import RecordNotFound


NODE_TYPES = {
    "patient": "Пациент", "symptom": "Симптом", "disease": "Заболевание",
    "disease_group": "Группа заболеваний", "pathogen": "Возбудитель",
    "lab_test": "Лабораторное исследование", "chronic_condition": "Хроническое состояние",
    "treatment": "Справочное лечение", "contraindication": "Противопоказание / ограничение",
}
RELATIONS = {
    "has_symptom": "Имеет симптом в справочном профиле", "caused_by": "Вызывается возбудителем",
    "member_of": "Принадлежит группе", "investigated_by": "Исследуется с помощью",
    "chronic_risk": "Связан с хроническим фактором риска",
    "treatment_reference": "Имеет справочные сведения о лечении",
    "has_contraindication": "Имеет известное ограничение", "subtype_of": "Является подтипом симптома",
    "observed_symptom": "Наблюдение симптома в обследовании",
    "patient_condition": "Состояние в хроническом анамнезе",
    "has_lab_result": "Запись лабораторного результата",
}
NOTES = [
    "Учебная сеть, не для клинического применения. Путь в графе не является причинной цепочкой или диагнозом.",
    "Связь болезни с симптомом не означает обязательность признака. Учебные веса не являются вероятностями.",
    "Связь с исследованием не означает, что оно самостоятельно подтверждает диагноз; учитываются аналит, роль и контекст.",
    "Лечение представлено справочно. Ограничения неполны; отсутствие ребра не подтверждает безопасность.",
    "Сведения пациента показываются только при явном выборе карточки или одного обследования; состояния и время не объединяются.",
]


def node_id(kind, local_id):
    return f"{kind}:{local_id}"


def edge_id(source, target, relation, record_key):
    value = json.dumps([source, target, relation, record_key], ensure_ascii=False, sort_keys=True)
    return "edge:" + hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]


def selection(values, allowed, field):
    if values is None:
        return None
    if not isinstance(values, (list, tuple, set)) or any(not isinstance(v, str) or v not in allowed for v in values):
        raise InputValidationError(field, "Неизвестный тип узла или связи.")
    return set(values)


class SemanticNetworkService:
    def __init__(self, prolog, records):
        self.prolog, self.records = prolog, records

    def build_graph(self, *, patient_id=None, encounter_id=None):
        if patient_id is not None and encounter_id is not None:
            raise InputValidationError("context", "Выберите карточку или одно обследование.")
        data = self.prolog.request("semantic_network")
        graph = nx.MultiDiGraph(knowledge_version=data["knowledge_version"],
                                knowledge_sha256=self.prolog.knowledge_fingerprint(), warnings=[], context=None)
        for row in data["nodes"]:
            kind = row["type"]
            ident = node_id(kind, row["local_id"])
            if kind not in NODE_TYPES or ident in graph:
                raise PrologExecutionError("Некорректная или повторная сущность сети.")
            graph.add_node(ident, id=ident, type=kind, local_id=row["local_id"], label=row["label"],
                           type_label=NODE_TYPES[kind], attributes=deepcopy(row["attributes"]), provenance="prolog")
        for row in data["edges"]:
            source, target = node_id(row["source_type"], row["source_id"]), node_id(row["target_type"], row["target_id"])
            attributes = {k: deepcopy(row[k]) for k in ("predicate", "assertion_id", "status", "sources", "attributes")}
            if attributes["assertion_id"] == "none":
                attributes["assertion_id"] = None
            self._add_edge(graph, source, target, row["relation"], row["record_key"], provenance="prolog", **attributes)
        if patient_id is not None:
            self._add_patient(graph, self.records.get_patient(patient_id))
        if encounter_id is not None:
            encounter = self.records.get_encounter(encounter_id)
            self._add_patient(graph, encounter["patient_snapshot"], encounter)
        return graph

    @staticmethod
    def _add_edge(graph, source, target, relation, record_key, **attributes):
        # NetworkX would silently create untyped dangling nodes without this check.
        if source not in graph or target not in graph or relation not in RELATIONS:
            raise PrologExecutionError("Связь сети ссылается на неизвестную сущность или тип отношения.")
        ident = edge_id(source, target, relation, record_key)
        if graph.has_edge(source, target, key=ident):
            raise PrologExecutionError("Повтор идентификатора связи сети.")
        graph.add_edge(source, target, key=ident, id=ident, source=source, target=target,
                       relation=relation, label=RELATIONS[relation], **attributes)

    def _add_patient(self, graph, patient, encounter=None):
        if patient.get("is_synthetic") is not True:
            raise InputValidationError("patient", "Допустимы только вымышленные карточки.")
        ident = node_id("patient", patient["id"])
        graph.add_node(ident, id=ident, type="patient", local_id=patient["id"], label=patient["full_name"],
                       type_label=NODE_TYPES["patient"], provenance="synthetic_record",
                       attributes={k: deepcopy(patient[k]) for k in
                                   ("age_months", "sex", "is_synthetic", "conditions_completeness")})
        context = {"patient_id": patient["id"], "encounter_id": encounter["id"] if encounter else None,
                   "observed_at": encounter["observed_at"] if encounter else None,
                   "mode": "encounter_snapshot" if encounter else "current_card"}
        graph.graph["context"] = context
        if encounter and encounter["diagnosis"]:
            graph.graph["warnings"].append("Наблюдения из сохранённого обследования наложены на текущую справочную сеть; диагнозы и ограничения заново не вычисляются.")
        for i, condition in enumerate(patient["conditions"]):
            self._record_edge(graph, ident, "chronic_condition", condition["condition_id"],
                              "patient_condition", [context["mode"], context["encounter_id"], condition["condition_id"]],
                              condition, context)
        if encounter:
            for i, observation in enumerate(encounter["observations"]):
                self._record_edge(graph, ident, "symptom", observation["symptom_id"], "observed_symptom",
                                  [encounter["id"], "observation", i], observation, context)
            for i, lab in enumerate(encounter["labs"]):
                self._record_edge(graph, ident, "lab_test", lab["test_id"], "has_lab_result",
                                  [encounter["id"], "lab", i], lab, context)

    def _record_edge(self, graph, source, kind, local_id, relation, record_key, value, context):
        target = node_id(kind, local_id)
        if target not in graph:
            graph.graph["warnings"].append(f"Запись {relation} с ID {local_id} отсутствует в текущем справочнике и не добавлена в сеть.")
            return
        self._add_edge(graph, source, target, relation, record_key, provenance="synthetic_record",
                       predicate=None, assertion_id=None, status="recorded", sources=[],
                       attributes={**deepcopy(value), **context})

    @staticmethod
    def require_node(graph, ident):
        if not isinstance(ident, str) or not ident or len(ident) > 200:
            raise InputValidationError("node", "Укажите стабильный идентификатор объекта.")
        if ident not in graph:
            raise RecordNotFound("Объект сети не найден.")

    def filter_graph(self, graph, *, types=None, relations=None, focus=None, depth=1):
        types = selection(types, NODE_TYPES, "types")
        relations = selection(relations, RELATIONS, "relations")
        filtered = graph.subgraph([n for n, d in graph.nodes(data=True) if types is None or d["type"] in types]).copy()
        if relations is not None:
            filtered.remove_edges_from([(s, t, k) for s, t, k, d in filtered.edges(keys=True, data=True)
                                        if d["relation"] not in relations])
        if focus is not None:
            return self.related_objects(filtered, focus, depth)
        return filtered

    def related_objects(self, graph, ident, depth=1):
        self.require_node(graph, ident)
        if isinstance(depth, bool) or not isinstance(depth, int) or not 0 <= depth <= 3:
            raise InputValidationError("depth", "Глубина должна быть целым числом от 0 до 3.")
        nodes = nx.single_source_shortest_path_length(graph.to_undirected(), ident, cutoff=depth)
        return graph.subgraph(nodes).copy()

    @staticmethod
    def get_nodes(graph):
        return [deepcopy(graph.nodes[n]) for n in sorted(graph)]

    @staticmethod
    def get_edges(graph):
        return sorted((deepcopy(d) for *_, d in graph.edges(data=True, keys=True)), key=lambda d: d["id"])

    def neighbors(self, graph, ident, direction="both"):
        self.require_node(graph, ident)
        if direction not in {"both", "out", "in"}:
            raise InputValidationError("direction")
        found = set()
        if direction in {"both", "out"}:
            found.update(graph.successors(ident))
        if direction in {"both", "in"}:
            found.update(graph.predecessors(ident))
        edges = [e for e in self.get_edges(graph) if
                 (direction in {"both", "out"} and e["source"] == ident) or
                 (direction in {"both", "in"} and e["target"] == ident)]
        return {"node_id": ident, "direction": direction,
                "nodes": [deepcopy(graph.nodes[n]) for n in sorted(found)], "edges": edges}

    def node_info(self, graph, ident):
        self.require_node(graph, ident)
        return {"node": deepcopy(graph.nodes[ident]), **self.neighbors(graph, ident)}

    def search(self, graph, query=""):
        if not isinstance(query, str) or len(query) > 200:
            raise InputValidationError("q")
        query = query.strip().casefold()
        return [n for n in self.get_nodes(graph) if query in n["label"].casefold() or query in n["id"].casefold()]

    def find_path(self, graph, source, target, direction="both"):
        self.require_node(graph, source)
        self.require_node(graph, target)
        if direction not in {"both", "out"}:
            raise InputValidationError("direction")
        view = graph.to_undirected() if direction == "both" else graph
        try:
            path = nx.shortest_path(view, source, target)
        except nx.NetworkXNoPath:
            return {"found": False, "node_ids": [], "edges": [], "direction": direction,
                    "note": "Путь в выбранном наборе отношений не найден; это не доказывает отсутствия медицинской связи."}
        edges = self.get_edges(graph)
        steps = [[e for e in edges if (e["source"], e["target"]) == (a, b) or
                  (direction == "both" and (e["target"], e["source"]) == (a, b))] for a, b in zip(path, path[1:])]
        return {"found": True, "node_ids": path, "nodes": [deepcopy(graph.nodes[n]) for n in path],
                "steps": steps, "edges": [e for step in steps for e in step], "length": len(path) - 1,
                "direction": direction, "note": NOTES[0]}

    @staticmethod
    def statistics(graph):
        types = Counter(d["type"] for _, d in graph.nodes(data=True))
        relations = Counter(d["relation"] for *_, d in graph.edges(data=True, keys=True))
        return {"nodes": graph.number_of_nodes(), "edges": graph.number_of_edges(),
                "node_types": {kind: types[kind] for kind in NODE_TYPES},
                "relation_types": {kind: relations[kind] for kind in RELATIONS},
                "components": nx.number_weakly_connected_components(graph) if graph else 0}

    def serialize(self, graph):
        positions = nx.spring_layout(graph, seed=10, iterations=70, weight=None, scale=500) if graph else {}
        nodes = self.get_nodes(graph)
        for node in nodes:
            xy = positions[node["id"]]
            node["position"] = {"x": round(float(xy[0]), 3), "y": round(float(xy[1]), 3)}
        return {"nodes": nodes, "edges": self.get_edges(graph), "statistics": self.statistics(graph),
                "node_types": NODE_TYPES, "relation_types": RELATIONS, "notes": list(NOTES),
                "knowledge_version": graph.graph["knowledge_version"],
                "knowledge_sha256": graph.graph["knowledge_sha256"],
                "warnings": graph.graph["warnings"], "context": graph.graph["context"]}
