"""Orchestrate transport and typed projections; inference remains in Prolog."""

from models.diagnosis import DiagnosisInput
from models.results import ClarificationQuestion, DiagnosisResult
from services.prolog import PrologExecutionError


class DiagnosisService:
    def __init__(self, prolog):
        self.prolog = prolog

    @staticmethod
    def _validated(data):
        # Revalidate public dataclass inputs too: constructors do not bypass contracts.
        if isinstance(data, DiagnosisInput):
            from dataclasses import asdict
            payload = asdict(data)
            for key in ("observations", "labs", "conditions", "context", "asked"):
                payload[key] = list(payload[key])
            return DiagnosisInput.from_dict(payload)
        return DiagnosisInput.from_dict(data)

    def diagnose(self, data):
        request = self._validated(data)
        result = self.prolog.request("diagnose", request.case_payload())
        try:
            return DiagnosisResult.from_prolog(result, request.patient)
        except (KeyError, TypeError, ValueError):
            raise PrologExecutionError("Некорректная структура ответа Prolog.") from None

    def questions(self, data):
        request = self._validated(data)
        result = self.prolog.request("questions", request.case_payload())
        try:
            return tuple(ClarificationQuestion.from_prolog(q) for q in result)
        except (KeyError, TypeError, ValueError):
            raise PrologExecutionError("Некорректная структура вопросов Prolog.") from None

    def catalog(self, kind):
        if kind not in {"diseases", "symptoms", "tests"}:
            raise ValueError("Unknown catalog")
        return self.prolog.request(kind)
