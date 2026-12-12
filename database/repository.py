"""Parameterized storage operations. Caller owns each transaction."""

import json


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def patient_row(row):
    result = dict(row)
    result["is_synthetic"] = bool(result["is_synthetic"])
    return result


class Repository:
    def __init__(self, connection):
        self.db = connection

    def patient(self, patient_id):
        row = self.db.execute("SELECT * FROM patients WHERE id=?", (patient_id,)).fetchone()
        if row is None:
            return None
        result = patient_row(row)
        result["conditions"] = [dict(r) for r in self.db.execute(
            "SELECT condition_id,state FROM patient_conditions WHERE patient_id=? ORDER BY condition_id", (patient_id,))]
        return result

    def patients(self, query, limit, offset):
        where = "WHERE instr(casefold(full_name),casefold(?))>0 OR instr(casefold(id),casefold(?))>0"
        params = (query, query)
        total = self.db.execute("SELECT count(*) FROM patients " + where, params).fetchone()[0]
        rows = self.db.execute("SELECT * FROM patients " + where + " ORDER BY full_name,id LIMIT ? OFFSET ?",
                               (*params, limit, offset)).fetchall()
        return {"items": [patient_row(r) for r in rows], "total": total, "limit": limit, "offset": offset}

    def create_patient(self, patient_id, value, now):
        self.db.execute("""INSERT INTO patients
            (id,full_name,age_months,sex,is_synthetic,conditions_completeness,revision,created_at,updated_at)
            VALUES (?,?,?,?,?,?,1,?,?)""", (patient_id, value["full_name"], value["age_months"], value["sex"],
            1, value["conditions_completeness"], now, now))
        self.replace_conditions(patient_id, value["conditions"])

    def replace_conditions(self, patient_id, conditions):
        self.db.execute("DELETE FROM patient_conditions WHERE patient_id=?", (patient_id,))
        self.db.executemany("INSERT INTO patient_conditions(patient_id,condition_id,state) VALUES (?,?,?)",
                            [(patient_id, c["condition_id"], c["state"]) for c in conditions])

    def update_patient(self, patient_id, revision, value, now):
        updated = self.db.execute("""UPDATE patients SET full_name=?,age_months=?,sex=?,
            conditions_completeness=?,revision=revision+1,updated_at=? WHERE id=? AND revision=?""",
            (value["full_name"], value["age_months"], value["sex"], value["conditions_completeness"], now, patient_id, revision))
        if updated.rowcount != 1:
            return False
        self.replace_conditions(patient_id, value["conditions"])
        return True

    def delete_patient(self, patient_id):
        self.db.execute("DELETE FROM encounters WHERE patient_id=? AND status='draft'", (patient_id,))
        self.db.execute("DELETE FROM patients WHERE id=?", (patient_id,))

    def create_encounter(self, encounter_id, patient, observed_at, value, now):
        self.db.execute("""INSERT INTO encounters(id,patient_id,status,observed_at,patient_snapshot_json,
            context_json,asked_json,revision,created_at,updated_at) VALUES (?,?,'draft',?,?,?,?,1,?,?)""",
            (encounter_id, patient["id"], observed_at, encode(patient), encode(value["context"]), encode(value["asked"]), now, now))
        self.replace_inputs(encounter_id, value)

    def replace_inputs(self, encounter_id, value):
        self.db.execute("DELETE FROM symptom_observations WHERE encounter_id=?", (encounter_id,))
        self.db.execute("DELETE FROM lab_results WHERE encounter_id=?", (encounter_id,))
        self.db.executemany("""INSERT INTO symptom_observations
            (encounter_id,position,symptom_id,state,severity,duration_json) VALUES (?,?,?,?,?,?)""",
            [(encounter_id, i, o["symptom_id"], o["state"], o["severity"], encode(o["duration_hours"]))
             for i, o in enumerate(value["observations"])])
        self.db.executemany("""INSERT INTO lab_results
            (encounter_id,position,test_id,analyte_id,specimen,workflow,value_json,quality,timing_json)
            VALUES (?,?,?,?,?,?,?,?,?)""",
            [(encounter_id, i, r["test_id"], r["analyte_id"], r["specimen"], r["workflow"], encode(r["value"]), r["quality"], encode(r["timing"]))
             for i, r in enumerate(value["labs"])])

    def encounter(self, encounter_id):
        row = self.db.execute("SELECT * FROM encounters WHERE id=?", (encounter_id,)).fetchone()
        if row is None:
            return None
        result = dict(row)
        result["patient_snapshot"] = json.loads(result.pop("patient_snapshot_json"))
        result["context"] = json.loads(result.pop("context_json"))
        result["asked"] = json.loads(result.pop("asked_json"))
        result["observations"] = []
        for r in self.db.execute("SELECT * FROM symptom_observations WHERE encounter_id=? ORDER BY position", (encounter_id,)):
            result["observations"].append({"symptom_id": r["symptom_id"], "state": r["state"],
                "severity": r["severity"], "duration_hours": json.loads(r["duration_json"])})
        result["labs"] = []
        for r in self.db.execute("SELECT * FROM lab_results WHERE encounter_id=? ORDER BY position", (encounter_id,)):
            result["labs"].append({"test_id": r["test_id"], "analyte_id": r["analyte_id"], "specimen": r["specimen"],
                "workflow": r["workflow"], "value": json.loads(r["value_json"]), "quality": r["quality"], "timing": json.loads(r["timing_json"])})
        row = self.db.execute("SELECT * FROM diagnosis_results WHERE encounter_id=?", (encounter_id,)).fetchone()
        result["diagnosis"] = None
        if row:
            saved = dict(row)
            saved["input_snapshot"] = json.loads(saved.pop("input_snapshot_json"))
            saved["result"] = json.loads(saved.pop("result_json"))
            result["diagnosis"] = saved
        return result

    def update_encounter(self, encounter_id, revision, observed_at, value, now):
        updated = self.db.execute("""UPDATE encounters SET observed_at=?,context_json=?,asked_json=?,
            revision=revision+1,updated_at=? WHERE id=? AND revision=? AND status='draft'""",
            (observed_at, encode(value["context"]), encode(value["asked"]), now, encounter_id, revision))
        if updated.rowcount != 1:
            return False
        self.replace_inputs(encounter_id, value)
        return True

    def complete(self, encounter_id, revision, input_snapshot, result, fingerprint, now):
        self.db.execute("""INSERT INTO diagnosis_results
            (encounter_id,input_snapshot_json,result_json,algorithm_version,knowledge_version,knowledge_sha256,created_at)
            VALUES (?,?,?,?,?,?,?)""", (encounter_id, encode(input_snapshot), encode(result), result["version"],
            result["knowledge_version"], fingerprint, now))
        updated = self.db.execute("""UPDATE encounters SET status='completed',completed_at=?,updated_at=?,
            revision=revision+1 WHERE id=? AND revision=? AND status='draft'""", (now, now, encounter_id, revision))
        return updated.rowcount == 1

    def history(self, patient_id, limit, offset):
        if patient_id is None:
            where, params = "", ()
        else:
            where, params = "WHERE patient_id=?", (patient_id,)
        total = self.db.execute("SELECT count(*) FROM encounters " + where, params).fetchone()[0]
        rows = self.db.execute("SELECT id,patient_id,status,observed_at,revision,created_at,completed_at FROM encounters "
                               + where + " ORDER BY observed_at DESC,id LIMIT ? OFFSET ?", (*params,limit,offset)).fetchall()
        return {"items": [dict(r) for r in rows], "total": total, "limit": limit, "offset": offset}
