"""Read-only explanations of the existing Prolog report, never a second engine."""

import json

from models.results import json_ready
from services.prolog import PrologExecutionError, PrologUnavailableError


LABELS = {
    "present": "присутствует", "absent": "явно отсутствует", "unknown": "неизвестно",
    "conflicting": "противоречивые данные", "mild": "слабая", "moderate": "умеренная",
    "severe": "выраженная", "supports": "поддерживает гипотезу",
    "argues_against": "свидетельствует против гипотезы; не исключает заболевание",
    "indeterminate": "недостаточно оснований для автоматической интерпретации",
    "not_assessed": "не оценено", "not_done": "не выполнено", "pending": "ожидается",
    "completed": "завершено", "cancelled": "отменено", "valid": "пригодно",
    "invalid": "недостоверно", "inconclusive": "неопределённый результат",
    "positive": "положительный", "negative": "отрицательный",
    "detected": "обнаружено", "not_detected": "не обнаружено",
    "reviewed": "сроки явно проверены", "child": "ребёнок", "adult": "взрослый",
    "applicable": "применимо", "inapplicable": "неприменимо",
    "insufficient_data": "недостаточно данных", "limited_evidence": "ограниченные данные",
    "hypothesis_only_not_diagnosis": "учебная гипотеза, не диагноз",
    "educational_hypotheses_only": "только учебные гипотезы",
    "laboratory_evidence_requires_review": "лабораторная поддержка требует оценки",
    "emergency_assessment": "требуется неотложная оценка",
    "review_restrictions": "требуется проверка ограничений лечения",
    "review_risk_context": "требуется уточнение контекста риска",
    "no_detected_alert_not_safety_confirmation": "сигналы не выявлены; безопасность не подтверждена",
    "triggered": "условие ограничения выявлено", "not_triggered": "условие не выявлено",
    "context_unresolved": "контекст риска не уточнён", "known_risk_context": "контекст риска известен",
    "age_group": "возрастная группа", "immunosuppression": "иммуносупрессия",
    "immunosuppression_required": "уточнить наличие иммуносупрессии",
    "condition_subtype_and_activity_required": "уточнить подтип и активность хронического состояния",
    "serious_beta_lactam_hypersensitivity": "тяжёлая реакция на бета-лактамы в анамнезе",
    "partial": "неполный охват", "not_a_diagnosis": "не является диагнозом",
    "not_collected": "не собраны", "explicitly_reviewed": "явно проверены",
    "respiratory_swab": "мазок дыхательных путей", "nasopharyngeal_swab": "назофарингеальный мазок",
    "throat_swab": "мазок из зева", "serum": "сыворотка", "blood": "кровь",
    "stool": "кал", "skin_lesion": "материал кожного очага",
    "vca_igm": "VCA IgM", "vca_igg": "VCA IgG", "ebna_igg": "EBNA IgG",
    "alt": "АЛТ", "total_bilirubin": "общий билирубин",
    "units_per_litre": "Ед/л", "micromoles_per_litre": "мкмоль/л",
    "unknown_specimen": "материал неизвестен", "unknown_timing": "сроки неизвестны",
    "outside_documented_window": "за пределами внесённого временного окна",
    "uncertain_window": "временной интервал требует уточнения",
    "nasal_group": "Носовые симптомы", "stool_group": "Кишечные симптомы",
    "chemosensory_group": "Обоняние и вкус", "lymph_group": "Лимфатические узлы",
}

RULE_LABELS = {
    "r01_present": "Регистрация присутствующего признака",
    "r02_absent": "Регистрация явно отсутствующего признака",
    "r03_conflict": "Регистрация противоречия",
    "r04_parent": "Наследование признака от подтипа",
    "r05_candidate": "Основание рассмотреть заболевание по признаку",
    "r06_group": "Указание группы заболевания",
    "r07_contrary": "Признак против учебного профиля",
    "r08_laboratory": "Лабораторная поддержка кандидата",
    "r09_emergency": "Предупреждение по признаку безопасности",
    "r10_safety_first": "Приоритет предупреждения безопасности",
    "r11_chronic": "Предупреждение по хроническому фактору риска",
    "r12_clarify": "Необходимость разрешить противоречие",
    "r13_laboratory_candidate": "Основание рассмотреть заболевание по анализам",
    "r14_uncertain_emergency": "Предупреждение при противоречивом признаке безопасности",
}

LIMITATIONS = [
    "Учебный балл соответствия не является клинической вероятностью и не устанавливает диагноз.",
    "Вес отдельного признака не равен баллам: связанные признаки объединяются в группы.",
    "Лабораторная поддержка показана отдельно и не прибавляется к симптомному баллу.",
    "Выраженность и длительность не дают произвольных надбавок; сезонные надбавки не применяются.",
    "Полнота профиля, полнота ввода и заполненность метаданных — разные показатели, не достоверность диагноза.",
    "Рейтинг включает весь справочник, в том числе заболевания без поддерживающих данных.",
    "Первое сохранённое доказательство заключения не является перечнем всех возможных доказательств.",
    "Каталог предупреждений и противопоказаний неполон; отсутствие предупреждения не означает безопасность.",
]


def term_args(value, functor=None):
    if isinstance(value, dict) and "functor" in value and "args" in value:
        if functor is None or value["functor"] == functor:
            return value["args"]
    return []


def key(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


class ExplanationService:
    """Project trusted DiagnosisResult/JSON and its frozen input into readable evidence.

    Request-local renderer instances prevent cross-patient state. No diagnose/validate
    call is made here; optional Prolog calls only load dictionaries and decompose
    already reported score components. The caller retains the original result.
    """

    def __init__(self, prolog):
        self.prolog = prolog

    def explain(self, result, input_snapshot=None, knowledge_sha256=None):
        report = json_ready(result)
        snapshot = json_ready(input_snapshot) if input_snapshot is not None else None
        metadata, decomposition = {}, []
        context = "unavailable"
        try:
            fingerprint = self.prolog.knowledge_fingerprint()
            metadata = self.prolog.request("explanation_reference")
            context = "matching" if knowledge_sha256 == fingerprint else (
                "unverified" if knowledge_sha256 is None else "mismatch")
            # Only the matching frozen knowledge may provide new numeric detail.
            if context == "matching":
                decomposition = self.prolog.request("explanation_components", [
                    {"disease": h["disease"], "components": h["components"]} for h in report["ranking"]])
        except (PrologExecutionError, PrologUnavailableError):
            context = "unavailable"
        return _Explanation(report, snapshot, metadata, decomposition, context, knowledge_sha256).build()


class _Explanation:
    def __init__(self, report, snapshot, metadata, decomposition, context, fingerprint):
        self.report, self.snapshot = report, snapshot
        self.context, self.fingerprint = context, fingerprint
        self.names = {r["id"]: r["name"] for r in metadata.get("names", [])}
        self.assertions = {r["id"]: r for r in metadata.get("assertions", [])}
        self.rules = {r["id"]: r for r in metadata.get("rules", [])}
        self.risks = {r["assertion"]: r["required_context"] for r in metadata.get("risks", [])}
        self.decomposition = {r["disease"]: r for r in decomposition}
        self.nodes = self.chain()

    def label(self, value):
        if isinstance(value, str) and value.endswith("_group") and value[:-6] in self.names:
            return self.names[value[:-6]]
        return self.names.get(value, LABELS.get(value, str(value)))

    def text(self, value, depth=0):
        if depth > 32:
            return "Достигнут предел раскрытия; см. исходное основание."
        render = lambda v: self.text(v, depth + 1)
        if value is None:
            return "неизвестно"
        if isinstance(value, list):
            return "; ".join(render(v) for v in value) or "нет записей"
        if not isinstance(value, dict):
            return self.label(value)
        args, f = term_args(value), value.get("functor")
        if not f:
            return "; ".join(f"{k}: {render(v)}" for k, v in value.items())
        a = [render(v) for v in args]
        if f == "hours":
            return "–".join(a) + " ч"
        if f == "obs" and len(a) == 4:
            return f"{a[0]}: {a[1]}; выраженность: {a[2]}; длительность: {a[3]}"
        if f in {"sign", "observation"} and len(a) == 2:
            return f"Признак «{a[0]}»: {a[1]}"
        if f == "observed" and len(a) == 3:
            return f"Нормализованный признак «{a[0]}»: {a[1]}. Исходные наблюдения: {a[2]}"
        if f == "proof" and len(a) == 2:
            return f"Основание {a[0]}: {a[1]}"
        if f == "proof" and len(a) == 3:
            return f"Основание {a[0]}; условие: {a[1]}; состояние: {a[2]}"
        if f == "lab" and len(a) == 7:
            return (f"{a[0]}, компонент {a[1]}; материал: {a[2]}; выполнение: {a[3]}; "
                    f"результат: {a[4]}; качество: {a[5]}; сроки: {a[6]}")
        if f == "item" and len(a) == 5:
            return f"{a[0]} / {a[1]}: {a[2]}; результаты: {a[3]}; основание: {a[4]}"
        if f == "laboratory_evidence" and len(a) == 3:
            return f"Лабораторные основания: {a[0]}; дополнительные основания: {a[1]}; {a[2]}"
        if f == "laboratory" and len(a) == 1:
            return a[0]
        patterns = {
            "candidate": "Рассмотреть заболевание: {}", "unresolved": "Не разрешено противоречие: {}",
            "consider_group": "Рассмотреть группу: {}", "contrary": "Против профиля «{}»: {}",
            "laboratory_support": "Лабораторная поддержка: {}", "alert": "Предупреждение: {}",
            "priority": "Приоритет «{}»: {}", "risk_warning": "Хронический риск «{}»: {}",
            "request_clarification": "Уточнить признак: {}", "derived": "Ранее полученное заключение: {}",
            "profile": "Связь профиля «{}» с признаком «{}»", "assertion": "Утверждение базы: {}",
            "hierarchy": "Подтип «{}» относится к признаку «{}»", "membership": "«{}» относится к группе «{}»",
            "history": "Анамнез: {}", "disease_context": "Известное внешнее сведение о заболевании: {}",
            "symptom_context": "Состояние признака: {}", "age_group": "Возрастная группа: {}",
            "all": "Все условия: {}", "condition_reviewed": "Проверка подтипа и активности: {}",
            "disease": "Внешний контекст заболевания: {}", "numeric": "{} {}",
            "attributes": "Выраженность: {}; длительность: {}",
            "quality": "Качество: {}", "panel_component": "Компонент панели: {}",
        }
        pattern = patterns.get(f)
        if pattern and pattern.count("{}") == len(a):
            return pattern.format(*a)
        return f"{f} ({'; '.join(a)})"  # Unknown schema is visible, never invented.

    def citations(self, value):
        found = []

        def walk(v):
            if isinstance(v, str) and v in self.assertions:
                found.append(v)
            elif isinstance(v, list):
                for item in v:
                    walk(item)
            elif isinstance(v, dict):
                a, f = term_args(v), v.get("functor")
                positions = {"assertion": 0, "detail": 3, "evidence": 3, "item": 4, "proof": 0}
                if f in positions and len(a) > positions[f]:
                    ident = a[positions[f]]
                    if isinstance(ident, str) and ident not in self.rules:
                        found.append(ident)
                for item in v.values():
                    walk(item)

        walk(value)
        rows = []
        for ident in dict.fromkeys(found):
            assertion = self.assertions.get(ident, {}) if self.context == "matching" else {}
            sources = []
            for evidence in assertion.get("sources", []):
                a = term_args(evidence, "evidence")
                if len(a) == 4:
                    sources.append(dict(zip(("id", "title", "url", "locator"), a)))
            rows.append({"assertion_id": ident, "status": assertion.get("status", "unresolved"), "sources": sources})
        return rows

    def chain(self):
        rows = self.report.get("forward", [])
        ids = {key(r["conclusion"]): f"step-{i + 1}" for i, r in enumerate(rows)}
        nodes = []
        for i, row in enumerate(rows):
            a = term_args(row["proof"], "proof")
            rule_id, facts = (a[0], a[1]) if len(a) == 2 else (None, [])
            dependencies = []
            for fact in facts:
                derived = term_args(fact, "derived")
                if derived:
                    dependencies.append({"node_id": ids.get(key(derived[0])), "conclusion": derived[0]})
            definition = self.rules.get(rule_id) if self.context == "matching" else None
            nodes.append({"id": f"step-{i + 1}", "order": i + 1, "rule_id": rule_id,
                          "rule_name": RULE_LABELS.get(rule_id, str(rule_id)),
                          "conclusion": row["conclusion"], "text": self.text(row["conclusion"]),
                          "facts": [{"raw": f, "text": self.text(f), "sources": self.citations(f)} for f in facts],
                          "dependencies": dependencies, "rule_definition": definition, "raw": row,
                          "sources": self.citations(facts)})
        return nodes

    def observation_details(self, details, used):
        rows = []
        for detail in details:
            a = term_args(detail, "detail")
            if len(a) != 5:
                rows.append({"raw": detail, "text": self.text(detail), "sources": self.citations(detail)})
                continue
            symptom, state, metadata, assertion, applicability = a
            rows.append({"symptom_id": symptom, "name": self.label(symptom), "state": state,
                         "metadata": metadata, "applicability": applicability,
                         "used_in_score": symptom in used, "text": f"{self.label(symptom)}: {self.label(state)}",
                         "note": ("Применимость контекста неизвестна; это не отрицательное наблюдение."
                                  if applicability == "unknown" else
                                  "Данные отсутствуют или неизвестны; это не отрицательное наблюдение."
                                  if state == "unknown" else
                                  "Противоречие сохранено; конфликтная группа не получает отрицательный вклад."
                                  if state == "conflicting" else
                                  "Учтён в компоненте группы." if symptom in used else
                                  "Отдельный вклад не добавлен: состав использованных признаков приведён в таблице."),
                         "raw": detail, "sources": self.citations(detail)})
        return rows

    def score(self, hypothesis):
        decomposition = self.decomposition.get(hypothesis["disease"], {})
        expanded = {g["group"]: g for g in decomposition.get("groups", [])}
        groups, used = [], set()
        for component in hypothesis["components"]:
            a = term_args(component, "component")
            if len(a) != 5:
                groups.append({"raw": component, "unrecognized": True})
                continue
            group, cap, contribution, known, evidence = a
            features = []
            for item in evidence:
                e = term_args(item, "evidence")
                if len(e) == 4:
                    symptom, state, weight, assertion = e
                    used.add(symptom)
                    numeric = next((f for f in expanded.get(group, {}).get("features", [])
                                    if f["symptom"] == symptom and f["state"] == state and f["assertion"] == assertion), {})
                    features.append({"symptom_id": symptom, "name": self.label(symptom), "state": state,
                                     "weight": weight, "factor": numeric.get("factor"),
                                     "group_contribution": numeric.get("group_contribution"),
                                     "score_contribution": numeric.get("score_contribution"),
                                     "sources": self.citations(item), "raw": item})
            groups.append({"group_id": group, "name": self.label(group), "cap": cap, "contribution": contribution,
                           "known_weight": known, "features": features, "raw": component})
        return {"value": hypothesis["score"], "rank": hypothesis["rank"],
                "score_status": hypothesis["score_status"], "coverage": hypothesis["coverage"],
                "metadata_completeness": hypothesis["metadata_completeness"],
                "denominator": decomposition.get("denominator"), "groups": groups,
                "formula": "Балл = 100 × сумма вкладов групп / сумма пределов групп.",
                "feature_note": "Предел группы — максимальный вес её профиля. Вклад признака раскрывается внутри группы; веса не суммируются как независимые баллы.",
                "decomposition_available": bool(decomposition)}, used

    def laboratory(self, evidence):
        a = term_args(evidence, "laboratory_evidence")
        items = []
        for item in a[0] if a else []:
            data = term_args(item, "item")
            if len(data) != 5:
                items.append({"raw": item, "text": self.text(item), "sources": self.citations(item)})
                continue
            test, analyte, status, rows, assertion = data
            labs = []
            for row in rows:
                values = term_args(row, "lab")
                if len(values) != 7:
                    labs.append({"raw": row, "text": self.text(row)})
                    continue
                names = ("test_id", "analyte_id", "specimen", "workflow", "value", "quality", "timing")
                lab = dict(zip(names, values))
                lab.update(raw=row, text="; ".join(f"{title}: {self.text(v)}" for title, v in zip(
                    ("Исследование", "Компонент", "Материал", "Выполнение", "Результат", "Качество", "Сроки"), values)))
                labs.append(lab)
            items.append({"test_id": test, "name": self.label(test), "analyte_id": analyte,
                          "status": status, "text": self.text(status), "rows": labs,
                          "sources": self.citations(item), "raw": item})
        return {"items": items, "extra": a[1] if len(a) > 1 else [], "raw": evidence,
                "sources": self.citations(evidence),
                "note": "Незавершённый, неизвестный или неопределённый результат не означает отрицательный анализ. Поддержка не равна диагнозу."}

    def hypothesis(self, h):
        score, used = self.score(h)
        nodes = [n for n in self.nodes if h["disease"] in term_args(n["conclusion"])]
        candidates = [n for n in nodes if n["conclusion"].get("functor") == "candidate"]
        why = ["Заболевание включено в полный справочный рейтинг; это само по себе не подтверждает гипотезу."]
        if candidates:
            why.append("Есть сохранённое основание рассмотреть гипотезу: " + "; ".join(n["rule_name"] for n in candidates) + ".")
        else:
            why.append("Сохранённого заключения candidate для этой гипотезы нет.")
        why.append(f"Положительных групп: {h['positive_groups']}; статус данных: {self.label(h['data_status'])}.")
        why.append(f"Лабораторная поддержка: {self.label(h['laboratory'])}.")
        return {"disease_id": h["disease"], "name": self.label(h["disease"]), "why": why,
                "data_status": h["data_status"], "score": score,
                **{name: self.observation_details(h[name], used) for name in ("supporting", "contradicting", "missing", "conflicts")},
                "laboratory_status": h["laboratory"], "laboratory": self.laboratory(h["laboratory_evidence"]),
                "stage_context": {"raw": h["stage_context"], "text": self.text(h["stage_context"]), "sources": self.citations(h["stage_context"])},
                "chain_node_ids": [n["id"] for n in nodes]}

    def safety(self):
        safety = self.report["safety"]
        warnings = []
        for category in ("alerts", "restrictions", "chronic_risks"):
            for row in safety[category]:
                a = row["details"]
                text, required = self.text(a), None
                if row["code"] == "alert" and len(a) == 3:
                    text = f"{self.label(a[0])}. Причина: {self.label(a[1])}. Основание: {self.text(a[2])}"
                elif row["code"] == "restriction" and len(a) == 4:
                    proof = term_args(a[3], "proof")
                    required = proof[1] if len(proof) == 3 else None
                    text = f"{self.label(a[0])}: {self.label(a[1])}. Статус: {self.label(a[2])}."
                    if required is not None:
                        text += f" Проверяемое условие: {self.text(required)}; состояние: {self.label(proof[2])}."
                elif row["code"] == "risk" and len(a) == 4:
                    required = self.risks.get(a[3]) if self.context == "matching" else None
                    text = f"{self.label(a[0])}; хроническое состояние: {self.label(a[1])}; {self.label(a[2])}."
                    if required:
                        text += f" Требуемое уточнение: {self.text(required)}."
                warnings.append({"category": category, "code": row["code"], "text": text,
                                 "required_context": required, "raw": row,
                                 "sources": self.citations({"functor": "assertion", "args": [a[3]]})
                                 if row["code"] == "risk" and len(a) == 4 else self.citations(a)})
        return {"priority": safety["priority"], "text": self.label(safety["priority"]),
                "coverage": safety["coverage"], "treatment_safety": safety["treatment_safety"],
                "warnings": warnings, "note": LIMITATIONS[-1]}

    def build(self):
        hypotheses = [self.hypothesis(h) for h in self.report["ranking"]]
        completeness = term_args(self.report["input_completeness"], "completeness")
        snapshot = self.snapshot or {}
        observed_labs = [(self.text(term_args(row["raw"], "lab")), row["raw"])
                         for h in hypotheses for item in h["laboratory"]["items"] for row in item.get("rows", [])]
        return {"version": "explanation_stage9_v1", "diagnosis_version": self.report["version"],
                "knowledge_version": self.report["knowledge_version"], "knowledge_sha256": self.fingerprint,
                "source_context": self.context,
                "source_note": ("Источники сопоставлены с той же загруженной базой знаний."
                                if self.context == "matching" else
                                "Совпадение базы знаний не подтверждено. Исходные основания сохранены; ссылки и числовая детализация из текущей базы не приписываются историческому отчёту."),
                "status": self.report["status"], "status_text": self.label(self.report["status"]),
                "input_completeness": {"raw": self.report["input_completeness"],
                                       "known": completeness[0] if len(completeness) == 3 else None,
                                       "total": completeness[1] if len(completeness) == 3 else None,
                                       "percent": completeness[2] if len(completeness) == 3 else None},
                "hypotheses": hypotheses, "safety": self.safety(), "chain": self.nodes,
                "rounds": self.report["rounds"], "limitations": list(LIMITATIONS),
                "input_snapshot_available": self.snapshot is not None,
                "input_context": {k: snapshot.get(k, []) for k in ("conditions", "context")},
                "unassigned_labs": [lab for lab in snapshot.get("labs", [])
                                    if not any(term_args(raw, "lab")[:2] == [lab["test_id"], lab["analyte_id"]]
                                               for _, raw in observed_labs)],
                "uncertainty": {"insufficient_data": self.report["status"] == "insufficient_data",
                                "questions": self.report["questions"],
                                "note": "Неизвестный признак, отсутствие записи и противоречие не приравниваются к отсутствию симптома. Отрицательный анализ не исключает заболевание."}}
