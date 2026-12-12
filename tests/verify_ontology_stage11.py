"""Persist actual OWL/HermiT/environment evidence; no external connections."""
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import owlready2 as ow
from services.ontology import OntologyService, OWL_PATH, export_payload
from offline_guard import install


def main():
    install()
    report = {"python": platform.python_version(), "owlready2": ow.VERSION,
              "owl_sha256": hashlib.sha256(OWL_PATH.read_bytes()).hexdigest(),
              "protected_sha256": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                                   for name in ("AGENTS.md", "Kursovoy_otchet.docx")},
              "reasoners": [], "python_external_network_blocked": True}
    service = OntologyService()
    try:
        report["statistics"] = service.statistics()
        report["examples"] = {"search_influenza": service.entities(query="disease:influenza"),
                              "property": service.entities("object_property", "causedBy"),
                              "classes": service.entities("class")}
        report["external_imports"] = len(service.ontology.imported_ontologies)
    finally:
        service.close()
    payload = export_payload()
    report["export"] = {"network_nodes": len(payload["network"]["nodes"]),
                        "network_assertions": len(payload["network"]["edges"]),
                        "stages": len(payload["stages"]), "incubation": len(payload["incubation"])}
    java_paths = ["java", str(Path(os.environ["LOCALAPPDATA"]) / "Programs/Protege-5.6.9/jre/bin/java.exe")]
    original = ow.JAVA_EXE
    try:
        for java in java_paths:
            ow.JAVA_EXE = java
            service = OntologyService()
            try:
                version = subprocess.run([java, "-version"], capture_output=True, text=True, timeout=15)
                report["reasoners"].append({"java": java, "version": version.stderr.strip(),
                                            "engine": "Owlready2 bundled HermiT", "result": service.reason()})
            finally:
                service.close()
    finally:
        ow.JAVA_EXE = original
    target = ROOT / "docs/screenshots/stage11/ontology-verification.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"statistics": report["statistics"], "reasoners": report["reasoners"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
