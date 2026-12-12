"""OWL schema, exact Prolog projection, offline reader and real HermiT regression."""
import json

import owlready2 as ow
import pytest

from app import create_app
from services.ontology import CLASSES, RELATIONS, OntologyService, build_ontology, export_payload, fingerprint


@pytest.fixture
def service():
    reader = OntologyService()
    yield reader
    reader.close()


def test_load_hierarchy_statistics(service):
    onto = service.ontology
    assert service.statistics()["individual_types"]["Disease"] == 15
    assert service.statistics()["individuals"] == 119
    assert service.statistics()["knowledge_sha256"] == [fingerprint()]
    for key in CLASSES.values():
        assert onto.Entity in onto[key].is_a
        assert len(list(onto[key].disjoints())) == 1
    assert not list(onto.Patient.instances())
    assert not list(onto.TestResult.instances())


@pytest.mark.parametrize("prop,domain,range_", [
    ("causedBy", "Disease", "Pathogen"), ("belongsToGroup", "Disease", "DiseaseGroup"),
    ("detectedBy", "Disease", "LaboratoryTest"), ("hasChronicCondition", "Patient", "ChronicCondition"),
    ("hasContraindication", "Treatment", "Contraindication"), ("hasStage", "Disease", "DiseaseStage"),
    ("hasTestResult", "Examination", "TestResult"), ("hasTreatment", "Disease", "Treatment")])
def test_domain_range_inverse(service, prop, domain, range_):
    onto = service.ontology
    p = onto[prop]
    assert p.domain == [onto[domain]]
    assert p.range == [onto[range_]]
    assert p.inverse_property.inverse_property == p
    assert p.inverse_property.domain == p.range
    assert p.inverse_property.range == p.domain


def test_data_properties_and_restrictions(service):
    onto = service.ontology
    expected = {"name": str, "age": int, "sex": str, "severity": str, "duration": float,
                "incubationPeriod": str, "resultValue": str, "referenceRange": str}
    for name, datatype in expected.items():
        assert onto[name].range == [datatype]
        assert len(onto[name].domain) == 1
    assert set(onto.hasSymptom.domain[0].Classes) == {onto.Disease, onto.SymptomObservation}
    restrictions = [x for c in onto.classes() for x in c.is_a if isinstance(x, ow.Restriction)]
    assert len(restrictions) == 3
    assert all(r.type == ow.ONLY for r in restrictions)
    assert not list(onto.rules())


def test_projection_and_axiom_sources(service):
    onto = service.ontology
    payload = export_payload()
    for row in payload["network"]["nodes"]:
        obj = onto[f'{row["type"]}:{row["local_id"]}']
        assert obj is not None
        assert json.loads(onto.prologMetadata[obj][0]) == row["attributes"]
    count = 0
    for row in payload["network"]["edges"]:
        source = onto[f'{row["source_type"]}:{row["source_id"]}']
        target = onto[f'{row["target_type"]}:{row["target_id"]}']
        prop = onto[RELATIONS[row["relation"]]]
        assert target in prop[source]
        evidence = [json.loads(v) for v in onto.evidence[ow.AnnotatedRelation(source, prop, target)]]
        assert row in evidence
        if row["status"] == "verified":
            assert row["sources"] and all(s["url"].startswith("https://") for s in row["sources"])
        count += 1
    assert count == 194
    assert len(list(onto.DiseaseStage.instances())) == len(payload["stages"]) == 5
    assert len([d for d in onto.Disease.instances() if onto.incubationPeriod[d]]) == 15


def test_search_and_isolated_worlds(service):
    assert service.entities(query="ГРИПП")[0]["id"] == "disease:influenza"
    assert service.entities(query="disease:influenza")[0]["evidence"]
    assert len(service.entities("class", "Disease")) == 3
    assert not service.entities(query="<script>")
    assert len(service.entities(query="")) == 119
    with pytest.raises(ValueError):
        service.entities("missing")
    with pytest.raises(ValueError):
        service.entities(query="x" * 201)
    other = OntologyService()
    try:
        assert other.ontology.Disease is not service.ontology.Disease
    finally:
        other.close()


def test_rebuild_roundtrip(tmp_path):
    rebuilt = OntologyService(build_ontology(tmp_path / "roundtrip.owl"))
    try:
        assert rebuilt.statistics()["individuals"] == 119
        assert rebuilt.entities(query="грипп")[0]["evidence"]
    finally:
        rebuilt.close()


def test_real_hermit_inference_and_consistency(service):
    onto = service.ontology
    with onto:
        inferred = ow.Thing("synthetic_domain_probe")
        onto.causedBy[inferred] = [onto["pathogen:influenza_viruses"]]
    assert onto.Disease not in inferred.is_a
    assert service.reason() == {"consistent": True, "unsatisfiable_classes": []}
    assert onto.Disease in inferred.is_a
    assert inferred in onto.causes[onto["pathogen:influenza_viruses"]]
    # Open world: a Disease with no recorded symptoms is still consistent.
    with onto:
        onto.Disease("synthetic_no_symptoms")
    assert service.reason()["consistent"]


def test_real_hermit_detects_contradiction(service):
    onto = service.ontology
    onto["disease:influenza"].is_a.append(onto.Symptom)
    with pytest.raises(ow.OwlReadyInconsistentOntologyError):
        service.reason()


def test_ontology_web(monkeypatch, tmp_path):
    app = create_app({"TESTING": True, "DATABASE": ":memory:"})
    client = app.test_client()
    response = client.get("/ontology?q=Грипп")
    assert response.status_code == 200
    assert "Сезонный грипп" in response.get_data(as_text=True)
    assert client.get("/ontology?kind=class").status_code == 200
    assert client.get("/ontology?kind=wrong").status_code == 422
    assert client.get("/ontology?q=" + "a" * 201).status_code == 422
    assert client.get("/ontology?q=a&q=b").status_code == 422
    assert client.get("/ontology?patient_id=x").status_code == 422
    assert client.post("/ontology").status_code == 405
    assert b"owl:Ontology" in client.get("/ontology/download").data
    html = client.get("/ontology?q=%3Cscript%3E").get_data(as_text=True)
    assert '<script>' not in html
    broken = tmp_path / "broken.owl"
    broken.write_text("<broken", encoding="utf-8")
    monkeypatch.setattr("web.OntologyService", lambda: OntologyService(broken))
    assert client.get("/ontology").status_code == 503
