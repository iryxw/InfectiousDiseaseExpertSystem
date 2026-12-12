"""Storage contracts. Medical IDs are validated by Prolog, not local catalogs."""

from dataclasses import asdict
from datetime import datetime, timezone

from models.diagnosis import ChronicConditionInput, InputValidationError, PatientInput, choice, object_fields

PATIENT_FIELDS = {"full_name", "age_months", "sex", "is_synthetic", "conditions", "conditions_completeness"}
ENCOUNTER_FIELDS = {"observed_at", "observations", "labs", "context", "asked"}


def revision(value):
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value < 9223372036854775807:
        raise InputValidationError("revision", "Требуется положительная целочисленная версия записи.")
    return value


def pagination(limit, offset):
    if (isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100
            or isinstance(offset, bool) or not isinstance(offset, int) or not 0 <= offset <= 1000000000):
        raise InputValidationError("pagination")


def timestamp(value):
    if not isinstance(value, str):
        raise InputValidationError("observed_at", "Требуется ISO 8601 с часовым поясом.")
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.utcoffset() is None:
            raise ValueError()
        return parsed.astimezone(timezone.utc).isoformat(timespec="microseconds")
    except (ValueError, OverflowError):
        raise InputValidationError("observed_at", "Требуется ISO 8601 с часовым поясом.") from None


def patient_data(data):
    object_fields(data, PATIENT_FIELDS, "patient")
    patient = PatientInput.parse({k: v for k, v in data.items() if k in {"full_name", "age_months", "sex", "is_synthetic"}})
    if patient.full_name is None or not patient.full_name.strip():
        raise InputValidationError("full_name", "Укажите вымышленное ФИО.")
    conditions = data.get("conditions", [])
    if not isinstance(conditions, list) or len(conditions) > 100:
        raise InputValidationError("conditions")
    conditions = [asdict(ChronicConditionInput.parse(c, f"conditions[{i}]")) for i, c in enumerate(conditions)]
    ids = [c["condition_id"] for c in conditions]
    if len(set(ids)) != len(ids):
        raise InputValidationError("conditions", "Повтор идентификатора хронического состояния.")
    return {"full_name": patient.full_name.strip(), "age_months": patient.age_months, "sex": patient.sex,
            "is_synthetic": True, "conditions": conditions,
            "conditions_completeness": choice(data.get("conditions_completeness", "not_collected"),
                {"not_collected", "partial", "explicitly_reviewed"}, "conditions_completeness")}
