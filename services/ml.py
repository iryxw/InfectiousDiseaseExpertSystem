"""Independent, synthetic-only ML experiment. No diagnostic or safety decisions."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import platform

import joblib
import numpy as np
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from services.ml_data import DATA_DIR, ROOT, canonical, digest_file, write_dataset

ARTIFACT_DIR = ROOT / "data/ml/artifacts"
NOTICE = "Только синтетический учебный эксперимент. Не диагноз и не клиническая вероятность. ML не проверяет и не отменяет предупреждения безопасности; лечение не назначается."


def feature_names(catalog):
    return ([f"symptom:{s}:{field}" for s in catalog["symptoms"] for field in ("state", "severity", "duration_hours")]
            + ["lab:" + key for key in catalog["labs"]] + ["condition:" + key for key in catalog["conditions"]])


def prepare_case(case, catalog):
    if not isinstance(case, dict) or set(case) - {"is_synthetic", "symptoms", "labs", "conditions"} or case.get("is_synthetic") is not True:
        raise ValueError("Допустим отдельный синтетический ML-случай без персональных данных и целевого класса")
    for key in ("symptoms", "labs", "conditions"):
        value = case.get(key, {})
        if not isinstance(value, dict) or set(value) - set(catalog[key]):
            raise ValueError("Неизвестный признак или неверный формат: " + key)
    values = []
    for key in catalog["symptoms"]:
        observation = case.get("symptoms", {}).get(key, {})
        if not isinstance(observation, dict) or set(observation) - {"state", "severity", "duration_hours"}:
            raise ValueError("Неверный формат наблюдения")
        state = observation.get("state", "unknown")
        severity = observation.get("severity", "unknown")
        duration = observation.get("duration_hours")
        if not isinstance(state, str) or state not in {"present", "absent", "unknown"}:
            raise ValueError("Неверное состояние симптома")
        if not isinstance(severity, str) or severity not in {"unknown", "mild", "moderate", "severe"}:
            raise ValueError("Неверная выраженность")
        if state != "present" and (severity != "unknown" or duration is not None):
            raise ValueError("Выраженность и длительность допустимы только при наличии симптома")
        if duration is not None and (isinstance(duration, bool) or not isinstance(duration, (int, float)) or not math.isfinite(duration) or not 0 <= duration <= 8760):
            raise ValueError("Длительность должна быть конечным числом часов от 0 до 8760")
        values.extend([{"present": 1.0, "absent": 0.0, "unknown": np.nan}[state],
                       {"mild": 1.0, "moderate": 2.0, "severe": 3.0, "unknown": np.nan}[severity],
                       np.nan if duration is None else float(np.log1p(duration))])
    for kind, choices in (("labs", {"positive": 1.0, "negative": 0.0, "unknown": np.nan}),
                          ("conditions", {"present": 1.0, "absent": 0.0, "unknown": np.nan})):
        for key in catalog[kind]:
            value = case.get(kind, {}).get(key, "unknown")
            if not isinstance(value, str) or value not in choices:
                raise ValueError("Неверное значение: " + kind)
            values.append(choices[value])
    return np.asarray(values, dtype=float)


def load_dataset(directory=DATA_DIR):
    directory = Path(directory)
    catalog = json.loads((directory / "catalog.json").read_text(encoding="utf-8"))
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    path = directory / "synthetic-cases.jsonl"
    if manifest.get("is_synthetic") is not True or digest_file(path) != manifest["dataset_sha256"] or digest_file(directory / "catalog.json") != manifest["catalog_sha256"]:
        raise ValueError("Не совпадает происхождение или контрольная сумма набора")
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    validate_rows(rows, catalog)
    if len(rows) != manifest["rows"]:
        raise ValueError("Неверное количество строк")
    return catalog, rows, manifest


def validate_rows(rows, catalog):
    if not isinstance(rows, list) or not rows or len(catalog["diseases"]) != 15:
        raise ValueError("Нужен непустой набор с 15 классами")
    seen, groups = set(), {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"sample_id", "family_id", "target", "case"}:
            raise ValueError("Неверная строка набора")
        if any(not isinstance(row[k], str) or not row[k] or len(row[k]) > 200 for k in ("sample_id", "family_id", "target")):
            raise ValueError("Неверные идентификаторы")
        if row["sample_id"] in seen or row["target"] not in catalog["diseases"]:
            raise ValueError("Повтор ID или неизвестный класс")
        seen.add(row["sample_id"])
        if row["family_id"] in groups and groups[row["family_id"]] != row["target"]:
            raise ValueError("Семейство связано с разными классами")
        groups[row["family_id"]] = row["target"]
        prepare_case(row["case"], catalog)
    if set(groups.values()) != set(catalog["diseases"]):
        raise ValueError("Представлены не все 15 классов")


def split_rows(rows, seed=1202):
    family_target = {row["family_id"]: row["target"] for row in rows}
    families = sorted(family_target)
    if any(n < 5 for n in Counter(family_target.values()).values()):
        raise ValueError("Для разделения требуется минимум 5 семейств каждого класса")
    train, rest = train_test_split(families, test_size=0.4, random_state=seed,
                                  stratify=[family_target[f] for f in families])
    validation, test = train_test_split(rest, test_size=0.5, random_state=seed + 1,
                                      stratify=[family_target[f] for f in rest])
    split = {name: [i for i, row in enumerate(rows) if row["family_id"] in set(group)]
             for name, group in (("train", train), ("validation", validation), ("test", test))}
    # Detect exact duplicates across partitions, not just shared family IDs.
    hashes = [{hashlib.sha256(canonical(rows[i]["case"]).encode("utf-8")).hexdigest() for i in indices}
              for indices in split.values()]
    if any(hashes[a] & hashes[b] for a, b in ((0, 1), (0, 2), (1, 2))):
        raise ValueError("Одинаковые случаи в разных частях выборки")
    return split


def pipelines(seed=1203):
    return {
        "logistic_regression": Pipeline([
            ("imputer", SimpleImputer(strategy="constant", fill_value=-1, add_indicator=True, keep_empty_features=True)),
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(solver="lbfgs", max_iter=1500, random_state=seed))]),
        "random_forest": Pipeline([
            ("imputer", SimpleImputer(strategy="constant", fill_value=-1, add_indicator=True, keep_empty_features=True)),
            ("classifier", RandomForestClassifier(n_estimators=160, max_depth=10, min_samples_leaf=4,
                                                   random_state=seed, n_jobs=1))]),
    }


def metrics(y, prediction, labels):
    precision, recall, f1, _ = precision_recall_fscore_support(y, prediction, labels=labels, average="macro", zero_division=0)
    return {"accuracy": float(accuracy_score(y, prediction)), "precision_macro": float(precision),
            "recall_macro": float(recall), "f1_macro": float(f1),
            "per_class": classification_report(y, prediction, labels=labels, output_dict=True, zero_division=0),
            "confusion_matrix": confusion_matrix(y, prediction, labels=labels).tolist()}


class MLService:
    def __init__(self, pipeline, catalog, metadata):
        self.pipeline, self.catalog, self.metadata = pipeline, catalog, metadata

    def classify(self, case):
        vector = prepare_case(case, self.catalog)
        known = int(np.isfinite(vector).sum())
        if known == 0:
            return {"status": "insufficient_data", "class_id": None, "label": None, "known_features": 0, "notice": NOTICE}
        label = str(self.pipeline.predict(vector.reshape(1, -1))[0])
        return {"status": "classified", "class_id": label, "label": self.catalog["diseases"][label],
                "known_features": known, "notice": NOTICE}

    def save(self, directory=ARTIFACT_DIR):
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / "model.joblib"
        joblib.dump({"schema_version": 1, "pipeline": self.pipeline, "catalog": self.catalog,
                     "metadata": self.metadata, "sklearn_version": sklearn.__version__}, target, compress=3)
        (directory / "model-manifest.json").write_text(json.dumps({"sha256": digest_file(target),
              "schema_version": 1, "sklearn_version": sklearn.__version__}, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, directory=ARTIFACT_DIR):
        # Trusted local artifacts only. Never accept uploaded/user-provided pickle paths.
        directory = Path(directory)
        manifest = json.loads((directory / "model-manifest.json").read_text(encoding="utf-8"))
        if manifest.get("sklearn_version") != sklearn.__version__ or manifest.get("schema_version") != 1 or manifest.get("sha256") != digest_file(directory / "model.joblib"):
            raise ValueError("Несовместимая версия или повреждённая модель")
        bundle = joblib.load(directory / "model.joblib")
        if bundle.get("schema_version") != 1 or bundle.get("sklearn_version") != sklearn.__version__:
            raise ValueError("Несовместимый формат модели")
        if set(bundle["pipeline"].classes_) != set(bundle["catalog"]["diseases"]):
            raise ValueError("Неверный набор классов модели")
        return cls(bundle["pipeline"], bundle["catalog"], bundle["metadata"])


def train_experiment(data_dir=DATA_DIR, artifact_dir=ARTIFACT_DIR, charts_dir=None, importance_repeats=3):
    catalog, rows, manifest = load_dataset(data_dir)
    split = split_rows(rows)
    x = np.asarray([prepare_case(r["case"], catalog) for r in rows])
    y = np.asarray([r["target"] for r in rows])
    labels = list(catalog["diseases"])
    fitted, comparison = pipelines(), {}
    train, validation, test = (split[key] for key in ("train", "validation", "test"))
    # All fitting (including imputation/scaling) sees training rows only.
    for name, model in fitted.items():
        model.fit(x[train], y[train])
        comparison[name] = {"train": metrics(y[train], model.predict(x[train]), labels),
                            "validation": metrics(y[validation], model.predict(x[validation]), labels)}
    selected = max(sorted(fitted), key=lambda name: comparison[name]["validation"]["f1_macro"])
    # Selection is fixed before the first test predictions. No refit on validation/test.
    for name, model in fitted.items():
        comparison[name]["test"] = metrics(y[test], model.predict(x[test]), labels)
    baseline = DummyClassifier(strategy="most_frequent").fit(x[train], y[train])
    report = {
        "notice": NOTICE, "dataset_id": manifest["dataset_id"], "dataset_sha256": manifest["dataset_sha256"],
        "knowledge_sha256": manifest["knowledge_sha256"], "python_version": platform.python_version(),
        "sklearn_version": sklearn.__version__, "selected_model": selected,
        "selection_rule": "Highest validation macro-F1; lexical tie break. No test tuning or validation refit.",
        "split_seed": 1202, "model_seed": 1203, "labels": labels, "catalog": catalog,
        "feature_names": feature_names(catalog), "feature_count": x.shape[1],
        "split": {key: {"rows": len(indices), "families": len({rows[i]["family_id"] for i in indices}),
                         "class_counts": dict(Counter(y[indices])),
                         "sample_ids": [rows[i]["sample_id"] for i in indices],
                         "family_ids": sorted({rows[i]["family_id"] for i in indices})} for key, indices in split.items()},
        "comparison": comparison, "baseline_test": metrics(y[test], baseline.predict(x[test]), labels),
        "model_parameters": {name: {key: value for key, value in model.named_steps["classifier"].get_params().items()
                                    if isinstance(value, (str, int, float, bool, type(None)))} for name, model in fitted.items()},
        "missing_fraction": float(np.isnan(x).mean()), "validation_importance": {},
    }
    if importance_repeats > 0:
        for name, model in fitted.items():
            importance = permutation_importance(model, x[validation], y[validation], scoring="f1_macro",
                                                n_repeats=importance_repeats, random_state=1204, n_jobs=1)
            report["validation_importance"][name] = [{"feature": key, "mean": float(mean), "std": float(sd)}
                for key, mean, sd in zip(feature_names(catalog), importance.importances_mean, importance.importances_std)]
    service = MLService(fitted[selected], catalog, {"selected_model": selected, "dataset_sha256": manifest["dataset_sha256"]})
    report["examples"] = [{"sample_id": rows[i]["sample_id"], "expected": rows[i]["target"],
                           "prediction": service.classify(rows[i]["case"])} for i in test[:5]]
    report["examples"].append({"case": {"is_synthetic": True}, "prediction": service.classify({"is_synthetic": True})})
    artifact_dir = Path(artifact_dir)
    service.save(artifact_dir)
    for name, model in fitted.items():
        MLService(model, catalog, {"selected_model": name, "dataset_sha256": manifest["dataset_sha256"]}).save(artifact_dir / name)
    (artifact_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if charts_dir:
        from services.ml_plots import plot_report
        plot_report(report, charts_dir)
    return service, report


def main():
    parser = argparse.ArgumentParser(description="Independent synthetic-only ML module")
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--train", action="store_true")
    parser.add_argument("--case", type=Path, help="Local synthetic ML case JSON; not patient records")
    args = parser.parse_args()
    if args.generate:
        manifest = write_dataset()
        print("Synthetic rows:", manifest["rows"])
    if args.train:
        _, report = train_experiment(charts_dir=ROOT / "static/ml")
        print(json.dumps({"selected_model": report["selected_model"],
                          "test": {name: {key: v for key, v in values["test"].items() if key not in {"per_class", "confusion_matrix"}}
                                   for name, values in report["comparison"].items()}}, ensure_ascii=False, indent=2))
    if args.case:
        result = MLService.load().classify(json.loads(args.case.read_text(encoding="utf-8")))
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
