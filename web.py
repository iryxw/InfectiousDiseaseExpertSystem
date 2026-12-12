"""Page navigation; interactive views use the JSON API."""

from flask import Blueprint, redirect, render_template, url_for, request, send_file, abort
from services.ontology import OntologyService, OWL_PATH
from owlready2 import OwlReadyError
import json
from jinja2 import UndefinedError
from config import BASE_DIR as ROOT

pages = Blueprint("pages", __name__)

SECTIONS = (
    ("diagnosis", "/diagnosis", "Диагностика", "01", "Симптомы и диагностические гипотезы", "Ввод симптомов и формирование гипотез появятся на следующих этапах."),
    ("patients", "/patients", "Пациенты", "02", "Карточки пациентов", "Раздел для вымышленных учебных карточек. Карточки пока не создаются."),
    ("history", "/history", "История обследований", "03", "История обследований", "Сохранение и просмотр обследований пока не реализованы."),
    ("diseases", "/diseases", "Заболевания", "04", "Справочник заболеваний", "Справочник будет наполнен после проверки источников знаний."),
    ("knowledge", "/knowledge", "База знаний", "05", "Факты, правила и фреймы", "Подготовлены пустые файлы Prolog. Медицинские знания ещё не добавлены."),
    ("network", "/network", "Семантическая сеть", "06", "Связи между понятиями", "Граф появится после формирования единого источника знаний."),
    ("ontology", "/ontology", "Онтология", "07", "Онтологическая модель", "Просмотр OWL-модели будет доступен после разработки онтологии."),
    ("ml", "/ml", "Машинное обучение", "08", "Синтетический ML-эксперимент", "Отдельный учебный эксперимент без интеграции с диагностикой."),
    ("hybrid", "/hybrid", "Гибридный вывод", "09", "Prolog и ML", "Сопоставление независимых результатов."),
    ("evaluation", "/evaluation", "Оценка эффективности", "10", "Проверка качества системы", "Самостоятельный раздел оценки эффективности ещё не реализован. Имеющиеся результаты относятся к синтетическим учебным экспериментам."),
)


@pages.app_context_processor
def navigation():
    return {"sections": SECTIONS}


@pages.get("/")
def index():
    return redirect(url_for("pages.diagnosis"))


def section_view(section):
    if section[0] == "hybrid":
        return render_template("hybrid.html", section=section)
    if section[0] == "ml":
        try:
            report = json.loads((ROOT / "data/ml/artifacts/report.json").read_text(encoding="utf-8"))
            manifest = json.loads((ROOT / "data/ml/manifest.json").read_text(encoding="utf-8"))
            if report["dataset_sha256"] != manifest["dataset_sha256"] or report["knowledge_sha256"] != manifest["knowledge_sha256"]:
                raise ValueError("Stale ML report")
            required = {"comparison", "split", "selected_model", "catalog", "labels", "examples", "feature_count", "missing_fraction"}
            if not isinstance(report, dict) or not required <= report.keys():
                raise ValueError("Incomplete ML report")
            return render_template("ml.html", section=section, report=report, manifest=manifest)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, UndefinedError):
            return render_template("ml.html", section=section, report=None, manifest=None), 503
    if section[0] == "ontology":
        kind, query = request.args.get("kind", "individual"), request.args.get("q", "")
        if set(request.args) - {"kind", "q"} or any(len(request.args.getlist(k)) != 1 for k in request.args):
            abort(422)
        service = None
        try:
            service = OntologyService()
            return render_template("ontology.html", section=section, entities=service.entities(kind, query),
                                   stats=service.statistics(), kind=kind, query=query, error=None)
        except ValueError:
            abort(422)
        except (OSError, RuntimeError, OwlReadyError):
            return render_template("ontology.html", section=section, entities=[], stats=None,
                                   kind=kind, query=query, error="Не удалось загрузить локальную онтологию. Проверьте OWL-файл и повторите открытие раздела."), 503
        finally:
            if service:
                service.close()
    if section[0] == "network":
        return render_template("network.html", section=section)
    template = "workspace.html" if section[0] in {"patients", "diagnosis", "history", "diseases", "knowledge"} else "section.html"
    return render_template(template, section=section)


@pages.get("/ontology/download")
def ontology_download():
    return send_file(OWL_PATH, as_attachment=True, download_name="infectious-diseases.owl", mimetype="application/rdf+xml")


for section in SECTIONS:
    pages.add_url_rule(
        section[1], endpoint=section[0],
        view_func=lambda section=section: section_view(section), methods=["GET"],
    )
