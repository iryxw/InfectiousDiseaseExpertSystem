"""Patient/encounter use cases. Completed results are historical snapshots."""

from dataclasses import asdict
from datetime import datetime, timezone
from uuid import uuid4, uuid5, NAMESPACE_URL

from database import ensure_schema, transaction
from database.repository import Repository
from models.diagnosis import DiagnosisInput, InputValidationError, object_fields, text
from models.records import PATIENT_FIELDS, ENCOUNTER_FIELDS, patient_data, revision, timestamp, pagination


class RecordNotFound(LookupError):
    pass


class RecordConflict(RuntimeError):
    pass


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def require_record(value):
    if value is None:
        raise RecordNotFound("Запись не найдена.")
    return value


def require_revision(value, expected):
    if value["revision"] != expected:
        raise RecordConflict("Запись изменена. Получите её актуальную версию.")


class RecordService:
    def __init__(self, diagnosis):
        self.diagnosis = diagnosis

    @staticmethod
    def repository():
        return Repository(ensure_schema())

    def _validate_conditions(self, conditions):
        if conditions:
            case = DiagnosisInput.from_dict({"conditions": conditions}).case_payload()
            self.diagnosis.prolog.request("validate", case)

    def create_patient(self, data, *, record_id=None):
        value = patient_data(data)
        self._validate_conditions(value["conditions"])
        repo = self.repository()
        patient_id = record_id or str(uuid4())
        with transaction(repo.db, write=True):
            if repo.patient(patient_id) is not None:
                raise RecordConflict("Запись уже существует.")
            repo.create_patient(patient_id, value, now())
            return repo.patient(patient_id)

    def get_patient(self, patient_id):
        text(patient_id, "patient_id", 100)
        repo = self.repository()
        with transaction(repo.db):
            return require_record(repo.patient(patient_id))

    def list_patients(self, query="", limit=50, offset=0):
        pagination(limit, offset)
        if not isinstance(query, str) or len(query) > 200:
            raise InputValidationError("q")
        repo = self.repository()
        with transaction(repo.db):
            return repo.patients(query.strip(), limit, offset)

    def update_patient(self, patient_id, patch):
        object_fields(patch, PATIENT_FIELDS | {"revision"}, "patient")
        expected = revision(patch.get("revision"))
        if not set(patch) - {"revision"}:
            raise InputValidationError("patient", "Нет полей для изменения.")
        current = self.get_patient(patient_id)
        require_revision(current, expected)
        merged = {k: current[k] for k in PATIENT_FIELDS}
        merged.update({k: v for k, v in patch.items() if k != "revision"})
        value = patient_data(merged)
        if "conditions" in patch:
            self._validate_conditions(value["conditions"])
        repo = self.repository()
        with transaction(repo.db, write=True):
            require_revision(require_record(repo.patient(patient_id)), expected)
            if not repo.update_patient(patient_id, expected, value, now()):
                raise RecordConflict("Запись изменена.")
            return repo.patient(patient_id)

    def delete_patient(self, patient_id, expected):
        text(patient_id, "patient_id", 100)
        expected = revision(expected)
        repo = self.repository()
        with transaction(repo.db, write=True):
            require_revision(require_record(repo.patient(patient_id)), expected)
            repo.delete_patient(patient_id)

    @staticmethod
    def _diagnostic_input(patient, value):
        metadata = {k: patient[k] for k in ("id", "full_name", "age_months", "sex", "is_synthetic")}
        return DiagnosisInput.from_dict({"patient": metadata, "conditions": patient["conditions"],
            **{k: value.get(k, []) for k in ("observations", "labs", "context", "asked")}})

    def create_encounter(self, patient_id, data):
        object_fields(data, ENCOUNTER_FIELDS, "encounter")
        patient = self.get_patient(patient_id)
        observed_at = timestamp(data["observed_at"]) if "observed_at" in data else now()
        typed = self._diagnostic_input(patient, data)
        self.diagnosis.prolog.request("validate", typed.case_payload())
        value = typed.case_payload()
        repo = self.repository()
        encounter_id = str(uuid4())
        with transaction(repo.db, write=True):
            require_revision(require_record(repo.patient(patient_id)), patient["revision"])
            repo.create_encounter(encounter_id, patient, observed_at, value, now())
            return repo.encounter(encounter_id)

    def get_encounter(self, encounter_id):
        text(encounter_id, "encounter_id", 100)
        repo = self.repository()
        with transaction(repo.db):
            return require_record(repo.encounter(encounter_id))

    @staticmethod
    def _draft(encounter, expected):
        require_revision(encounter, expected)
        if encounter["status"] != "draft":
            raise RecordConflict("Завершённое обследование неизменяемо. Создайте новое.")

    def update_encounter(self, encounter_id, patch):
        object_fields(patch, ENCOUNTER_FIELDS | {"revision"}, "encounter")
        expected = revision(patch.get("revision"))
        if not set(patch) - {"revision"}:
            raise InputValidationError("encounter", "Нет полей для изменения.")
        encounter = self.get_encounter(encounter_id)
        self._draft(encounter, expected)
        value = {k: patch.get(k, encounter[k]) for k in ENCOUNTER_FIELDS}
        observed_at = timestamp(value["observed_at"])
        typed = self._diagnostic_input(encounter["patient_snapshot"], value)
        self.diagnosis.prolog.request("validate", typed.case_payload())
        repo = self.repository()
        with transaction(repo.db, write=True):
            self._draft(require_record(repo.encounter(encounter_id)), expected)
            if not repo.update_encounter(encounter_id, expected, observed_at, typed.case_payload(), now()):
                raise RecordConflict("Обследование изменено.")
            return repo.encounter(encounter_id)

    def complete_encounter(self, encounter_id, data):
        object_fields(data, {"revision"}, "encounter")
        expected = revision(data.get("revision"))
        encounter = self.get_encounter(encounter_id)
        self._draft(encounter, expected)
        typed = self._diagnostic_input(encounter["patient_snapshot"], encounter)
        # No SQLite write lock is held while Prolog computes the result.
        result = self.diagnosis.diagnose(typed).to_dict()
        input_snapshot = asdict(typed)
        fingerprint = self.diagnosis.prolog.knowledge_fingerprint()
        repo = self.repository()
        with transaction(repo.db, write=True):
            self._draft(require_record(repo.encounter(encounter_id)), expected)
            if not repo.complete(encounter_id, expected, input_snapshot, result, fingerprint, now()):
                raise RecordConflict("Обследование изменено во время расчёта.")
            return repo.encounter(encounter_id)

    def history(self, patient_id=None, limit=50, offset=0):
        pagination(limit, offset)
        if patient_id is not None:
            text(patient_id, "patient_id", 100)
        repo = self.repository()
        with transaction(repo.db):
            if patient_id is not None:
                require_record(repo.patient(patient_id))
            return repo.history(patient_id, limit, offset)


def seed_demo(service):
    """Idempotent fixture import; does not overwrite existing cards or invent results."""
    import json
    from config import BASE_DIR

    records = json.loads((BASE_DIR / "data" / "demo_patients.json").read_text(encoding="utf-8"))
    count = 0
    for i, record in enumerate(records):
        record_id = str(uuid5(NAMESPACE_URL, f"knowledge-engineering-demo-patient-{i+1}"))
        try:
            service.get_patient(record_id)
        except RecordNotFound:
            try:
                service.create_patient(record, record_id=record_id)
                count += 1
            except RecordConflict:
                pass
    return count
