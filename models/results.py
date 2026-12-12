"""Typed projections of Prolog results. No scores or medical decisions are recomputed."""

from dataclasses import dataclass, fields, is_dataclass


@dataclass(frozen=True)
class LogicalTerm:
    functor: str
    args: tuple


def decode_term(value):
    if isinstance(value, list):
        return tuple(decode_term(v) for v in value)
    if isinstance(value, dict):
        if set(value) == {"functor", "args"}:
            return LogicalTerm(value["functor"], tuple(decode_term(v) for v in value["args"]))
        return {key: decode_term(item) for key, item in value.items()}
    return value


def json_ready(value):
    if is_dataclass(value):
        return {f.name: json_ready(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, dict):
        return {key: json_ready(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [json_ready(item) for item in value]
    return value


@dataclass(frozen=True)
class DiagnosticHypothesis:
    disease: str
    score: float | None
    score_status: str
    rank: int | None
    coverage: float
    positive_groups: int
    data_status: str
    supporting: tuple
    contradicting: tuple
    conflicts: tuple
    missing: tuple
    components: tuple
    metadata_completeness: float
    laboratory: str
    laboratory_evidence: LogicalTerm
    stage_context: LogicalTerm

    @classmethod
    def from_prolog(cls, row):
        data = {key: decode_term(value) for key, value in row.items()}
        data["score_status"] = "undefined" if data["score"] == "undefined" else "calculated"
        if data["score_status"] == "undefined":
            data["score"] = None
        if data["rank"] == "undefined":
            data["rank"] = None
        return cls(**data)


@dataclass(frozen=True)
class ClarificationQuestion:
    id: LogicalTerm
    priority: int
    value: float
    reason: object

    @classmethod
    def from_prolog(cls, row):
        term = decode_term(row)
        if not isinstance(term, LogicalTerm) or term.functor != "question" or len(term.args) != 4:
            raise ValueError("Invalid question response")
        return cls(*term.args)


@dataclass(frozen=True)
class Warning:
    code: str
    details: tuple

    @classmethod
    def from_prolog(cls, row):
        term = decode_term(row)
        if not isinstance(term, LogicalTerm):
            raise ValueError("Invalid warning response")
        return cls(term.functor, term.args)


@dataclass(frozen=True)
class InferenceBasis:
    conclusion: object
    proof: LogicalTerm

    @classmethod
    def from_prolog(cls, row):
        term = decode_term(row)
        if not isinstance(term, LogicalTerm) or term.functor != "derived" or len(term.args) != 2:
            raise ValueError("Invalid inference response")
        return cls(*term.args)


@dataclass(frozen=True)
class SafetyReport:
    priority: str
    alerts: tuple[Warning, ...]
    restrictions: tuple[Warning, ...]
    chronic_risks: tuple[Warning, ...]
    treatment_safety: str
    coverage: str

    @classmethod
    def from_prolog(cls, row):
        return cls(row["priority"], *(tuple(Warning.from_prolog(w) for w in row[key])
                   for key in ("alerts", "restrictions", "chronic_risks")),
                   row["treatment_safety"], row["coverage"])


@dataclass(frozen=True)
class DiagnosisResult:
    patient: object
    status: str
    safety: SafetyReport
    ranking: tuple[DiagnosticHypothesis, ...]
    forward: tuple[InferenceBasis, ...]
    rounds: int
    questions: tuple[ClarificationQuestion, ...]
    investigations: tuple[LogicalTerm, ...]
    input_completeness: LogicalTerm
    version: str
    knowledge_version: str
    clinical_probability: bool

    @classmethod
    def from_prolog(cls, row, patient=None):
        return cls(patient, row["status"], SafetyReport.from_prolog(row["safety"]),
                   tuple(DiagnosticHypothesis.from_prolog(h) for h in row["ranking"]),
                   tuple(InferenceBasis.from_prolog(p) for p in row["forward"]), row["rounds"],
                   tuple(ClarificationQuestion.from_prolog(q) for q in row["questions"]),
                   tuple(decode_term(q) for q in row["investigations"]), decode_term(row["input_completeness"]),
                   row["version"], row["knowledge_version"], row["clinical_probability"])

    def to_dict(self):
        return json_ready(self)
