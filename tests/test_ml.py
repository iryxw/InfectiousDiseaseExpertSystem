"""Synthetic ML data lineage, group isolation, preparation, fitting and persistence."""
from copy import deepcopy
import json

import numpy as np
import pytest
from sklearn.metrics import confusion_matrix

from app import create_app
from services.ml import (MLService, feature_names, load_dataset, metrics, pipelines,
                         prepare_case, split_rows, train_experiment, validate_rows)
from services.ml_data import ASSUMPTIONS, DATA_DIR, canonical, generate_dataset
from services.ontology import export_payload, fingerprint


@pytest.fixture(scope="module")
def dataset():
    return load_dataset()


@pytest.fixture(scope="module")
def trained(tmp_path_factory):
    path = tmp_path_factory.mktemp("ml-model")
    service, report = train_experiment(artifact_dir=path, importance_repeats=0)
    return service, report, path


def test_synthetic_dataset_lineage(dataset):
    catalog, rows, manifest = dataset
    assert len(rows) == 1500 and len(catalog["diseases"]) == 15
    assert len(catalog["symptoms"]) == 40 and len(catalog["conditions"]) == 10
    assert len(catalog["labs"]) == 19
    assert manifest["is_synthetic"] is True
    assert manifest["knowledge_sha256"] == fingerprint()
    assert manifest["assumptions"] == ASSUMPTIONS
    assert manifest["source_assertions"]
    assert all(r["case"]["is_synthetic"] is True for r in rows)
    assert all(r["sources"] and r["status"] == "verified" for r in manifest["source_assertions"])
    assert {r["target"] for r in rows} == set(catalog["diseases"])
    assert "full_name" not in canonical(rows) and "patient" not in canonical(rows)


def test_generator_reproducibility_and_source_only():
    payload = export_payload()
    a = generate_dataset(payload, families=5, variants=1)
    b = generate_dataset(payload, families=5, variants=1)
    assert canonical(a) == canonical(b)
    assert len(a[1]) == 75
    with pytest.raises(ValueError):
        generate_dataset(payload, families=0)


def test_split_disjoint_families_and_class_balance(dataset):
    catalog, rows, _ = dataset
    split = split_rows(rows)
    groups = [{rows[i]["family_id"] for i in indices} for indices in split.values()]
    assert not groups[0] & groups[1] and not groups[0] & groups[2] and not groups[1] & groups[2]
    assert [len(v) for v in split.values()] == [900, 300, 300]
    assert set().union(*(set(indices) for indices in split.values())) == set(range(1500))
    for name, indices in split.items():
        for label in catalog["diseases"]:
            assert sum(rows[i]["target"] == label for i in indices) == (60 if name == "train" else 20)
    assert split == split_rows(rows)


def test_duplicate_cases_across_partitions_rejected(dataset):
    _, rows, _ = dataset
    rows = deepcopy(rows)
    split = split_rows(rows)
    rows[split["test"][0]]["case"] = deepcopy(rows[split["train"][0]]["case"])
    with pytest.raises(ValueError, match="Одинаковые"):
        split_rows(rows)


def test_missing_distinct_from_absent_and_features(dataset):
    catalog, _, _ = dataset
    empty = prepare_case({"is_synthetic": True}, catalog)
    assert np.isnan(empty).all()
    assert len(empty) == len(feature_names(catalog)) == 149
    key = next(iter(catalog["symptoms"]))
    case = {"is_synthetic": True, "symptoms": {key: {"state": "absent"}}}
    vector = prepare_case(case, catalog)
    assert vector[0] == 0 and np.isnan(vector[1:]).all()
    case["symptoms"][key] = {"state": "present", "severity": "severe", "duration_hours": 0}
    assert np.array_equal(prepare_case(case, catalog)[:3], [1, 3, 0])
    assert not any("target" in n or "family" in n or "sample_id" in n for n in feature_names(catalog))


@pytest.mark.parametrize("case", [None, [], {}, {"is_synthetic": False},
    {"is_synthetic": True, "target": "influenza"},
    {"is_synthetic": True, "full_name": "Запрещённое поле"},
    {"is_synthetic": True, "symptoms": {"halt": {"state": "present"}}},
    {"is_synthetic": True, "symptoms": []},
    {"is_synthetic": True, "labs": {"unknown_test": "positive"}},
    {"is_synthetic": True, "conditions": {"asthma": "maybe"}},
    {"is_synthetic": True, "labs": {"anti_hav_igm:hepatitis_a_virus": 1}},
])
def test_invalid_case(case, dataset):
    with pytest.raises(ValueError):
        prepare_case(case, dataset[0])


@pytest.mark.parametrize("observation", [
    {"state": "unknown", "severity": "mild"},
    {"state": "absent", "duration_hours": 5},
    {"state": "present", "duration_hours": -1},
    {"state": "present", "duration_hours": True},
    {"state": "present", "duration_hours": float("inf")},
    {"state": "present", "duration_hours": float("nan")},
    {"state": "present", "duration_hours": 8761},
    {"state": "present", "severity": "critical"},
    {"state": []}, {"state": "present", "extra": 1},
])
def test_invalid_observation(observation, dataset):
    key = next(iter(dataset[0]["symptoms"]))
    with pytest.raises(ValueError):
        prepare_case({"is_synthetic": True, "symptoms": {key: observation}}, dataset[0])


def test_malformed_dataset(dataset):
    catalog, rows, _ = dataset
    for malformed in ([], [rows[0], rows[0]], [{**rows[0], "target": "outside_catalog"}]):
        with pytest.raises(ValueError):
            validate_rows(malformed, catalog)


def test_dataset_hash_validation(tmp_path):
    for name in ("catalog.json", "manifest.json", "synthetic-cases.jsonl"):
        (tmp_path / name).write_bytes((DATA_DIR / name).read_bytes())
    with (tmp_path / "synthetic-cases.jsonl").open("a", encoding="utf-8") as file:
        file.write("{}\n")
    with pytest.raises(ValueError, match="сумма"):
        load_dataset(tmp_path)


def test_training_metrics_and_train_only_preprocessing(trained, dataset):
    service, report, _ = trained
    catalog, rows, _ = dataset
    assert set(report["comparison"]) == {"logistic_regression", "random_forest"}
    assert report["selected_model"] == max(sorted(report["comparison"]), key=lambda k: report["comparison"][k]["validation"]["f1_macro"])
    split = split_rows(rows)
    matrix = np.asarray([prepare_case(r["case"], catalog) for r in rows])
    for result in report["comparison"].values():
        assert np.asarray(result["test"]["confusion_matrix"]).shape == (15, 15)
        assert np.asarray(result["test"]["confusion_matrix"]).sum() == 300
        for key in ("accuracy", "precision_macro", "recall_macro", "f1_macro"):
            assert 0 <= result["test"][key] <= 1
    # Check a fresh LR pipeline's learned scaler exactly matches only train rows.
    model = pipelines()["logistic_regression"]
    y = [rows[i]["target"] for i in split["train"]]
    model.fit(matrix[split["train"]], y)
    processed = model.named_steps["imputer"].transform(matrix[split["train"]])
    np.testing.assert_allclose(model.named_steps["scaler"].mean_, processed.mean(axis=0))
    assert model.named_steps["scaler"].n_samples_seen_ == 900
    assert set(service.pipeline.classes_) == set(catalog["diseases"])


def test_metrics_known_confusion():
    result = metrics(["a", "a", "b", "b"], ["a", "b", "b", "b"], ["a", "b"])
    assert result["accuracy"] == .75
    assert result["confusion_matrix"] == [[1, 1], [0, 2]]
    assert result["f1_macro"] == pytest.approx((2/3 + 4/5)/2)


def test_save_load_classify_and_no_probabilities(trained, dataset):
    original, _, path = trained
    loaded = MLService.load(path)
    for row in dataset[1][:10]:
        assert original.classify(row["case"]) == loaded.classify(row["case"])
    empty = loaded.classify({"is_synthetic": True})
    assert empty["status"] == "insufficient_data" and empty["class_id"] is None
    result = loaded.classify(dataset[1][0]["case"])
    assert "probability" not in result and "safety" not in result and "treatment" not in result
    with pytest.raises(ValueError):
        loaded.classify({"is_synthetic": True, "override_safety": True})


def test_corrupt_and_incompatible_model(trained, tmp_path):
    service, _, _ = trained
    service.save(tmp_path)
    target = tmp_path / "model.joblib"
    target.write_bytes(target.read_bytes() + b"damaged")
    with pytest.raises(ValueError, match="поврежд"):
        MLService.load(tmp_path)
    service.save(tmp_path)
    manifest = json.loads((tmp_path / "model-manifest.json").read_text(encoding="utf-8"))
    manifest["sklearn_version"] = "incompatible"
    (tmp_path / "model-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError):
        MLService.load(tmp_path)


def test_ml_page_does_not_run_model_or_diagnosis(monkeypatch, tmp_path):
    def forbidden(*args, **kwargs):
        raise AssertionError("No fitting or classification in web report")
    monkeypatch.setattr(MLService, "load", forbidden)
    monkeypatch.setattr(MLService, "classify", forbidden)
    client = create_app({"TESTING": True, "DATABASE": ":memory:"}).test_client()
    response = client.get("/ml")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Машинное обучение" in html and "клиническими вероятностями" in html
    assert "random_forest" in html and "logistic_regression" in html
    assert client.post("/ml", json={"patient_id": "anything"}).status_code == 405
    for name in ("comparison", "confusion-random_forest", "confusion-logistic_regression", "importance-random_forest", "importance-logistic_regression"):
        assert client.get("/static/ml/" + name + ".png").status_code == 200
    monkeypatch.setattr("web.ROOT", tmp_path)
    assert client.get("/ml").status_code == 503
