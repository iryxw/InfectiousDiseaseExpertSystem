"""Application factory and local entry point."""

from flask import Flask

from config import Config
from database import init_app
from web import pages
from api import api, json_http_error
from services.diagnosis import DiagnosisService
from services.prolog import PrologService
from services.records import RecordService
from services.explanation import ExplanationService
from services.semantic_network import SemanticNetworkService
from services.hybrid import HybridDiagnosisService
from werkzeug.exceptions import HTTPException


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config is not None:
        app.config.update(test_config)
    init_app(app)
    app.register_blueprint(pages)
    app.json.ensure_ascii = False
    app.extensions["diagnosis_service"] = DiagnosisService(PrologService(app.config["KNOWLEDGE_DIR"]))
    app.extensions["record_service"] = RecordService(app.extensions["diagnosis_service"])
    app.extensions["hybrid_service"] = HybridDiagnosisService(app.extensions["diagnosis_service"])
    app.extensions["explanation_service"] = ExplanationService(app.extensions["diagnosis_service"].prolog)
    app.extensions["semantic_network_service"] = SemanticNetworkService(
        app.extensions["diagnosis_service"].prolog, app.extensions["record_service"])
    app.register_blueprint(api)
    app.register_error_handler(HTTPException, json_http_error)
    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=False)
