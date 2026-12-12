"""Offline component checks, measured performance and documentation/artifact inventory."""
from collections import Counter
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/screenshots/stage14"


def write(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def lock_versions(path):
    # Windows-generated lock files may begin with a UTF-8 BOM.
    return dict(line.strip().split("==", 1) for line in Path(path).read_text(encoding="utf-8-sig").splitlines()
                if "==" in line and not line.startswith("#"))


def components():
    assert os.environ.get("OFFLINE_AUDIT_GUARD_ACTIVE") == "1"
    controls = []
    for name, action in [("external_tcp", lambda: socket.create_connection(("198.51.100.1", 80), timeout=1)),
                         ("external_dns", lambda: socket.getaddrinfo("stage14.example.invalid", 443))]:
        try:
            action()
        except PermissionError:
            controls.append(name)
        else:
            raise AssertionError("Network guard failed")
    from app import create_app
    from services.ontology import OntologyService, fingerprint
    from services.ml import MLService, load_dataset, metrics
    from services.semantic_network import SemanticNetworkService
    from services.prolog import PrologService
    import owlready2 as ow
    packages = ["Flask", "Werkzeug", "pyswip", "owlready2", "networkx", "scikit-learn", "matplotlib", "pytest", "playwright"]
    report = {"python": sys.version, "platform": platform.platform(), "packages": {p: importlib.metadata.version(p) for p in packages},
              "network_negative_controls_blocked": controls, "knowledge_sha256": fingerprint()}
    differences = []
    for package, version in lock_versions(ROOT / "requirements-lock.txt").items():
        installed = importlib.metadata.version(package)
        if installed != version:
            differences.append({"package": package, "locked": version, "installed": installed})
    report["lock_differences"] = differences
    prolog = PrologService(ROOT / "knowledge")
    assert prolog.check_connection()
    report["prolog_statistics"] = prolog.request("ui_reference")["statistics"]
    graph_service = SemanticNetworkService(prolog, None)
    graph = graph_service.build_graph()
    report["semantic_network"] = graph_service.statistics(graph)
    assert report["semantic_network"]["nodes"] == 114 and report["semantic_network"]["edges"] == 194
    java_paths = ["java", str(Path(os.environ["LOCALAPPDATA"]) / "Programs/Protege-5.6.9/jre/bin/java.exe")]
    report["ontology_reasoners"] = []
    original_java = ow.JAVA_EXE
    try:
        for java in java_paths:
            reader = OntologyService()
            try:
                start = time.perf_counter()
                ow.JAVA_EXE = java
                result = reader.reason()
                elapsed = (time.perf_counter() - start) * 1000
                version = subprocess.run([java, "-version"], capture_output=True, text=True, timeout=15)
                report["ontology_reasoners"].append({"java": java, "version": version.stderr.strip(),
                    "reasoner": "HermiT bundled with Owlready2", "result": result, "elapsed_ms": elapsed,
                    "ontology": reader.statistics(), "external_imports": len(reader.ontology.imported_ontologies)})
                assert result == {"consistent": True, "unsatisfiable_classes": []}
            finally:
                reader.close()
    finally:
        ow.JAVA_EXE = original_java
    catalog, rows, _ = load_dataset()
    old = json.loads((ROOT / "data/ml/artifacts/report.json").read_text(encoding="utf-8"))
    ids = set(old["split"]["test"]["sample_ids"])
    test = [r for r in rows if r["sample_id"] in ids]
    model = MLService.load()
    predictions = [model.classify(r["case"])["class_id"] for r in test]
    current_metrics = metrics([r["target"] for r in test], predictions, list(catalog["diseases"]))
    assert current_metrics == old["comparison"][old["selected_model"]]["test"]
    report["frozen_ml"] = {"test_rows": len(test), "model": old["selected_model"],
                           "accuracy": current_metrics["accuracy"], "f1_macro": current_metrics["f1_macro"],
                           "metrics_reproduced": True, "model_sha256": digest(ROOT / "data/ml/artifacts/model.joblib")}
    report["existing_sqlite_readonly"] = []
    for path in sorted((ROOT / "instance").glob("*.sqlite3")):
        before = digest(path)
        with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
            db.execute("PRAGMA query_only=ON")
            integrity = [r[0] for r in db.execute("PRAGMA integrity_check")]
            foreign = db.execute("PRAGMA foreign_key_check").fetchall()
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            counts = {table: db.execute("SELECT count(*) FROM " + table).fetchone()[0]
                      for table in ("patients", "encounters", "diagnosis_results") if table in tables}
            nonsynthetic = db.execute("SELECT count(*) FROM patients WHERE is_synthetic!=1").fetchone()[0] if "patients" in tables else 0
            invalid_snapshots = 0
            if "encounters" in tables:
                invalid_snapshots = sum(json.loads(r[0]).get("is_synthetic") is not True
                                        for r in db.execute("SELECT patient_snapshot_json FROM encounters"))
        assert before == digest(path) and integrity == ["ok"] and not foreign and not nonsynthetic and not invalid_snapshots
        report["existing_sqlite_readonly"].append({"file": path.relative_to(ROOT).as_posix(), "counts": counts,
                "integrity_check": integrity, "foreign_key_violations": len(foreign), "non_synthetic_flags": nonsynthetic,
                "invalid_synthetic_snapshot_flags": invalid_snapshots, "file_unchanged": True})
    with tempfile.TemporaryDirectory(prefix="stage14-components-", dir=ROOT / ".tmp") as work:
        app = create_app({"TESTING": True, "DATABASE": Path(work) / "synthetic.sqlite3"})
        client = app.test_client()
        data = {"observations": [{"symptom_id": "dyspnea", "state": "present", "severity": "severe"}],
                "context": [{"kind": "history", "id": "serious_beta_lactam_hypersensitivity", "value": "present"}]}
        direct = client.post("/api/diagnose", json=data).json
        hybrid = client.post("/api/hybrid/diagnose", json=data).json
        assert direct == hybrid["engines"]["prolog"]["result"]
        assert direct["safety"] == hybrid["safety"] and direct["safety"]["priority"] == "emergency_assessment"
        report["hybrid"] = {"prolog_unchanged": True, "safety_unchanged": True, "comparison": hybrid["comparison"]["status"]}
    report["swipl"] = subprocess.run(["swipl", "--version"], capture_output=True, text=True, timeout=15).stdout.strip()
    check = subprocess.run([sys.executable, "-m", "pip", "check"], capture_output=True, text=True, timeout=60)
    report["pip_check"] = {"exit_code": check.returncode, "output": check.stdout.strip()}
    write("components.json", report)
    assert not differences and check.returncode == 0
    print("Component checks passed")


def measured(call, repeats=20):
    first = time.perf_counter_ns()
    call()
    first = (time.perf_counter_ns() - first) / 1e6
    times = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        call()
        times.append((time.perf_counter_ns() - start) / 1e6)
    ordered = sorted(times)
    return {"repeats": repeats, "first_measured_ms": first, "min_ms": min(times),
            "median_ms": (ordered[9] + ordered[10]) / 2, "p95_nearest_rank_ms": ordered[18],
            "max_ms": max(times), "raw_ms": times}


def performance():
    from app import create_app
    from database import get_db
    from services.ml import MLService
    report = {"python": platform.python_version(), "platform": platform.platform(), "processor": platform.processor(),
              "logical_cpu_count": os.cpu_count(), "clock": "time.perf_counter_ns", "repeats": 20,
              "scope": "Flask test_client in-process response latency including serialization; no TCP/browser rendering. Imports/setup excluded; no reboot or cold OS cache. Not a load SLA.", "operations": {}}
    with tempfile.TemporaryDirectory(prefix="stage14-perf-", dir=ROOT / ".tmp") as work:
        app = create_app({"TESTING": True, "DATABASE": Path(work) / "synthetic.sqlite3"})
        client = app.test_client()
        data = {"observations": [{"symptom_id": "cough", "state": "present", "severity": "moderate", "duration_hours": 48},
                                 {"symptom_id": "fever", "state": "present"},
                                 {"symptom_id": "dyspnea", "state": "present", "severity": "severe"}]}
        patient = client.post("/api/patients", json={"full_name": "Синтетический Аудит Производительность", "is_synthetic": True}).json
        draft = client.post("/api/patients/" + patient["id"] + "/encounters", json=data).json
        completed = client.post("/api/encounters/" + draft["id"] + "/diagnose", json={"revision": draft["revision"]})
        assert completed.status_code == 200
        eid = draft["id"]
        def request(path, body=None):
            response = client.get(path) if body is None else client.post(path, json=body)
            assert response.status_code in {200, 201}
            return response
        operations = {
            "flask_patients_page": lambda: request("/patients"),
            "sqlite_patient_read": lambda: request("/api/patients/" + patient["id"]),
            "sqlite_history": lambda: request("/api/encounters"),
            "prolog_diagnose": lambda: request("/api/diagnose", data),
            "explanation_saved": lambda: request("/api/encounters/" + eid + "/explanation"),
            "semantic_network_full": lambda: request("/api/network"),
            "ontology_search_page": lambda: request("/ontology?q=disease:influenza"),
            "ml_results_page": lambda: request("/ml"),
            "hybrid_diagnose": lambda: request("/api/hybrid/diagnose", data),
        }
        for name, call in operations.items():
            report["operations"][name] = measured(call)
        model = MLService.load()
        case = {"is_synthetic": True, "symptoms": {"cough": {"state": "present", "severity": "moderate", "duration_hours": 48}}}
        report["operations"]["ml_load_trusted_artifact"] = measured(MLService.load)
        report["operations"]["ml_classify_loaded"] = measured(lambda: model.classify(case))
        with app.app_context():
            report["sqlite_integrity_after"] = get_db().execute("PRAGMA integrity_check").fetchone()[0]
            assert not get_db().execute("PRAGMA foreign_key_check").fetchall()
    write("performance.json", report)
    print(json.dumps({key: round(value["median_ms"], 3) for key, value in report["operations"].items()}, indent=2))


def documents():
    from PIL import Image
    docs = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]
    broken, diagrams, inventory, external = [], [], [], 0
    for path in docs:
        lines, text, block, language = [], [], [], None
        source = path.read_text(encoding="utf-8")
        for line in source.splitlines():
            if line.startswith("```"):
                if language is None:
                    language = line[3:].strip()
                    block = []
                else:
                    if language == "mermaid":
                        diagrams.append({"file": path.relative_to(ROOT).as_posix(), "source": "\n".join(block)})
                    language = None
                continue
            if language is None:
                text.append(line)
            else:
                block.append(line)
        for match in re.finditer(r"!?\[[^\]]*\]\(([^)]+)\)", "\n".join(text)):
            link = match.group(1).strip("<>")
            if re.match(r"https?://|mailto:|#", link):
                external += int(link.startswith("http"))
                continue
            target = (path.parent / unquote(link.split("#")[0])).resolve()
            if not target.exists():
                broken.append({"document": path.relative_to(ROOT).as_posix(), "target": link})
        inventory.append({"file": path.relative_to(ROOT).as_posix(), "sha256": digest(path),
                          "bytes": path.stat().st_size, "unclosed_code_fence": language is not None})
    images, bad_images = [], []
    for path in [*sorted((ROOT / "docs/screenshots").rglob("*.png")), *sorted((ROOT / "static/ml").glob("*.png"))]:
        try:
            with Image.open(path) as image:
                image.verify()
            with Image.open(path) as image:
                images.append({"file": path.relative_to(ROOT).as_posix(), "width": image.width, "height": image.height})
        except Exception as error:
            bad_images.append({"file": path.relative_to(ROOT).as_posix(), "error_type": type(error).__name__})
    from services.ml_data import digest_file
    report = {"documents": inventory, "broken_local_links": broken, "external_links_not_revalidated": external,
              "mermaid_blocks": diagrams, "screenshots_and_charts": images, "invalid_images": bad_images,
              "diagram_scope": "Mermaid source inventory and manual consistency review. No Mermaid renderer added; live SVG network and explanation graph exercised in Chrome."}
    write("documentation.json", report)
    assert not broken and not bad_images and not any(row["unclosed_code_fence"] for row in inventory)
    print(f"Documents {len(inventory)}, PNG files {len(images)}, Mermaid blocks {len(diagrams)}, broken links {len(broken)}")
