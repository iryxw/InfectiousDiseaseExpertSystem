"""Transport models and structural validation; no medical inference."""

from dataclasses import asdict, dataclass, fields
import math
import re


class InputValidationError(ValueError):
    def __init__(self, field, message="Некорректное значение поля."):
        super().__init__(message)
        self.field = field


def object_fields(value, allowed, path):
    if not isinstance(value, dict) or set(value) - set(allowed):
        raise InputValidationError(path, "Ожидается объект с разрешёнными полями.")
    return value


def text(value, path, limit=200):
    if not isinstance(value, str) or not value or len(value) > limit or any(ord(c) < 32 for c in value):
        raise InputValidationError(path, "Ожидается непустая строка допустимой длины.")
    return value


def identifier(value, path):
    value = text(value, path, 100)
    if not re.fullmatch(r"[a-z][a-z0-9_]*", value):
        raise InputValidationError(path, "Используйте идентификатор из справочника.")
    return value


def choice(value, options, path):
    value = "unknown" if value is None else value
    if not isinstance(value, str) or value not in options:
        raise InputValidationError(path)
    return value


def number(value, path):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value < 1e12:
        raise InputValidationError(path, "Ожидается конечное неотрицательное число.")
    return value


def duration(value, path):
    if value is None:
        return None
    if isinstance(value, dict):
        object_fields(value, {"min", "max"}, path)
        low, high = number(value.get("min"), path), number(value.get("max"), path)
        if high < low:
            raise InputValidationError(path, "Конец интервала предшествует началу.")
        return {"min": low, "max": high}
    return number(value, path)


STATES = {"present", "absent", "unknown"}


@dataclass(frozen=True)
class PatientInput:
    id: str | None = None
    full_name: str | None = None
    age_months: int | None = None
    sex: str = "unknown"
    is_synthetic: bool = True

    @classmethod
    def parse(cls, value):
        obj = object_fields(value, {f.name for f in fields(cls)}, "patient")
        if obj.get("is_synthetic") is not True:
            raise InputValidationError("patient.is_synthetic", "Допустимы только вымышленные учебные данные.")
        age = obj.get("age_months")
        if age is not None and (isinstance(age, bool) or not isinstance(age, int) or not 0 <= age <= 1800):
            raise InputValidationError("patient.age_months")
        return cls(
            text(obj["id"], "patient.id", 100) if obj.get("id") is not None else None,
            text(obj["full_name"], "patient.full_name") if obj.get("full_name") is not None else None,
            age, choice(obj.get("sex"), {"female", "male", "other", "unknown"}, "patient.sex"), True,
        )


@dataclass(frozen=True)
class SymptomObservation:
    symptom_id: str
    state: str = "unknown"
    severity: str = "unknown"
    duration_hours: object = None

    @classmethod
    def parse(cls, obj, path):
        object_fields(obj, {f.name for f in fields(cls)}, path)
        state = choice(obj.get("state"), STATES, path + ".state")
        severity = choice(obj.get("severity"), {"mild", "moderate", "severe", "unknown"}, path + ".severity")
        if state != "present" and severity != "unknown":
            raise InputValidationError(path + ".severity", "Выраженность задаётся для присутствующего симптома.")
        return cls(identifier(obj.get("symptom_id"), path + ".symptom_id"), state, severity,
                   duration(obj.get("duration_hours"), path + ".duration_hours"))


@dataclass(frozen=True)
class LabResultInput:
    test_id: str
    analyte_id: str
    specimen: str = "unknown"
    workflow: str = "not_done"
    value: object = None
    quality: str = "unknown"
    timing: object = None

    @classmethod
    def parse(cls, obj, path):
        object_fields(obj, {f.name for f in fields(cls)}, path)
        workflow = choice(obj.get("workflow", "not_done"), {"not_done", "pending", "completed", "cancelled"}, path + ".workflow")
        value = obj.get("value")
        if isinstance(value, dict):
            object_fields(value, {"number", "unit"}, path + ".value")
            value = {"number": number(value.get("number"), path + ".value.number"),
                     "unit": identifier(value.get("unit"), path + ".value.unit")}
        elif value is not None:
            value = choice(value, {"positive", "negative", "detected", "not_detected", "unknown", "invalid", "inconclusive"}, path + ".value")
            if value == "unknown":
                value = None
        if workflow != "completed" and value is not None:
            raise InputValidationError(path + ".value", "До завершения исследования результат неизвестен.")
        timing = obj.get("timing")
        if timing != "reviewed":
            timing = duration(timing, path + ".timing")
        return cls(identifier(obj.get("test_id"), path + ".test_id"),
                   identifier(obj.get("analyte_id"), path + ".analyte_id"),
                   identifier(obj.get("specimen", "unknown"), path + ".specimen"), workflow, value,
                   choice(obj.get("quality"), {"valid", "invalid", "unknown"}, path + ".quality"), timing)


@dataclass(frozen=True)
class ChronicConditionInput:
    condition_id: str
    state: str = "unknown"

    @classmethod
    def parse(cls, obj, path):
        object_fields(obj, {"condition_id", "state"}, path)
        return cls(identifier(obj.get("condition_id"), path + ".condition_id"),
                   choice(obj.get("state"), STATES, path + ".state"))


@dataclass(frozen=True)
class ContextInput:
    kind: str
    value: str
    id: str | None = None

    @classmethod
    def parse(cls, obj, path):
        object_fields(obj, {"kind", "value", "id"}, path)
        kind = choice(obj.get("kind"), {"age_group", "immunosuppression", "condition_reviewed", "history", "disease", "stage"}, path + ".kind")
        ident = None
        if kind in {"condition_reviewed", "history", "disease", "stage"}:
            ident = identifier(obj.get("id"), path + ".id")
        elif obj.get("id") is not None:
            raise InputValidationError(path + ".id")
        value = (identifier(obj.get("value"), path + ".value") if kind == "stage" else
                 choice(obj.get("value"), {"child", "adult", "unknown"} if kind == "age_group" else STATES, path + ".value"))
        return cls(kind, value, ident)


@dataclass(frozen=True)
class AskedQuestionInput:
    kind: str
    id: str
    analyte_id: str | None = None

    @classmethod
    def parse(cls, obj, path):
        object_fields(obj, {"kind", "id", "analyte_id"}, path)
        kind = choice(obj.get("kind"), {"symptom", "metadata", "context", "lab"}, path + ".kind")
        analyte = identifier(obj.get("analyte_id"), path + ".analyte_id") if kind == "lab" else None
        if kind != "lab" and obj.get("analyte_id") is not None:
            raise InputValidationError(path + ".analyte_id")
        return cls(kind, identifier(obj.get("id"), path + ".id"), analyte)


@dataclass(frozen=True)
class DiagnosisInput:
    patient: PatientInput | None = None
    observations: tuple[SymptomObservation, ...] = ()
    labs: tuple[LabResultInput, ...] = ()
    conditions: tuple[ChronicConditionInput, ...] = ()
    context: tuple[ContextInput, ...] = ()
    asked: tuple[AskedQuestionInput, ...] = ()

    @classmethod
    def from_dict(cls, obj):
        object_fields(obj, {f.name for f in fields(cls)}, "request")
        parsed = {}
        for key, model, limit in [("observations", SymptomObservation, 500), ("labs", LabResultInput, 128),
                                  ("conditions", ChronicConditionInput, 100), ("context", ContextInput, 128),
                                  ("asked", AskedQuestionInput, 200)]:
            values = obj.get(key, [])
            if not isinstance(values, list) or len(values) > limit:
                raise InputValidationError(key, "Ожидается список допустимой длины.")
            parsed[key] = tuple(model.parse(value, f"{key}[{i}]") for i, value in enumerate(values))
        patient = PatientInput.parse(obj["patient"]) if obj.get("patient") is not None else None
        return cls(patient=patient, **parsed)

    def case_payload(self):
        # Identity and free text never enter the Prolog engine.
        return {key: [asdict(item) for item in getattr(self, key)]
                for key in ("observations", "labs", "conditions", "context", "asked")}
