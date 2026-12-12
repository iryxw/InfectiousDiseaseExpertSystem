"""Offline OWL projection and isolated Owlready2 reader. Prolog owns medical facts."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import types

import owlready2 as ow

ROOT = Path(__file__).resolve().parents[1]
OWL_PATH = ROOT / "ontology" / "infectious-diseases.owl"
IRI = "https://example.org/infectious-disease-expert-system/ontology#"
CLASSES = {
    "patient": "Patient", "symptom": "Symptom", "disease": "Disease",
    "disease_group": "DiseaseGroup", "pathogen": "Pathogen", "lab_test": "LaboratoryTest",
    "test_result": "TestResult", "treatment": "Treatment", "contraindication": "Contraindication",
    "chronic_condition": "ChronicCondition", "disease_stage": "DiseaseStage", "examination": "Examination",
}
RELATIONS = {
    "has_symptom": "hasSymptom", "caused_by": "causedBy", "member_of": "belongsToGroup",
    "investigated_by": "detectedBy", "chronic_risk": "hasChronicRisk",
    "treatment_reference": "hasTreatment", "has_contraindication": "hasContraindication",
    "subtype_of": "symptomSubtypeOf",
}


def export_payload():
    result = subprocess.run(["swipl", "-q", "-s", str(ROOT / "ontology/export.pl"),
                             "-g", "main", "-t", "halt"],
                            capture_output=True, encoding="utf-8", check=True, timeout=30)
    return json.loads(result.stdout)


def fingerprint():
    digest = hashlib.sha256()
    for path in sorted((ROOT / "knowledge").glob("*.pl")):
        digest.update(path.name.encode("utf-8") + b"\0" + path.read_bytes())
    return digest.hexdigest()


def build_ontology(path=OWL_PATH):
    payload = export_payload()
    world = ow.World()
    onto = world.get_ontology(IRI)
    with onto:
        entity = types.new_class("Entity", (ow.Thing,))
        classes = {key: types.new_class(value, (entity,)) for key, value in CLASSES.items()}
        observation = types.new_class("SymptomObservation", (entity,))
        ow.AllDisjoint([*classes.values(), observation])
        annotations = {key: types.new_class(key, (ow.AnnotationProperty,)) for key in
                       ("stableId", "prologMetadata", "evidence", "knowledgeSHA256", "knowledgeVersion")}
        onto.metadata.knowledgeSHA256 = [fingerprint()]
        onto.metadata.knowledgeVersion = [payload["network"]["knowledge_version"]]
        onto.metadata.comment = [ow.locstr("Учебная проекция Prolog. Открытый мир: отсутствие связи не означает отрицание. Не для клинического применения.", "ru")]
        domains = {
            "hasSymptom": (classes["disease"] | observation, classes["symptom"], "isSymptomOf"),
            "causedBy": (classes["disease"], classes["pathogen"], "causes"),
            "belongsToGroup": (classes["disease"], classes["disease_group"], "hasMember"),
            "detectedBy": (classes["disease"], classes["lab_test"], "investigates"),
            "hasChronicCondition": (classes["patient"], classes["chronic_condition"], "isChronicConditionOf"),
            "hasContraindication": (classes["treatment"], classes["contraindication"], "restrictsTreatment"),
            "hasStage": (classes["disease"], classes["disease_stage"], "isStageOf"),
            "hasTestResult": (classes["examination"], classes["test_result"], "isTestResultOf"),
            "hasTreatment": (classes["disease"], classes["treatment"], "isTreatmentReferenceFor"),
            "hasChronicRisk": (classes["disease"], classes["chronic_condition"], "isRiskFor"),
            "symptomSubtypeOf": (classes["symptom"], classes["symptom"], "hasSymptomSubtype"),
        }
        props = {}
        for key, (domain, range_, inverse) in domains.items():
            prop = types.new_class(key, (ow.ObjectProperty,))
            prop.domain, prop.range = [domain], [range_]
            inv = types.new_class(inverse, (ow.ObjectProperty,))
            inv.domain, inv.range, inv.inverse_property = [range_], [domain], prop
            props[key] = prop
        data_domains = {
            "name": (entity, str), "age": (classes["patient"], int),
            "sex": (classes["patient"], str), "severity": (observation, str),
            "duration": (observation, float), "incubationPeriod": (classes["disease"], str),
            "resultValue": (classes["test_result"], str), "referenceRange": (classes["test_result"], str),
        }
        data = {}
        for key, (domain, range_) in data_domains.items():
            prop = types.new_class(key, (ow.DataProperty,))
            prop.domain, prop.range = [domain], [range_]
            # 'name' is an Owlready2 built-in attribute; use property indexing.
            if key == "name":
                prop.python_name = "display_name"
            data[key] = prop
        data["age"].comment = ["Полных лет; не экспортируется из карточек пациентов."]
        data["duration"].comment = ["Длительность наблюдения в часах; неизвестность не кодируется нулём."]
        props["detectedBy"].comment = ["Справочная релевантность исследования; не самостоятельное подтверждение диагноза. Роль и аналит в evidence."]
        props["hasSymptom"].comment = ["Справочный профиль болезни либо код симптома наблюдения; не обязательный симптом и не диагноз пациента."]
        props["hasTreatment"].comment = ["Справочные сведения, без назначения и дозировок."]
        # Local universal restrictions document type constraints; no minimum/exact counts.
        classes["disease"].is_a.extend([props[p].only(r) for p, r in
                                      (("causedBy", classes["pathogen"]), ("hasStage", classes["disease_stage"]))])
        classes["examination"].is_a.append(props["hasTestResult"].only(classes["test_result"]))
        individuals = {}
        for row in payload["network"]["nodes"]:
            stable = f'{row["type"]}:{row["local_id"]}'
            obj = classes[row["type"]](stable)
            obj.label = [ow.locstr(row["label"], "ru")]
            data["name"][obj] = [row["label"]]
            annotations["stableId"][obj] = [stable]
            annotations["prologMetadata"][obj] = [json.dumps(row["attributes"], ensure_ascii=False, sort_keys=True)]
            individuals[stable] = obj
        for edge in payload["network"]["edges"]:
            if edge["status"] not in {"verified", "structural"}:
                raise ValueError("Unverified medical assertion")
            source = individuals[f'{edge["source_type"]}:{edge["source_id"]}']
            target = individuals[f'{edge["target_type"]}:{edge["target_id"]}']
            prop = props[RELATIONS[edge["relation"]]]
            if target not in prop[source]:
                prop[source].append(target)
            annotations["evidence"][ow.AnnotatedRelation(source, prop, target)].append(
                json.dumps(edge, ensure_ascii=False, sort_keys=True))
        for stage in payload["stages"]:
            stable = "disease_stage:" + stage["id"]
            obj = classes["disease_stage"](stable)
            obj.label = [ow.locstr(stage["label"], "ru")]
            data["name"][obj] = [stage["label"]]
            annotations["stableId"][obj] = [stable]
            source = individuals["disease:" + stage["disease"]]
            props["hasStage"][source].append(obj)
            annotations["evidence"][ow.AnnotatedRelation(source, props["hasStage"], obj)] = [json.dumps(stage, ensure_ascii=False, sort_keys=True)]
        for row in payload["incubation"]:
            obj = individuals["disease:" + row["disease"]]
            value = f'hours({row["low"]},{row["high"]}); {row["kind"]}; endpoint={row["endpoint"]}'
            data["incubationPeriod"][obj] = [value]
            annotations["evidence"][ow.AnnotatedRelation(obj, data["incubationPeriod"], value)] = [json.dumps(row, ensure_ascii=False, sort_keys=True)]
    try:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        onto.save(file=str(path), format="rdfxml")
    finally:
        world.close()
    return path


class OntologyService:
    """One independent World per reader; never loads remote imports or runs Java in HTTP."""
    def __init__(self, path=OWL_PATH):
        self.world = ow.World()
        try:
            with Path(path).open("rb") as stream:
                self.ontology = self.world.get_ontology(IRI).load(fileobj=stream, only_local=True)
        except Exception:
            self.world.close()
            raise

    def close(self):
        self.world.close()

    def entities(self, kind="individual", query=""):
        if kind not in {"class", "object_property", "data_property", "individual"}:
            raise ValueError("Неизвестный тип сущности")
        if not isinstance(query, str) or len(query) > 200:
            raise ValueError("Запрос должен содержать не более 200 символов")
        methods = {"class": "classes", "object_property": "object_properties",
                   "data_property": "data_properties", "individual": "individuals"}
        query = query.strip().casefold()
        return [self.describe(obj) for obj in sorted(getattr(self.ontology, methods[kind])(), key=lambda o: o.iri)
                if query in (obj.name + " " + " ".join(map(str, obj.label))).casefold()]

    def describe(self, obj):
        result = {"id": obj.name, "iri": obj.iri, "label": str(obj.label.first() or obj.name)}
        if isinstance(obj, ow.ThingClass):
            result["parents_and_restrictions"] = [str(x) for x in obj.is_a]
            result["disjoint_with"] = sorted({c.name for ax in obj.disjoints() for c in ax.entities if c != obj})
        elif isinstance(obj, ow.PropertyClass):
            result.update(domain=[str(x) for x in obj.domain], range=[str(x) for x in obj.range])
            if isinstance(obj, ow.ObjectPropertyClass):
                result["inverse"] = obj.inverse_property.name if obj.inverse_property else None
        else:
            result["classes"] = [x.name for x in obj.is_a if isinstance(x, ow.ThingClass)]
            result["properties"] = {p.name: [str(x) for x in p[obj]] for p in obj.get_properties()}
            result["evidence"] = []
            for prop in obj.get_properties():
                if isinstance(prop, (ow.ObjectPropertyClass, ow.DataPropertyClass)):
                    for target in prop[obj]:
                        for item in self.ontology.evidence[ow.AnnotatedRelation(obj, prop, target)]:
                            result["evidence"].append(json.loads(item))
        return result

    def statistics(self):
        onto = self.ontology
        return {"classes": len(list(onto.classes())), "object_properties": len(list(onto.object_properties())),
                "data_properties": len(list(onto.data_properties())), "individuals": len(list(onto.individuals())),
                "individual_types": dict(Counter(c.name for obj in onto.individuals() for c in obj.is_a if isinstance(c, ow.ThingClass))),
                "knowledge_sha256": list(onto.metadata.knowledgeSHA256)}

    def reason(self):
        ow.sync_reasoner(self.world, infer_property_values=True, debug=0)
        return {"consistent": True, "unsatisfiable_classes": [c.name for c in self.world.inconsistent_classes() if c != ow.Nothing]}


def main():
    if "--build" in sys.argv:
        build_ontology()
    service = OntologyService()
    try:
        report = service.statistics()
        if "--reason" in sys.argv:
            report["hermit"] = service.reason()
        print(json.dumps(report, ensure_ascii=False, indent=2))
    finally:
        service.close()


if __name__ == "__main__":
    main()
