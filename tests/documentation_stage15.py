"""Generate and verify documentation against live route/schema contracts, without product edits."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from urllib.parse import unquote
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs/documentation-stage15"
REFERENCE = ROOT / "docs/reference"
EXAMPLES = ROOT / "docs/examples"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def protected():
    files = [ROOT / n for n in ("AGENTS.md", "Kursovoy_otchet.docx", "app.py", "api.py", "web.py", "config.py", "network_api.py",
                                "requirements.txt", "requirements-lock.txt", "requirements-ui.txt")]
    for folder in ("services", "models", "database", "knowledge", "ontology", "static", "templates", "data", "instance"):
        files += [p for p in (ROOT / folder).rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    files += [p for p in (ROOT / "docs").glob("*.md") if "stage" in p.name and "stage15" not in p.name]
    files.append(ROOT / "docs/domain-model.md")
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(set(files))}


def routes(app):
    return sorted([{"path": r.rule, "methods": sorted(r.methods - {"HEAD", "OPTIONS"}), "endpoint": r.endpoint}
                   for r in app.url_map.iter_rules()], key=lambda row: (row["path"], row["methods"]))


def schema():
    with sqlite3.connect(":memory:") as db:
        db.executescript((ROOT / "database/schema.sql").read_text(encoding="utf-8"))
        tables = {}
        for row in db.execute("SELECT name,sql FROM sqlite_master WHERE type='table' ORDER BY name"):
            name, ddl = row
            tables[name] = {"sql": ddl, "columns": [dict(zip(["cid", "name", "type", "notnull", "default", "pk"], x)) for x in db.execute(f"PRAGMA table_info({name})")],
                            "foreign_keys": [list(x) for x in db.execute(f"PRAGMA foreign_key_list({name})")]}
        return {"schema_version": 1, "tables": tables,
                "triggers": [{"name": r[0], "sql": r[1]} for r in db.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger' ORDER BY name")],
                "indexes": [{"name": r[0], "sql": r[1]} for r in db.execute("SELECT name,sql FROM sqlite_master WHERE type='index' AND sql IS NOT NULL ORDER BY name")]}


def docx_format():
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with ZipFile(ROOT / "Kursovoy_otchet.docx") as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
        paragraphs = root.findall(".//w:body/w:p", ns)
        headings = []
        for p in paragraphs:
            style = p.find("w:pPr/w:pStyle", ns)
            text = "".join(node.text or "" for node in p.findall(".//w:t", ns))
            if style is not None and text:
                headings.append({"style": style.get("{" + ns["w"] + "}val"), "text": text})
        section = root.find(".//w:sectPr", ns)
        attr = lambda name: {k.rsplit("}", 1)[-1]: v for k, v in section.find("w:" + name, ns).attrib.items()}
        return {"source_sha256": sha(ROOT / "Kursovoy_otchet.docx"), "paragraphs": len(paragraphs),
                "page_twips": attr("pgSz"), "margins_twips": attr("pgMar"), "headings": headings,
                "scope": "Formatting/structure sample about automobile diagnostics, variant 12; not methodical requirements for variant 1."}


def generate():
    OUT.mkdir(parents=True, exist_ok=True)
    baseline = OUT / "baseline.json"
    if not baseline.exists():
        save(baseline, protected())
        with ZipFile(OUT / "pre-stage15-documents.zip", "w", ZIP_DEFLATED) as archive:
            for name in ("README.md", "docs/api.md"):
                archive.write(ROOT / name, name)
    from app import create_app
    app = create_app({"TESTING": True, "DATABASE": ":memory:"})
    manifest = routes(app)
    save(REFERENCE / "routes.json", manifest)
    lines = ["# Реестр фактических маршрутов", "", "Сгенерировано из Flask url_map, 11 декабря 2026 года. HEAD/OPTIONS обслуживаются автоматически.", "",
             "| Метод | Путь | Endpoint |", "|---|---|---|"]
    lines += [f"| {', '.join(r['methods'])} | `{r['path']}` | `{r['endpoint']}` |" for r in manifest]
    (REFERENCE / "routes.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    db = schema()
    save(REFERENCE / "database-schema.json", db)
    lines = ["# Фактические поля SQLite", "", "Сгенерировано из database/schema.sql через PRAGMA table_info в памяти. PK — позиция столбца в ключе; NOT NULL — физический флаг PRAGMA.", ""]
    for name, table in db["tables"].items():
        lines += ["## " + name, "", "| Поле | Тип | NOT NULL | PK | DEFAULT |", "|---|---|---:|---:|---|"]
        lines += [f"| `{c['name']}` | {c['type']} | {c['notnull']} | {c['pk']} | {c['default'] if c['default'] is not None else '—'} |" for c in table["columns"]]
        lines += [""]
    (REFERENCE / "database-fields.md").write_text("\n".join(lines), encoding="utf-8")
    er = ["erDiagram", "    patients ||--o{ patient_conditions : contains", "    patients o|--o{ encounters : nullable_current_link",
          "    encounters ||--o{ symptom_observations : contains", "    encounters ||--o{ lab_results : contains",
          "    encounters ||--o| diagnosis_results : completed_result"]
    for name, table in db["tables"].items():
        er.append("    " + name + " {")
        foreign = {row[3] for row in table["foreign_keys"]}
        for column in table["columns"]:
            flags = (["PK"] if column["pk"] else []) + (["FK"] if column["name"] in foreign else [])
            er.append("        " + column["type"].lower() + " " + column["name"] + (" " + ",".join(flags) if flags else ""))
        er.append("    }")
    diagram = ROOT / "docs/diagrams/03-database.mmd"
    diagram.parent.mkdir(parents=True, exist_ok=True)
    diagram.write_text("\n".join(er) + "\n", encoding="utf-8")
    save(OUT / "sample-format.json", docx_format())
    # Copy authentic previous screenshots; retain provenance and original stage badge.
    selections = {"patients": "01-patients-desktop.png", "diagnosis": "02-diagnosis-desktop.png", "history": "03-history-desktop.png",
                  "network": "07-network-desktop.png", "ontology": "08-ontology-desktop.png", "ml": "09-ml-desktop.png",
                  "hybrid": "10-hybrid-desktop.png", "evaluation": "11-evaluation-desktop.png"}
    provenance = []
    target_dir = ROOT / "docs/screenshots/stage15"
    target_dir.mkdir(parents=True, exist_ok=True)
    for label, file in selections.items():
        source = ROOT / "docs/screenshots/stage14" / file
        target = target_dir / (label + ".png")
        shutil.copyfile(source, target)
        provenance.append({"file": target.relative_to(ROOT).as_posix(), "source": source.relative_to(ROOT).as_posix(),
                           "sha256": sha(target), "capture_stage": 14, "purpose": "Unedited illustration for stage15 guides; not a new screenshot."})
    save(target_dir / "provenance.json", provenance)
    requests = {
        "diagnosis-empty": {},
        "diagnosis-basic": {"observations": [{"symptom_id": "cough", "state": "present", "severity": "mild", "duration_hours": 48}, {"symptom_id": "fever", "state": "present"}]},
        "diagnosis-safety": {"observations": [{"symptom_id": "dyspnea", "state": "present", "severity": "severe"}], "context": [{"kind": "history", "id": "serious_beta_lactam_hypersensitivity", "value": "present"}]},
        "diagnosis-conflict": {"observations": [{"symptom_id": "cough", "state": "present"}, {"symptom_id": "cough", "state": "absent"}]},
        "patient-create": {"full_name": "Синтетический Пациент Пример", "age_months": 360, "sex": "unknown", "is_synthetic": True, "conditions": [{"condition_id": "asthma", "state": "present"}], "conditions_completeness": "partial"},
        "patient-patch": {"revision": 1, "age_months": 361},
        "encounter-create": {"observations": [{"symptom_id": "cough", "state": "present", "severity": "mild", "duration_hours": 48}], "context": [{"kind": "age_group", "value": "adult"}]},
        "encounter-patch": {"revision": 1, "observations": [{"symptom_id": "cough", "state": "present", "severity": "moderate", "duration_hours": 72}, {"symptom_id": "fever", "state": "present"}]},
        "encounter-complete": {"revision": 2},
    }
    for name, value in requests.items():
        save(EXAMPLES / "requests" / (name + ".json"), value)
    shutil.copyfile(ROOT / "data/ml/example-case.json", EXAMPLES / "requests/ml-case.json")
    print(f"Generated {len(manifest)} route rules, {len(db['tables'])} tables and {len(requests)+1} requests")


def verify():
    from app import create_app
    app = create_app({"TESTING": True, "DATABASE": ":memory:"})
    # Keep one connection for the complete example session; otherwise each request
    # closes its independent :memory: database and the created UUID disappears.
    with app.app_context():
        return verify_in_context(app)


def verify_in_context(app):
    baseline = json.loads((OUT / "baseline.json").read_text(encoding="utf-8"))
    assert baseline == protected(), "Protected source, models, data or historical reports changed"
    assert routes(app) == json.loads((REFERENCE / "routes.json").read_text(encoding="utf-8"))
    assert schema() == json.loads((REFERENCE / "database-schema.json").read_text(encoding="utf-8"))
    checks = []
    def request(method, url, file=None, expected=200):
        value = json.loads((EXAMPLES / "requests" / (file + ".json")).read_text(encoding="utf-8")) if file else None
        response = app.test_client().open(url, method=method, json=value)
        assert response.status_code == expected, (method, url, response.status_code)
        checks.append({"method": method, "url": url, "status": response.status_code})
        return response.json
    for name in ("diagnosis-empty", "diagnosis-basic", "diagnosis-safety", "diagnosis-conflict"):
        value = request("POST", "/api/diagnose", name)
        save(EXAMPLES / "responses" / (name + ".json"), value)
        save(EXAMPLES / "responses" / (name + "-hybrid.json"), request("POST", "/api/hybrid/diagnose", name))
    patient = request("POST", "/api/patients", "patient-create", 201)
    patient = request("PATCH", "/api/patients/" + patient["id"], "patient-patch")
    encounter = request("POST", "/api/patients/" + patient["id"] + "/encounters", "encounter-create", 201)
    encounter = request("PATCH", "/api/encounters/" + encounter["id"], "encounter-patch")
    encounter = request("POST", "/api/encounters/" + encounter["id"] + "/diagnose", "encounter-complete")
    save(EXAMPLES / "responses/patient.json", patient)
    save(EXAMPLES / "responses/encounter.json", encounter)
    for suffix in ("result", "explanation", "hybrid"):
        save(EXAMPLES / "responses" / ("saved-" + suffix + ".json"), request("GET", "/api/encounters/" + encounter["id"] + "/" + suffix))
    for url in ("/api/network?focus=disease:influenza&depth=1", "/api/network/search?q=cough", "/api/questions"):
        request("POST" if url.endswith("questions") else "GET", url, "diagnosis-basic" if url.endswith("questions") else None)
    from services.ml import MLService
    ml_case = json.loads((EXAMPLES / "requests/ml-case.json").read_text(encoding="utf-8"))
    save(EXAMPLES / "responses/ml-classification.json", MLService.load().classify(ml_case))
    # Cross-check the human API table too, normalizing path parameter names.
    normalize = lambda value: re.sub(r"<[^>]+>|\{[^}]+\}", "{}", value)
    api_text = (ROOT / "docs/api.md").read_text(encoding="utf-8")
    documented = {(m.group(1), normalize(m.group(2))) for m in re.finditer(r"^\| (GET|POST|PATCH|DELETE) \| (/api/[^ ]+) \|", api_text, re.M)}
    expected_api = {(method, normalize(row["path"])) for row in routes(app) if row["path"].startswith("/api/") for method in row["methods"]}
    assert documented == expected_api, (expected_api - documented, documented - expected_api)
    broken, docs = [], []
    for path in [ROOT / "README.md", ROOT / "data/ml/README.md", *sorted((ROOT / "docs").rglob("*.md"))]:
        fenced, text = False, []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("```"):
                fenced = not fenced
            elif not fenced:
                text.append(line)
        assert not fenced, path
        for match in re.finditer(r"!?\[[^\]]*\]\(([^)]+)\)", "\n".join(text)):
            target = match.group(1).strip("<>")
            if re.match(r"https?://|mailto:|#", target):
                continue
            resolved = (path.parent / unquote(target.split("#")[0])).resolve()
            if not resolved.exists() and resolved != OUT / "verification.json":
                broken.append({"file": str(path.relative_to(ROOT)), "target": target})
        docs.append({"file": str(path.relative_to(ROOT)), "sha256": sha(path)})
    diagrams = sorted((ROOT / "docs/diagrams").glob("*.mmd"))
    assert len(diagrams) >= 6
    for path in diagrams:
        assert path.read_text(encoding="utf-8").splitlines()[0] in {"flowchart TD", "flowchart LR", "sequenceDiagram", "erDiagram", "classDiagram"}
    er = (ROOT / "docs/diagrams/03-database.mmd").read_text(encoding="utf-8")
    for table, definition in schema()["tables"].items():
        block = re.search(r"^    " + table + r" \{\n(.*?)^    \}", er, re.M | re.S).group(1)
        columns = [line.split()[1] for line in block.splitlines() if line.strip()]
        assert columns == [c["name"] for c in definition["columns"]]
    from PIL import Image
    for entry in json.loads((ROOT / "docs/screenshots/stage15/provenance.json").read_text(encoding="utf-8")):
        assert sha(ROOT / entry["file"]) == sha(ROOT / entry["source"]) == entry["sha256"]
        with Image.open(ROOT / entry["file"]) as image:
            image.verify()
    save(OUT / "verification.json", {"date": "2026-12-11", "route_rules": len(routes(app)), "schema_tables": len(schema()["tables"]),
        "api_method_path_contracts": len(expected_api), "api_example_checks": checks, "protected_unchanged": baseline == protected(), "documents": docs,
        "mermaid_files": [str(p.relative_to(ROOT)) for p in diagrams], "broken_local_links": broken,
        "screen_provenance_verified": True, "formal_methodical_compliance": "unconfirmed_no_official_methodical_instructions_provided",
        "scope": "Live route/schema parity, actual isolated synthetic API examples, links, fences and unedited screenshot provenance. Mermaid rendering not performed."})
    assert not broken, broken
    print(f"Verified {len(checks)} API examples; {len(docs)} Markdown documents; {len(diagrams)} diagrams; no source changes or broken links")


def regression():
    OUT.mkdir(parents=True, exist_ok=True)
    commands = {"pytest": [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--basetemp", ".tmp/pytest-stage15",
                           "--junitxml", str(OUT / "pytest.xml")],
                "plunit": ["swipl", "-q", "-s", "tests/api_bridge.pl", "-g",
                           "consult('tests/inference.pl'),consult('tests/knowledge_base.pl'),consult('tests/environment.pl'),run_tests", "-t", "halt"]}
    results = {}
    for name, command in commands.items():
        value = subprocess.run(command, cwd=ROOT, capture_output=True, encoding="utf-8", timeout=300)
        (OUT / (name + ".log")).write_text(value.stdout + value.stderr, encoding="utf-8")
        results[name] = {"exit_code": value.returncode, "log": name + ".log"}
        print(name, value.returncode, flush=True)
    save(OUT / "regression.json", results)
    assert all(value["exit_code"] == 0 for value in results.values())
    assert protected() == json.loads((OUT / "baseline.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--regression", action="store_true")
    args = parser.parse_args()
    if args.generate:
        generate()
    elif args.regression:
        regression()
    else:
        verify()
