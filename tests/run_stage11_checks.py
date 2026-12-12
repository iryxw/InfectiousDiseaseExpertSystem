"""Save unmodified stdout/stderr and actual exit codes of Python/PL-Unit checks."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/screenshots/stage11"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    commands = {
        "pytest": [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                   "--basetemp", ".tmp/pytest-stage11-recorded"],
        "plunit": ["swipl", "-q", "-s", "tests/api_bridge.pl", "-g",
                   "consult('tests/inference.pl'),consult('tests/knowledge_base.pl'),consult('tests/environment.pl'),run_tests",
                   "-t", "halt"],
    }
    results = {}
    for name, command in commands.items():
        result = subprocess.run(command, cwd=ROOT, capture_output=True, encoding="utf-8", timeout=240)
        (OUT / f"{name}.log").write_text(result.stdout + result.stderr, encoding="utf-8")
        results[name] = {"exit_code": result.returncode, "command": command, "log": f"{name}.log"}
        print(name, result.returncode, flush=True)
    (OUT / "test-results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    sys.exit(0 if all(r["exit_code"] == 0 for r in results.values()) else 1)
