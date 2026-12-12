"""Compare unchanged Prolog, frozen stage-12 ML and hybrid on all 300 held-out rows."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from services.diagnosis import DiagnosisService
from services.hybrid import HybridDiagnosisService, project_ml
from services.ml import MLService, load_dataset, metrics, prepare_case
from services.ml_data import digest_file
from services.prolog import PrologService
from models.diagnosis import DiagnosisInput

OUT = ROOT / "docs/hybrid-stage13-results"


def diagnostic_input(case, tests):
    observations = [{"symptom_id": key, **value} for key, value in case["symptoms"].items()]
    conditions = [{"condition_id": key, "state": value} for key, value in case["conditions"].items()]
    labs = []
    for key, value in case["labs"].items():
        if value == "unknown":
            continue
        test, analyte = key.split(":")
        labs.append({"test_id": test, "analyte_id": analyte, "value": value, "workflow": "completed",
                     "quality": "valid", "timing": "reviewed", "specimen": tests[test]["specimens"][0]})
    return {"observations": observations, "labs": labs, "conditions": conditions}


def top1(result):
    if result["status"] == "insufficient_data" or not result["ranking"] or result["ranking"][0]["rank"] is None:
        return "__abstain__"
    return result["ranking"][0]["disease"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    catalog, rows, manifest = load_dataset()
    stage12 = json.loads((ROOT / "data/ml/artifacts/report.json").read_text(encoding="utf-8"))
    ids = set(stage12["split"]["test"]["sample_ids"])
    test_rows = [row for row in rows if row["sample_id"] in ids]
    assert len(test_rows) == 300
    model_path = ROOT / "data/ml/artifacts/model.joblib"
    before_model = digest_file(model_path)
    model = MLService.load()
    diagnosis = DiagnosisService(PrologService(ROOT / "knowledge"))
    hybrid = HybridDiagnosisService(diagnosis, lambda: model)
    tests = {row["id"]: row for row in diagnosis.prolog.request("tests")}
    expected, p_predictions, m_predictions, h_predictions = [], [], [], []
    relations, per_case, examples = Counter(), [], {}
    candidates_size, primary_preserved, safety_preserved, matched_target = [], 0, 0, 0
    for index, row in enumerate(test_rows):
        data = diagnostic_input(row["case"], tests)
        typed = DiagnosisInput.from_dict(data)
        ml_input, notes = project_ml(typed, model.catalog)
        assert not notes
        np.testing.assert_equal(prepare_case(ml_input, model.catalog), prepare_case(row["case"], model.catalog))
        prolog = diagnosis.diagnose(typed).to_dict()
        ml = model.classify(ml_input)
        report = hybrid.diagnose(typed)
        assert report["engines"]["prolog"]["result"] == prolog
        assert report["engines"]["ml"]["result"]["class_id"] == ml["class_id"]
        assert report["primary_ranking"] == prolog["ranking"]
        assert report["safety"] == prolog["safety"]
        primary_preserved += 1
        safety_preserved += 1
        p = top1(prolog)
        h = top1({"status": prolog["status"], "ranking": report["primary_ranking"]})
        expected.append(row["target"])
        p_predictions.append(p)
        m_predictions.append(ml["class_id"] or "__abstain__")
        h_predictions.append(h)
        c = report["comparison"]
        relations[c["status"]] += 1
        candidates_size.append(len(c["prolog_candidates"]))
        matched_target += int(row["target"] in c["prolog_candidates"])
        per_case.append({"sample_id": row["sample_id"], "target": row["target"], "prolog_top1": p,
                         "ml_class": ml["class_id"], "hybrid_primary_top1": h, "comparison": c,
                         "safety_priority": prolog["safety"]["priority"]})
        if c["status"] not in examples:
            examples[c["status"]] = {"sample_id": row["sample_id"], "target": row["target"],
                                      "input": data, "result": report}
        if (index + 1) % 50 == 0:
            print(f"Compared {index+1}/300", flush=True)
    assert p_predictions == h_predictions
    assert before_model == digest_file(model_path)
    report = {"dataset": manifest["dataset_id"], "dataset_sha256": manifest["dataset_sha256"],
              "count": len(test_rows), "source": "Exactly the fixed held-out test IDs of stage 12; no retraining or tuning.",
              "input_projection": "Technical synthetic lab wrapper adds first allowed specimen, valid quality and reviewed timing solely for this reproducible experiment. All 149 ML features verified unchanged. No clinical provenance is claimed.",
              "top1_definition": "First original Prolog ranking row if report is not insufficient and has a numeric rank; ties retain original Prolog order. Otherwise abstain. Hybrid preserves this order; no fused classifier exists.",
              "labels": list(catalog["diseases"]), "metrics": {
                  "prolog": metrics(expected, p_predictions, list(catalog["diseases"])),
                  "ml": metrics(expected, m_predictions, list(catalog["diseases"])),
                  "hybrid_primary": metrics(expected, h_predictions, list(catalog["diseases"]))},
              "abstentions": {"prolog": p_predictions.count("__abstain__"), "ml": m_predictions.count("__abstain__")},
              "comparison_counts": dict(relations), "primary_preserved": primary_preserved,
              "safety_preserved": safety_preserved, "average_supported_candidates": float(np.mean(candidates_size)),
              "target_in_supported_candidates": matched_target, "frozen_model_sha256": before_model,
              "model_unchanged": True, "cases": per_case}
    (OUT / "comparison.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "examples.json").write_text(json.dumps(examples, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = {"count": report["count"], "metrics": {name: {key: value for key, value in values.items() if isinstance(value, float)}
                                                       for name, values in report["metrics"].items()},
               "comparison_counts": report["comparison_counts"], "safety_preserved": safety_preserved}
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
