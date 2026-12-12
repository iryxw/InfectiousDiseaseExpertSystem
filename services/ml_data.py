"""Synthetic-only stage 12 dataset. Sampling assumptions are not medical facts."""
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data/ml"
SEED = 1201
ASSUMPTIONS = {
    "families_per_class": 20, "variants_per_family": 5,
    "profile_presence": 0.65, "background_presence": 0.18,
    "mixed_family_fraction": 0.25, "variant_flip": 0.15,
    "symptom_unknown": 0.30, "severity_unknown": 0.20, "duration_unknown": 0.25,
    "duration_log_hours_mean": 4.0, "duration_log_hours_sd": 0.8,
    "lab_unknown": 0.75, "lab_relevant_positive": 0.60, "lab_other_positive": 0.12,
    "condition_unknown": 0.25, "condition_presence": 0.15,
}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def make_catalog(payload):
    nodes = payload["network"]["nodes"]
    result = {"diseases": {}, "symptoms": {}, "conditions": {}, "labs": {}}
    for row in nodes:
        target = {"disease": "diseases", "symptom": "symptoms", "chronic_condition": "conditions"}.get(row["type"])
        if target:
            result[target][row["local_id"]] = row["label"]
        if row["type"] == "lab_test":
            for analyte in row["attributes"]["analytes"]:
                if analyte["result_kind"] == "qualitative":
                    key = row["local_id"] + ":" + analyte["id"]
                    result["labs"][key] = row["label"] + " / " + analyte["id"]
    return {key: dict(sorted(value.items())) for key, value in result.items()}


def generate_dataset(payload, seed=SEED, families=20, variants=5):
    if type(seed) is not int or type(families) is not int or type(variants) is not int or families < 5 or variants < 1:
        raise ValueError("Invalid synthetic generator parameters")
    catalog = make_catalog(payload)
    classes = list(catalog["diseases"])
    if len(classes) != 15:
        raise ValueError("Expected the existing 15 disease classes")
    profiles = {d: set() for d in classes}
    tests = {d: set() for d in classes}
    relevant_assertions = []
    for edge in payload["network"]["edges"]:
        if edge["status"] != "verified":
            continue
        if edge["relation"] == "has_symptom":
            profiles[edge["source_id"]].add(edge["target_id"])
            relevant_assertions.append(edge)
        if edge["relation"] == "investigated_by" and edge["attributes"]["role"] == "etiologic":
            key = edge["target_id"] + ":" + edge["attributes"]["analyte_id"]
            if key in catalog["labs"]:
                tests[edge["source_id"]].add(key)
                relevant_assertions.append(edge)
    rng = np.random.default_rng(seed)
    rows = []
    a = ASSUMPTIONS
    for disease in classes:
        for family in range(families):
            profile = set(profiles[disease])
            if rng.random() < a["mixed_family_fraction"]:
                other = str(rng.choice([d for d in classes if d != disease]))
                profile |= profiles[other]
            prototype = {s: bool(rng.random() < (a["profile_presence"] if s in profile else a["background_presence"]))
                         for s in catalog["symptoms"]}
            for variant in range(variants):
                case = {"is_synthetic": True, "symptoms": {}, "labs": {}, "conditions": {}}
                for symptom, base in prototype.items():
                    present = base != bool(rng.random() < a["variant_flip"])
                    state = "unknown" if rng.random() < a["symptom_unknown"] else ("present" if present else "absent")
                    severity = "unknown"
                    duration = None
                    if state == "present":
                        if rng.random() >= a["severity_unknown"]:
                            severity = str(rng.choice(["mild", "moderate", "severe"]))
                        if rng.random() >= a["duration_unknown"]:
                            duration = round(float(min(8760, rng.lognormal(a["duration_log_hours_mean"], a["duration_log_hours_sd"]))), 2)
                    case["symptoms"][symptom] = {"state": state, "severity": severity, "duration_hours": duration}
                for lab in catalog["labs"]:
                    probability = a["lab_relevant_positive"] if lab in tests[disease] else a["lab_other_positive"]
                    case["labs"][lab] = "unknown" if rng.random() < a["lab_unknown"] else ("positive" if rng.random() < probability else "negative")
                for condition in catalog["conditions"]:
                    case["conditions"][condition] = "unknown" if rng.random() < a["condition_unknown"] else ("present" if rng.random() < a["condition_presence"] else "absent")
                rows.append({"sample_id": f"synthetic_{disease}_{family:02d}_{variant:02d}",
                             "family_id": f"family_{disease}_{family:02d}", "target": disease, "case": case})
    rng.shuffle(rows)
    return catalog, rows, relevant_assertions


def write_dataset(directory=DATA_DIR):
    # Import only during explicit generation; prediction never initializes Prolog.
    from services.ontology import export_payload, fingerprint
    payload = export_payload()
    catalog, rows, assertions = generate_dataset(payload)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    dataset = directory / "synthetic-cases.jsonl"
    dataset.write_text("\n".join(canonical(row) for row in rows) + "\n", encoding="utf-8")
    (directory / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest = {
        "dataset_id": "stage12-synthetic-v1", "schema_version": 1, "is_synthetic": True,
        "seed": SEED, "rows": len(rows), "classes": 15, "knowledge_sha256": fingerprint(),
        "dataset_sha256": digest_file(dataset), "catalog_sha256": digest_file(directory / "catalog.json"),
        "assumptions": ASSUMPTIONS, "source_assertions": assertions,
        "origin": "Generated solely from Prolog reference IDs and verified symptom/lab relations, plus explicitly artificial sampling assumptions. No patient records or SQLite access.",
        "limitations": ["All numerical sampling parameters are author-defined simulation settings, not prevalence, sensitivity or clinical frequency.",
                        "Unlisted symptoms may occur in synthetic cases; the source catalog is incomplete.",
                        "Target is the intended generator class, not an independently established diagnosis.",
                        "Severity, duration and chronic conditions are sampled independently of disease; no clinical distributions are asserted.",
                        "Only qualitative analytes are used. ALT/bilirubin and laboratory reference ranges are excluded.",
                        "No co-infection or out-of-catalog target. No external or clinical validation.",
                        "Random masking and lab measurement availability use the same rates for all classes. Structural absence of severity/duration depends on symptom state."]}
    (directory / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest
