-- No medical dictionaries, weights or diagnostic rules are stored here.
CREATE TABLE IF NOT EXISTS patients (
    id TEXT PRIMARY KEY NOT NULL,
    full_name TEXT NOT NULL CHECK(length(trim(full_name)) BETWEEN 1 AND 200),
    age_months INTEGER CHECK(age_months IS NULL OR (typeof(age_months)='integer' AND age_months BETWEEN 0 AND 1800)),
    sex TEXT NOT NULL CHECK(sex IN ('female','male','other','unknown')),
    is_synthetic INTEGER NOT NULL CHECK(is_synthetic=1),
    conditions_completeness TEXT NOT NULL CHECK(conditions_completeness IN ('not_collected','partial','explicitly_reviewed')),
    revision INTEGER NOT NULL DEFAULT 1 CHECK(revision>=1),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS patient_conditions (
    patient_id TEXT NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    condition_id TEXT NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('present','absent','unknown')),
    PRIMARY KEY(patient_id,condition_id)
);
CREATE TABLE IF NOT EXISTS encounters (
    id TEXT PRIMARY KEY NOT NULL,
    patient_id TEXT REFERENCES patients(id) ON DELETE SET NULL,
    status TEXT NOT NULL CHECK(status IN ('draft','completed')),
    observed_at TEXT NOT NULL,
    patient_snapshot_json TEXT NOT NULL CHECK(json_valid(patient_snapshot_json) AND json_type(patient_snapshot_json)='object'),
    context_json TEXT NOT NULL CHECK(json_valid(context_json) AND json_type(context_json)='array'),
    asked_json TEXT NOT NULL CHECK(json_valid(asked_json) AND json_type(asked_json)='array'),
    revision INTEGER NOT NULL CHECK(revision>=1),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    CHECK((status='draft' AND completed_at IS NULL) OR (status='completed' AND completed_at IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS encounters_patient_date ON encounters(patient_id,observed_at DESC,id);
CREATE TABLE IF NOT EXISTS symptom_observations (
    encounter_id TEXT NOT NULL REFERENCES encounters(id) ON DELETE CASCADE,
    position INTEGER NOT NULL CHECK(position>=0),
    symptom_id TEXT NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('present','absent','unknown')),
    severity TEXT NOT NULL CHECK(severity IN ('mild','moderate','severe','unknown')),
    duration_json TEXT NOT NULL CHECK(json_valid(duration_json) AND json_type(duration_json) IN ('null','integer','real','object')),
    CHECK(state='present' OR severity='unknown'),
    PRIMARY KEY(encounter_id,position)
);
CREATE TABLE IF NOT EXISTS lab_results (
    encounter_id TEXT NOT NULL REFERENCES encounters(id) ON DELETE CASCADE,
    position INTEGER NOT NULL CHECK(position>=0),
    test_id TEXT NOT NULL,
    analyte_id TEXT NOT NULL,
    specimen TEXT NOT NULL,
    workflow TEXT NOT NULL CHECK(workflow IN ('not_done','pending','completed','cancelled')),
    value_json TEXT NOT NULL CHECK(json_valid(value_json)),
    quality TEXT NOT NULL CHECK(quality IN ('valid','invalid','unknown')),
    timing_json TEXT NOT NULL CHECK(json_valid(timing_json)),
    CHECK(workflow='completed' OR json_type(value_json)='null'),
    PRIMARY KEY(encounter_id,position)
);
CREATE TABLE IF NOT EXISTS diagnosis_results (
    encounter_id TEXT PRIMARY KEY NOT NULL REFERENCES encounters(id) ON DELETE CASCADE,
    input_snapshot_json TEXT NOT NULL CHECK(json_valid(input_snapshot_json) AND json_type(input_snapshot_json)='object'),
    result_json TEXT NOT NULL CHECK(json_valid(result_json) AND json_type(result_json)='object'),
    algorithm_version TEXT NOT NULL,
    knowledge_version TEXT NOT NULL,
    knowledge_sha256 TEXT NOT NULL CHECK(length(knowledge_sha256)=64),
    created_at TEXT NOT NULL
);

-- Historical snapshots cannot be silently edited or deleted via application SQL.
CREATE TRIGGER IF NOT EXISTS completed_encounter_update
BEFORE UPDATE ON encounters WHEN OLD.status='completed' AND NOT (
    NEW.patient_id IS NULL AND OLD.patient_id IS NOT NULL
    AND NEW.id IS OLD.id AND NEW.status IS OLD.status AND NEW.observed_at IS OLD.observed_at
    AND NEW.patient_snapshot_json IS OLD.patient_snapshot_json AND NEW.context_json IS OLD.context_json
    AND NEW.asked_json IS OLD.asked_json AND NEW.revision IS OLD.revision
    AND NEW.created_at IS OLD.created_at AND NEW.updated_at IS OLD.updated_at AND NEW.completed_at IS OLD.completed_at
)
BEGIN SELECT RAISE(ABORT,'completed encounter is immutable'); END;
CREATE TRIGGER IF NOT EXISTS completed_encounter_delete
BEFORE DELETE ON encounters WHEN OLD.status='completed'
BEGIN SELECT RAISE(ABORT,'completed encounter is immutable'); END;
CREATE TRIGGER IF NOT EXISTS encounter_must_start_draft
BEFORE INSERT ON encounters WHEN NEW.status!='draft'
BEGIN SELECT RAISE(ABORT,'encounter must start draft'); END;
CREATE TRIGGER IF NOT EXISTS completion_requires_result
BEFORE UPDATE OF status ON encounters WHEN NEW.status='completed'
AND NOT EXISTS(SELECT 1 FROM diagnosis_results WHERE encounter_id=OLD.id)
BEGIN SELECT RAISE(ABORT,'completion requires result'); END;

CREATE TRIGGER IF NOT EXISTS completed_observation_insert BEFORE INSERT ON symptom_observations
WHEN (SELECT status FROM encounters WHERE id=NEW.encounter_id)='completed'
BEGIN SELECT RAISE(ABORT,'completed observation is immutable'); END;
CREATE TRIGGER IF NOT EXISTS completed_observation_update BEFORE UPDATE ON symptom_observations
WHEN (SELECT status FROM encounters WHERE id=OLD.encounter_id)='completed'
OR (SELECT status FROM encounters WHERE id=NEW.encounter_id)='completed'
BEGIN SELECT RAISE(ABORT,'completed observation is immutable'); END;
CREATE TRIGGER IF NOT EXISTS completed_observation_delete BEFORE DELETE ON symptom_observations
WHEN (SELECT status FROM encounters WHERE id=OLD.encounter_id)='completed'
BEGIN SELECT RAISE(ABORT,'completed observation is immutable'); END;
CREATE TRIGGER IF NOT EXISTS completed_lab_insert BEFORE INSERT ON lab_results
WHEN (SELECT status FROM encounters WHERE id=NEW.encounter_id)='completed'
BEGIN SELECT RAISE(ABORT,'completed lab is immutable'); END;
CREATE TRIGGER IF NOT EXISTS completed_lab_update BEFORE UPDATE ON lab_results
WHEN (SELECT status FROM encounters WHERE id=OLD.encounter_id)='completed'
OR (SELECT status FROM encounters WHERE id=NEW.encounter_id)='completed'
BEGIN SELECT RAISE(ABORT,'completed lab is immutable'); END;
CREATE TRIGGER IF NOT EXISTS completed_lab_delete BEFORE DELETE ON lab_results
WHEN (SELECT status FROM encounters WHERE id=OLD.encounter_id)='completed'
BEGIN SELECT RAISE(ABORT,'completed lab is immutable'); END;
CREATE TRIGGER IF NOT EXISTS completed_result_insert BEFORE INSERT ON diagnosis_results
WHEN (SELECT status FROM encounters WHERE id=NEW.encounter_id)='completed'
BEGIN SELECT RAISE(ABORT,'completed result is immutable'); END;
CREATE TRIGGER IF NOT EXISTS completed_result_update BEFORE UPDATE ON diagnosis_results
WHEN (SELECT status FROM encounters WHERE id=OLD.encounter_id)='completed'
OR (SELECT status FROM encounters WHERE id=NEW.encounter_id)='completed'
BEGIN SELECT RAISE(ABORT,'completed result is immutable'); END;
CREATE TRIGGER IF NOT EXISTS completed_result_delete BEFORE DELETE ON diagnosis_results
WHEN (SELECT status FROM encounters WHERE id=OLD.encounter_id)='completed'
BEGIN SELECT RAISE(ABORT,'completed result is immutable'); END;
