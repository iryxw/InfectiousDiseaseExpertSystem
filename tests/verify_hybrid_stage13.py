"""Persist actual test results and verify that KB, frozen models and protected files are unchanged."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs/hybrid-stage13-results"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    from offline_guard import install
    install()
    from services.ml_data import digest_file
    from services.ontology import fingerprint
    old = json.loads((ROOT / "docs/offline-audit/summary.json").read_text(encoding="utf-8"))["protected_after"]
    protected = {name: digest_file(ROOT / name) for name in ("AGENTS.md", "Kursovoy_otchet.docx")}
    model_dir = ROOT / "data/ml/artifacts"
    model_unchanged = all(digest_file(path / "model.joblib") == json.loads((path / "model-manifest.json").read_text(encoding="utf-8"))["sha256"]
                          for path in (model_dir, model_dir / "random_forest", model_dir / "logistic_regression"))
    report = {"protected_sha256": protected, "protected_unchanged": protected == old,
              "knowledge_sha256": fingerprint(), "knowledge_unchanged": fingerprint() == "741183710af99406afc7f947d80c185953e5b75b16faab8d5ca4ed903ab2c370",
              "models_unchanged_since_stage12": model_unchanged, "python_parent_external_network_blocked": True, "tests": {}}
    commands = {
        "pytest": [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--basetemp", ".tmp/pytest-stage13-final"],
        "plunit": ["swipl", "-q", "-s", "tests/api_bridge.pl", "-g",
                   "consult('tests/inference.pl'),consult('tests/knowledge_base.pl'),consult('tests/environment.pl'),run_tests", "-t", "halt"],
    }
    for name, command in commands.items():
        result = subprocess.run(command, cwd=ROOT, capture_output=True, encoding="utf-8", timeout=300)
        (OUT / f"{name}.log").write_text(result.stdout + result.stderr, encoding="utf-8")
        report["tests"][name] = {"exit_code": result.returncode, "log": f"{name}.log"}
        print(name, result.returncode, flush=True)
    (OUT / "test-results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    assert report["protected_unchanged"] and report["knowledge_unchanged"] and report["models_unchanged_since_stage12"]
    sys.exit(0 if all(value["exit_code"] == 0 for value in report["tests"].values()) else 1)
