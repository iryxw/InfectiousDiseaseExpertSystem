"""Local JSON API. Medical inference is delegated to Prolog."""

import json
import sqlite3

from flask import Blueprint, current_app, jsonify, request, url_for
from werkzeug.exceptions import BadRequest, UnsupportedMediaType

from models.diagnosis import InputValidationError
from models.results import json_ready
from services.prolog import PrologExecutionError, PrologInputError, PrologUnavailableError
from services.records import RecordConflict, RecordNotFound
from network_api import register_network_routes

api = Blueprint("api", __name__, url_prefix="/api")

register_network_routes(api)


def service():
    return current_app.extensions["diagnosis_service"]


def reject_constant(_):
    raise ValueError("Non-finite JSON number")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def payload():
    if not request.is_json:
        raise UnsupportedMediaType()
    try:
        return json.loads(request.get_data(), object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (ValueError, UnicodeError, RecursionError):
        raise BadRequest("Некорректный JSON.") from None


@api.get("/diseases")
def diseases():
    return jsonify(items=service().catalog("diseases"))


@api.get("/symptoms")
def symptoms():
    return jsonify(items=service().catalog("symptoms"))


@api.get("/reference")
def reference():
    return jsonify(service().prolog.request("ui_reference"))


@api.get("/knowledge")
def knowledge():
    root = current_app.config["KNOWLEDGE_DIR"]
    from pathlib import Path
    names = ("facts.pl", "rules.pl", "frames.pl", "inference.pl", "inference_context.pl")
    return jsonify(files=[{"name": name, "content": (Path(root) / name).read_text(encoding="utf-8")}
                          for name in names])


@api.get("/tests")
def tests():
    return jsonify(items=service().catalog("tests"))


@api.post("/diagnose")
def diagnose():
    return jsonify(service().diagnose(payload()).to_dict())


def hybrid_response(data):
    result = current_app.extensions["hybrid_service"].diagnose(data)
    code = 422 if result["status"] == "invalid_input" else (503 if result["status"] == "unavailable" else 200)
    return jsonify(result), code


@api.post("/hybrid/diagnose")
def hybrid_diagnose():
    return hybrid_response(payload())


@api.get("/encounters/<encounter_id>/hybrid")
def encounter_hybrid(encounter_id):
    encounter = records().get_encounter(encounter_id)
    if encounter["status"] != "completed":
        raise RecordConflict("Обследование ещё не завершено.")
    # Explicit re-evaluation on CURRENT knowledge/model; never overwrites saved history.
    saved = encounter["diagnosis"]
    response, code = hybrid_response(saved["input_snapshot"])
    result = response.get_json()
    result["context"] = {"mode": "current_reassessment_of_saved_input", "encounter_id": encounter_id,
                         "saved_knowledge_sha256": saved["knowledge_sha256"], "saved_result_unchanged": True,
                         "input_snapshot": saved["input_snapshot"]}
    return jsonify(result), code


@api.post("/questions")
def questions():
    return jsonify(items=json_ready(service().questions(payload())))


def records():
    return current_app.extensions["record_service"]


def query_integer(name, default=None):
    values = request.args.getlist(name)
    if not values and default is not None:
        return default
    if len(values) != 1 or not values[0].isascii() or not values[0].isdigit() or len(values[0]) > 10:
        raise InputValidationError(name, "Требуется целочисленный параметр.")
    return int(values[0])


def pagination(allowed):
    if set(request.args) - set(allowed):
        raise InputValidationError("query", "Неизвестный параметр запроса.")
    limit, offset = query_integer("limit", 50), query_integer("offset", 0)
    if not 1 <= limit <= 100 or not 0 <= offset <= 1000000000:
        raise InputValidationError("pagination")
    return limit, offset


@api.get("/conditions")
def conditions():
    return jsonify(items=service().prolog.request("conditions"))


@api.get("/patients")
def patient_list():
    limit, offset = pagination({"q", "limit", "offset"})
    if len(request.args.getlist("q")) > 1:
        raise InputValidationError("q")
    return jsonify(records().list_patients(request.args.get("q", ""), limit, offset))


@api.post("/patients")
def patient_create():
    patient = records().create_patient(payload())
    return jsonify(patient), 201, {"Location": url_for("api.patient_card", patient_id=patient["id"])}


@api.get("/patients/<patient_id>")
def patient_card(patient_id):
    return jsonify(records().get_patient(patient_id))


@api.patch("/patients/<patient_id>")
def patient_update(patient_id):
    return jsonify(records().update_patient(patient_id, payload()))


@api.delete("/patients/<patient_id>")
def patient_delete(patient_id):
    if set(request.args) - {"revision"}:
        raise InputValidationError("query")
    records().delete_patient(patient_id, query_integer("revision"))
    return "", 204


@api.get("/patients/<patient_id>/encounters")
def patient_history(patient_id):
    limit, offset = pagination({"limit", "offset"})
    return jsonify(records().history(patient_id, limit, offset))


@api.post("/patients/<patient_id>/encounters")
def encounter_create(patient_id):
    encounter = records().create_encounter(patient_id, payload())
    return jsonify(encounter), 201, {"Location": url_for("api.encounter_card", encounter_id=encounter["id"])}


@api.get("/encounters")
def encounter_history():
    limit, offset = pagination({"limit", "offset"})
    return jsonify(records().history(limit=limit, offset=offset))


@api.get("/encounters/<encounter_id>")
def encounter_card(encounter_id):
    return jsonify(records().get_encounter(encounter_id))


@api.patch("/encounters/<encounter_id>")
def encounter_update(encounter_id):
    return jsonify(records().update_encounter(encounter_id, payload()))


@api.post("/encounters/<encounter_id>/diagnose")
def encounter_diagnose(encounter_id):
    return jsonify(records().complete_encounter(encounter_id, payload()))


@api.get("/encounters/<encounter_id>/result")
def encounter_result(encounter_id):
    encounter = records().get_encounter(encounter_id)
    if encounter["status"] != "completed":
        raise RecordConflict("Обследование ещё не завершено.")
    return jsonify(encounter["diagnosis"])


@api.get("/encounters/<encounter_id>/explanation")
def encounter_explanation(encounter_id):
    encounter = records().get_encounter(encounter_id)
    if encounter["status"] != "completed":
        raise RecordConflict("Обследование ещё не завершено.")
    saved = encounter["diagnosis"]
    return jsonify(current_app.extensions["explanation_service"].explain(
        saved["result"], saved["input_snapshot"], saved["knowledge_sha256"]))


@api.errorhandler(RecordNotFound)
def record_not_found(_):
    return jsonify(error={"code": "not_found", "message": "Запись не найдена."}), 404


@api.errorhandler(RecordConflict)
def record_conflict(error):
    return jsonify(error={"code": "conflict", "message": str(error)}), 409


@api.errorhandler(sqlite3.IntegrityError)
def integrity_error(_):
    return jsonify(error={"code": "integrity_conflict", "message": "Нарушение целостности или неизменяемости данных."}), 409


@api.errorhandler(sqlite3.DatabaseError)
def database_error(_):
    return jsonify(error={"code": "storage_unavailable", "message": "Хранилище временно недоступно."}), 503


@api.errorhandler(InputValidationError)
def input_error(error):
    return jsonify(error={"code": "invalid_input", "message": str(error), "field": error.field}), 422


@api.errorhandler(PrologInputError)
def prolog_input_error(_):
    return jsonify(error={"code": "invalid_input", "message": "Данные не соответствуют справочникам или контракту Prolog."}), 422


@api.errorhandler(PrologUnavailableError)
def unavailable_error(_):
    return jsonify(error={"code": "prolog_unavailable", "message": "Сервис Prolog временно недоступен."}), 503


@api.errorhandler(PrologExecutionError)
def execution_error(_):
    return jsonify(error={"code": "prolog_error", "message": "Не удалось выполнить логический вывод."}), 503


def json_http_error(error):
    if request.path.startswith("/api/"):
        codes = {400: "invalid_json", 404: "not_found", 405: "method_not_allowed",
                 413: "payload_too_large", 415: "unsupported_media_type"}
        messages = {400: "Некорректный JSON.", 404: "Маршрут не найден.", 405: "Метод не поддерживается.",
                    413: "Слишком большой запрос.", 415: "Требуется Content-Type: application/json."}
        response = error.get_response()
        response.data = current_app.json.dumps({"error": {"code": codes.get(error.code, "http_error"),
                                                          "message": messages.get(error.code, "Ошибка HTTP.")}})
        response.content_type = "application/json"
        return response
    return error
