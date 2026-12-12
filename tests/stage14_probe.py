"""Pre-fix fault probes; never touches the user's database or model artifacts."""
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import create_app
import web


if __name__ == "__main__":
    out = ROOT / "docs/screenshots/stage14/initial"
    out.mkdir(parents=True, exist_ok=True)
    report = {}
    with tempfile.TemporaryDirectory(dir=ROOT / ".tmp", prefix="stage14-probe-") as temp:
        temp = Path(temp)
        parent = temp / "not-a-directory"
        parent.write_text("synthetic fixture", encoding="utf-8")
        app = create_app({"TESTING": True, "DATABASE": parent / "data.sqlite3"})
        try:
            response = app.test_client().get("/api/patients")
            report["database_parent_is_file"] = {"status": response.status_code}
        except Exception as error:
            report["database_parent_is_file"] = {"unhandled_exception_type": type(error).__name__}
        app = create_app({"TESTING": True, "DATABASE": ":memory:"})
        response = app.test_client().get("/api/patients", headers={"Host": "untrusted.invalid"})
        report["untrusted_host"] = {"status": response.status_code}
        original_root = web.ROOT
        try:
            folder = temp / "data/ml/artifacts"
            folder.mkdir(parents=True)
            incomplete = {"dataset_sha256": "fixture", "knowledge_sha256": "fixture"}
            (folder / "report.json").write_text(json.dumps(incomplete), encoding="utf-8")
            (folder.parent / "manifest.json").write_text(json.dumps(incomplete), encoding="utf-8")
            web.ROOT = temp
            try:
                response = app.test_client().get("/ml")
                report["incomplete_ml_report"] = {"status": response.status_code}
            except Exception as error:
                report["incomplete_ml_report"] = {"unhandled_exception_type": type(error).__name__}
        finally:
            web.ROOT = original_root
    (out / "fault-probes.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
