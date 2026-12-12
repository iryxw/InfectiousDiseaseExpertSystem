# Фактические поля SQLite

Сгенерировано из database/schema.sql через PRAGMA table_info в памяти. PK — позиция столбца в ключе; NOT NULL — физический флаг PRAGMA.

## diagnosis_results

| Поле | Тип | NOT NULL | PK | DEFAULT |
|---|---|---:|---:|---|
| `encounter_id` | TEXT | 1 | 1 | — |
| `input_snapshot_json` | TEXT | 1 | 0 | — |
| `result_json` | TEXT | 1 | 0 | — |
| `algorithm_version` | TEXT | 1 | 0 | — |
| `knowledge_version` | TEXT | 1 | 0 | — |
| `knowledge_sha256` | TEXT | 1 | 0 | — |
| `created_at` | TEXT | 1 | 0 | — |

## encounters

| Поле | Тип | NOT NULL | PK | DEFAULT |
|---|---|---:|---:|---|
| `id` | TEXT | 1 | 1 | — |
| `patient_id` | TEXT | 0 | 0 | — |
| `status` | TEXT | 1 | 0 | — |
| `observed_at` | TEXT | 1 | 0 | — |
| `patient_snapshot_json` | TEXT | 1 | 0 | — |
| `context_json` | TEXT | 1 | 0 | — |
| `asked_json` | TEXT | 1 | 0 | — |
| `revision` | INTEGER | 1 | 0 | — |
| `created_at` | TEXT | 1 | 0 | — |
| `updated_at` | TEXT | 1 | 0 | — |
| `completed_at` | TEXT | 0 | 0 | — |

## lab_results

| Поле | Тип | NOT NULL | PK | DEFAULT |
|---|---|---:|---:|---|
| `encounter_id` | TEXT | 1 | 1 | — |
| `position` | INTEGER | 1 | 2 | — |
| `test_id` | TEXT | 1 | 0 | — |
| `analyte_id` | TEXT | 1 | 0 | — |
| `specimen` | TEXT | 1 | 0 | — |
| `workflow` | TEXT | 1 | 0 | — |
| `value_json` | TEXT | 1 | 0 | — |
| `quality` | TEXT | 1 | 0 | — |
| `timing_json` | TEXT | 1 | 0 | — |

## patient_conditions

| Поле | Тип | NOT NULL | PK | DEFAULT |
|---|---|---:|---:|---|
| `patient_id` | TEXT | 1 | 1 | — |
| `condition_id` | TEXT | 1 | 2 | — |
| `state` | TEXT | 1 | 0 | — |

## patients

| Поле | Тип | NOT NULL | PK | DEFAULT |
|---|---|---:|---:|---|
| `id` | TEXT | 1 | 1 | — |
| `full_name` | TEXT | 1 | 0 | — |
| `age_months` | INTEGER | 0 | 0 | — |
| `sex` | TEXT | 1 | 0 | — |
| `is_synthetic` | INTEGER | 1 | 0 | — |
| `conditions_completeness` | TEXT | 1 | 0 | — |
| `revision` | INTEGER | 1 | 0 | 1 |
| `created_at` | TEXT | 1 | 0 | — |
| `updated_at` | TEXT | 1 | 0 | — |

## symptom_observations

| Поле | Тип | NOT NULL | PK | DEFAULT |
|---|---|---:|---:|---|
| `encounter_id` | TEXT | 1 | 1 | — |
| `position` | INTEGER | 1 | 2 | — |
| `symptom_id` | TEXT | 1 | 0 | — |
| `state` | TEXT | 1 | 0 | — |
| `severity` | TEXT | 1 | 0 | — |
| `duration_json` | TEXT | 1 | 0 | — |
