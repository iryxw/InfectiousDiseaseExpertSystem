"""Independent engine execution and evidence-preserving reconciliation; no blended scores."""
from collections import defaultdict
from copy import deepcopy
import json
from pathlib import Path

from models.diagnosis import DiagnosisInput
from services.diagnosis import DiagnosisService
from services.prolog import PrologInputError, PrologUnavailableError

ROOT = Path(__file__).resolve().parents[1]
NOTICE = "Учебная поддержка решений, не клиническое заключение. Баллы Prolog и класс ML не являются клиническими вероятностями. ML не исключает гипотезы и не отменяет предупреждения Prolog."


class ProjectionConflict(ValueError):
    pass


def project_ml(request, catalog):
    """Explicit, lossy adapter. Never infer absence, midpoint, stage or lab interpretation."""
    case = {"is_synthetic": True, "symptoms": {}, "labs": {}, "conditions": {}}
    notes = []
    grouped = defaultdict(list)
    for row in request.observations:
        grouped[row.symptom_id].append(row)
    for key, rows in grouped.items():
        if key not in catalog["symptoms"]:
            notes.append({"code": "unsupported_symptom", "id": key})
            continue
        states = {row.state for row in rows if row.state != "unknown"}
        if len(states) > 1:
            raise ProjectionConflict("Противоречивые состояния симптома нельзя свернуть в единственное значение ML.")
        state = next(iter(states), "unknown")
        out = {"state": state, "severity": "unknown", "duration_hours": None}
        if state == "present":
            severities = {row.severity for row in rows if row.state == "present" and row.severity != "unknown"}
            if len(severities) == 1:
                out["severity"] = next(iter(severities))
            elif len(severities) > 1:
                notes.append({"code": "conflicting_severity_omitted", "id": key})
            durations = []
            for row in rows:
                if row.state != "present" or row.duration_hours is None:
                    continue
                duration = row.duration_hours
                if isinstance(duration, dict):
                    if duration["min"] != duration["max"]:
                        notes.append({"code": "interval_duration_omitted", "id": key})
                        continue
                    duration = duration["min"]
                if duration > 8760:
                    notes.append({"code": "out_of_ml_duration_omitted", "id": key})
                else:
                    durations.append(duration)
            if len(set(durations)) == 1:
                out["duration_hours"] = durations[0]
            elif len(set(durations)) > 1:
                notes.append({"code": "conflicting_duration_omitted", "id": key})
        case["symptoms"][key] = out
    grouped = defaultdict(set)
    for row in request.conditions:
        if row.condition_id not in catalog["conditions"]:
            notes.append({"code": "unsupported_condition", "id": row.condition_id})
        elif row.state != "unknown":
            grouped[row.condition_id].add(row.state)
    for key, states in grouped.items():
        if len(states) > 1:
            raise ProjectionConflict("Противоречивый хронический анамнез нельзя свернуть в единственное значение ML.")
        case["conditions"][key] = next(iter(states))
    grouped = defaultdict(set)
    mapping = {"positive": "positive", "detected": "positive", "negative": "negative", "not_detected": "negative"}
    for row in request.labs:
        key = row.test_id + ":" + row.analyte_id
        if key not in catalog["labs"]:
            notes.append({"code": "unsupported_lab_omitted", "id": key})
        elif row.workflow == "completed" and row.quality == "valid" and row.specimen != "unknown" and row.timing == "reviewed" and isinstance(row.value, str) and row.value in mapping:
            grouped[key].add(mapping[row.value])
        else:
            notes.append({"code": "unreviewed_or_unknown_lab_omitted", "id": key})
    for key, values in grouped.items():
        if len(values) > 1:
            raise ProjectionConflict("Противоречивые результаты одного лабораторного компонента не объединяются для ML.")
        case["labs"][key] = next(iter(values))
    if request.context or request.asked or request.patient:
        notes.append({"code": "context_and_patient_metadata_not_ml_features"})
    return case, notes


def default_ml_loader():
    # No model deserialization or sklearn import during app startup or Prolog-only calls.
    from services.ml import MLService
    return MLService.load()


class HybridDiagnosisService:
    def __init__(self, diagnosis, ml_loader=None, catalog_path=None, report_path=None):
        self.diagnosis = diagnosis
        self.ml_loader = ml_loader or default_ml_loader
        self.catalog_path = Path(catalog_path or ROOT / "data/ml/catalog.json")
        self.report_path = Path(report_path or ROOT / "data/ml/artifacts/report.json")

    def _quality(self, model):
        try:
            report = json.loads(self.report_path.read_text(encoding="utf-8"))
            name = model.metadata["selected_model"]
            if report["dataset_sha256"] != model.metadata["dataset_sha256"]:
                raise ValueError("Report does not belong to model")
            row = report["comparison"][name]
            return {"status": "available", "model": name, "dataset_id": report["dataset_id"],
                    "test_accuracy": row["test"]["accuracy"], "test_f1_macro": row["test"]["f1_macro"],
                    "train_f1_macro": row["train"]["f1_macro"],
                    "knowledge_sha256": report["knowledge_sha256"],
                    "dataset_sha256": report["dataset_sha256"]}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return {"status": "unavailable"}

    def diagnose(self, data):
        request = DiagnosisService._validated(data)
        prolog = {"status": "error", "result": None}
        try:
            prolog["result"] = self.diagnosis.diagnose(request).to_dict()
            prolog["status"] = "insufficient_data" if prolog["result"]["status"] == "insufficient_data" else "ok"
        except PrologInputError:
            prolog["status"] = "invalid_input"
            prolog["result"] = None
        except PrologUnavailableError:
            prolog["status"] = "unavailable"
            prolog["result"] = None
        except Exception:
            # Raw engine exceptions can include input text. Never return or log them.
            prolog["status"] = "error"
            prolog["result"] = None
        ml = {"status": "error", "result": None, "projection_notes": [], "quality": {"status": "unavailable"}}
        try:
            catalog = json.loads(self.catalog_path.read_text(encoding="utf-8"))
            model = self.ml_loader()
            case, ml["projection_notes"] = project_ml(request, model.catalog)
            prediction = model.classify(case)
            ml["quality"] = self._quality(model)
            known_classes = set(catalog["diseases"])
            if prolog["result"]:
                known_classes.intersection_update(row["disease"] for row in prolog["result"]["ranking"])
            if prediction.get("status") == "insufficient_data":
                ml["status"] = "insufficient_data"
                ml["result"] = {"status": "insufficient_data", "class_id": None, "known_features": 0}
            elif prediction.get("status") != "classified":
                ml["status"] = "error"
            elif not isinstance(prediction.get("class_id"), str) or prediction["class_id"] not in known_classes:
                ml["status"] = "unknown_class"
            else:
                # Whitelist the ML output. A plugin cannot smuggle safety or final ranking fields.
                ident = prediction["class_id"]
                ml["result"] = {"class_id": ident, "label": catalog["diseases"][ident],
                                "known_features": prediction.get("known_features"), "status": "classified"}
                ml["status"] = "ok"
        except ProjectionConflict:
            ml["status"] = "input_unrepresentable"
        except (FileNotFoundError, ImportError):
            ml["status"] = "unavailable"
        except Exception:
            ml["status"] = "error"
        return reconcile(prolog, ml)


def reconcile(prolog, ml):
    result = prolog["result"]
    ranking = result["ranking"] if result else []
    # Use Prolog's own categorical evidence status, never invent a numeric threshold.
    candidates = [h for h in ranking if h["data_status"] in {"limited_evidence", "hypothesis_only_not_diagnosis"}]
    ids = [h["disease"] for h in candidates]
    ranked = [h for h in candidates if h["rank"] is not None]
    leaders = [h["disease"] for h in ranked if h["rank"] == min(r["rank"] for r in ranked)] if ranked else []
    if not leaders and len(ids) == 1:
        leaders = ids[:]
    ml_id = ml["result"]["class_id"] if ml["status"] == "ok" else None
    matched = [ml_id] if ml_id in ids else []
    comparable = prolog["status"] == "ok" and ml["status"] == "ok"
    if not comparable:
        relation = "not_comparable"
    elif ml_id in leaders:
        relation = "agreement"
    elif matched:
        relation = "overlap_with_different_leader"
    else:
        relation = "disagreement"
    comparison = {"status": relation, "prolog_candidates": ids, "prolog_leaders": leaders,
                  "matched": matched, "prolog_only": [ident for ident in ids if ident != ml_id],
                  "ml_only": [ml_id] if ml_id and ml_id not in ids else [],
                  "comparable": comparable}
    warnings = [
        {"code": "educational_only", "origin": "hybrid", "message": NOTICE},
        {"code": "low_ml_quality", "origin": "ml", "message": "Модель этапа 12 имеет низкое качество и выраженное переобучение. Обучалась только на синтетических данных; клинической валидации нет."},
        {"code": "ml_projection_limits", "origin": "ml", "message": "ML не учитывает логический контекст безопасности, стадию, иерархию симптомов и ограничения лечения. Лабораторные сигналы не подтверждают диагноз."},
    ]
    for name, engine in (("prolog", prolog), ("ml", ml)):
        if engine["status"] != "ok":
            warnings.append({"code": name + "_" + engine["status"], "origin": name,
                             "message": f"Механизм {name}: {engine['status']}. Его результат нельзя использовать как согласованное заключение."})
    if ml["projection_notes"]:
        warnings.append({"code": "lossy_ml_projection", "origin": "ml", "message": "Часть входных сведений не представима в ML и явно пропущена; см. журнал проекции."})
    if ml["quality"]["status"] != "available":
        warnings.append({"code": "ml_quality_report_unavailable", "origin": "ml", "message": "Метрики именно этой модели недоступны; не следует приписывать ей показатели другого артефакта."})
    descriptions = {
        "agreement": "Класс ML совпал с одной из лидирующих обоснованных гипотез Prolog. Это сопоставление, а не независимое клиническое подтверждение: ML обучен по синтетическим профилям той же базы.",
        "overlap_with_different_leader": "Класс ML присутствует среди гипотез с основаниями Prolog, но не совпадает с лидером. Порядок Prolog сохранён; расхождение требует рассмотрения исходных оснований.",
        "disagreement": "Класс ML отсутствует среди гипотез с положительными основаниями Prolog. Он показан только как дополнительное статистическое расхождение и не добавлен в логическое ранжирование.",
        "not_comparable": "Хотя бы один механизм недоступен, ошибочен либо сообщает недостаточность данных. Согласованное заключение не формируется; доступные результаты показаны отдельно.",
    }
    if prolog["status"] == "invalid_input":
        status = "invalid_input"
    elif prolog["status"] in {"ok", "insufficient_data"} and ml["status"] in {"ok", "insufficient_data"}:
        status = ("insufficient_data" if prolog["status"] == ml["status"] == "insufficient_data"
                  else "completed" if prolog["status"] == ml["status"] == "ok" else "partial")
    elif result or ml["status"] == "ok":
        status = "partial"
    else:
        status = "unavailable"
    return {"version": "stage13_v1", "status": status, "engines": {"prolog": deepcopy(prolog), "ml": deepcopy(ml)},
            "comparison": comparison, "primary_engine": "prolog", "primary_ranking": deepcopy(ranking),
            "safety": deepcopy(result["safety"]) if result else None,
            "safety_status": "from_prolog" if result else "unavailable_not_safe",
            "warnings": warnings, "clinical_probability": False,
            "explanation": descriptions[relation] + " Все исходные гипотезы, баллы, основания, вопросы и предупреждения Prolog сохранены. Баллы механизмов не усредняются; ML не исключает гипотезы и не назначает лечение."}
