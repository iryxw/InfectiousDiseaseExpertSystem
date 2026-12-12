# Реестр фактических маршрутов

Сгенерировано из Flask url_map, 11 декабря 2026 года. HEAD/OPTIONS обслуживаются автоматически.

| Метод | Путь | Endpoint |
|---|---|---|
| GET | `/` | `pages.index` |
| GET | `/api/conditions` | `api.conditions` |
| POST | `/api/diagnose` | `api.diagnose` |
| GET | `/api/diseases` | `api.diseases` |
| GET | `/api/encounters` | `api.encounter_history` |
| GET | `/api/encounters/<encounter_id>` | `api.encounter_card` |
| PATCH | `/api/encounters/<encounter_id>` | `api.encounter_update` |
| POST | `/api/encounters/<encounter_id>/diagnose` | `api.encounter_diagnose` |
| GET | `/api/encounters/<encounter_id>/explanation` | `api.encounter_explanation` |
| GET | `/api/encounters/<encounter_id>/hybrid` | `api.encounter_hybrid` |
| GET | `/api/encounters/<encounter_id>/result` | `api.encounter_result` |
| POST | `/api/hybrid/diagnose` | `api.hybrid_diagnose` |
| GET | `/api/knowledge` | `api.knowledge` |
| GET | `/api/network` | `api.network_graph` |
| GET | `/api/network/neighbors` | `api.network_neighbors` |
| GET | `/api/network/nodes/<path:ident>` | `api.network_node` |
| GET | `/api/network/path` | `api.network_path` |
| GET | `/api/network/search` | `api.network_search` |
| GET | `/api/patients` | `api.patient_list` |
| POST | `/api/patients` | `api.patient_create` |
| DELETE | `/api/patients/<patient_id>` | `api.patient_delete` |
| GET | `/api/patients/<patient_id>` | `api.patient_card` |
| PATCH | `/api/patients/<patient_id>` | `api.patient_update` |
| GET | `/api/patients/<patient_id>/encounters` | `api.patient_history` |
| POST | `/api/patients/<patient_id>/encounters` | `api.encounter_create` |
| POST | `/api/questions` | `api.questions` |
| GET | `/api/reference` | `api.reference` |
| GET | `/api/symptoms` | `api.symptoms` |
| GET | `/api/tests` | `api.tests` |
| GET | `/diagnosis` | `pages.diagnosis` |
| GET | `/diseases` | `pages.diseases` |
| GET | `/evaluation` | `pages.evaluation` |
| GET | `/history` | `pages.history` |
| GET | `/hybrid` | `pages.hybrid` |
| GET | `/knowledge` | `pages.knowledge` |
| GET | `/ml` | `pages.ml` |
| GET | `/network` | `pages.network` |
| GET | `/ontology` | `pages.ontology` |
| GET | `/ontology/download` | `pages.ontology_download` |
| GET | `/patients` | `pages.patients` |
| GET | `/static/<path:filename>` | `static` |
