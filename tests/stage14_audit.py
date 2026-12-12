"""Final audit controller. Evidence stays in stage14; old artifacts are read-only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/screenshots/stage14"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def snapshot():
    paths = [ROOT / "AGENTS.md", ROOT / "Kursovoy_otchet.docx", *sorted((ROOT / "knowledge").glob("*.pl")),
             *sorted((ROOT / "data/ml").rglob("model.joblib")), ROOT / "data/ml/synthetic-cases.jsonl",
             ROOT / "ontology/infectious-diseases.owl"]
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}


def run_phase(phase, commands):
    target = OUT / phase
    target.mkdir(parents=True, exist_ok=True)
    before = snapshot()
    (ROOT / ".tmp").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="stage14-guard-", dir=ROOT / ".tmp") as work:
        guard = Path(work)
        (guard / "sitecustomize.py").write_text("from offline_guard import install\ninstall()\n", encoding="utf-8")
        env = os.environ.copy()
        env.update(PYTHONIOENCODING="utf-8", PIP_DISABLE_PIP_VERSION_CHECK="1", MPLBACKEND="Agg",
                   OFFLINE_AUDIT_EVENTS=str(target / "python-network.jsonl"),
                   PYTHONPATH=os.pathsep.join([str(guard), str(ROOT / "tests"), str(ROOT), env.get("PYTHONPATH", "")]))
        results = {}
        for name, command in commands.items():
            print(f"Starting {phase}/{name}", flush=True)
            result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, timeout=600)
            output = result.stdout.decode("utf-8", errors="replace") + result.stderr.decode("utf-8", errors="replace")
            (target / f"{name}.log").write_text(output, encoding="utf-8")
            results[name] = {"exit_code": result.returncode, "log": f"{name}.log", "command": command}
            print(f"{name}: {result.returncode}", flush=True)
            if result.returncode:
                print(output[-4000:], flush=True)
    after = snapshot()
    summary = {"steps": results, "protected_before": before, "protected_after": after,
               "protected_unchanged": before == after,
               "scope": "Inherited Python audit hook (including Python children); local resources. Not an OS firewall."}
    (target / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    assert before == after
    return all(r["exit_code"] == 0 for r in results.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", default="final")
    parser.add_argument("--browser", action="store_true", help="Include full Chrome/offline UI acceptance")
    parser.add_argument("--worker", choices=["components", "performance", "documents"])
    args = parser.parse_args()
    if args.worker:
        from stage14_checks import components, performance, documents
        {"components": components, "performance": performance, "documents": documents}[args.worker]()
    else:
        commands = {
            "pytest": [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--basetemp",
                       f".tmp/pytest-stage14-{args.phase}", "--junitxml", str(OUT / args.phase / "pytest.xml")],
            "plunit": ["swipl", "-q", "-s", "tests/api_bridge.pl", "-g",
                       "consult('tests/inference.pl'),consult('tests/knowledge_base.pl'),consult('tests/environment.pl'),run_tests", "-t", "halt"],
        }
        if args.phase != "initial":
            commands.update({name: [sys.executable, str(Path(__file__)), "--worker", name]
                             for name in ("components", "performance", "documents")})
        if args.browser:
            commands["chrome"] = [sys.executable, "tests/ui_stage14.py"]
        sys.exit(0 if run_phase(args.phase, commands) else 1)
