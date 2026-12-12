# API и маршруты приложения

Актуально на 11 декабря 2026 года, по api.py, network_api.py, web.py и моделям.
[Полный реестр 41 Flask rule](reference/routes.md), [JSON](reference/routes.json).
HEAD/OPTIONS обслуживаются Flask автоматически. Прежняя редакция сохранена в
[архиве](documentation-stage15/pre-stage15-documents.zip); отчёты этапов не удалены.

## Общий контракт

Base URL: `http://127.0.0.1:5000`. Host localhost/127.0.0.1 с портом.
POST/PATCH: Content-Type application/json, UTF-8. Дубли ключей, NaN/Inf и неправильный
JSON отклоняются. Тело ≤1 MiB, внутренний JSON Prolog ≤65536 символов.
Только вымышленные случаи; баллы не являются клиническими вероятностями.

## Справочники и независимый вывод

| Метод | Путь | Вход | Ответ 200 |
|---|---|---|---|
| GET | /api/diseases | нет | items: id,name,scope,groups |
| GET | /api/symptoms | нет | items: id,name,input_group,acquisition |
| GET | /api/tests | нет | items: id,name,method,specimens,analytes |
| GET | /api/conditions | нет | items: id,name |
| GET | /api/reference | нет | statistics,groups,pathogens,sources,restrictions,treatments,diseases |
| GET | /api/knowledge | нет выбора файла | files: name,content; facts/rules/frames/inference/inference_context.pl |
| POST | /api/diagnose | DiagnosisInput | DiagnosisResult, без записи |
| POST | /api/questions | DiagnosisInput | items: ClarificationQuestion, без записи |
| POST | /api/hybrid/diagnose | DiagnosisInput | HybridReport, без записи |

Справочники получают факты из Prolog. Произвольный `file` не открывает локальный
файл. Нет endpoints обучения ML, загрузки joblib, запуска HermiT, редактирования
знаний или произвольного SPARQL/Prolog.

## DiagnosisInput

Объект с необязательными patient,observations,labs,conditions,context,asked.
Списки по умолчанию пусты, неизвестные поля запрещены.

| Поле | Формат и ограничения |
|---|---|
| patient | null либо id/full_name (непустые строки ≤100/200), age_months null/integer 0..1800, sex female/male/other/unknown; is_synthetic=true обязательно |
| observations | до 500 объектов symptom_id,state,severity,duration_hours |
| labs | до 128 объектов test_id,analyte_id,specimen,workflow,value,quality,timing |
| conditions | до 100 объектов condition_id,state |
| context | до 128 объектов kind,value и при необходимости id |
| asked | до 200 объектов kind,id и analyte_id для lab |

Словарный ID: `[a-z][a-z0-9_]*`, ≤100, существование проверяет Prolog. State:
present/absent/unknown. Severity: mild/moderate/severe/unknown, известная выраженность
только у present. Duration_hours: null, конечное неотрицательное число `<1e12` или
`{min,max}` с min≤max. Отсутствие сведений не absent. Дубли симптомных/лабораторных
строк сохраняются для конфликта.

LabResult: specimen — допустимый ID/unknown; workflow not_done/pending/completed/
cancelled (default not_done). Value: null, positive/negative/detected/not_detected/
unknown/invalid/inconclusive либо `{"number":N,"unit":"id"}` для числового компонента.
До completed известно только null/unknown. Quality: valid/invalid/unknown.
Timing: null/часы/интервал или reviewed — явно предоставленная внешняя проверка
контекста, а не утверждение о клинической проверке самим сервером. Не всякое
принятое значение автоматически интерпретируется.

Context.kind: age_group (value child/adult/unknown, без id), immunosuppression
(три состояния, без id), condition_reviewed/history/disease (id и три состояния),
stage (id болезни и ID стадии в value). Возраст patient сам не создаёт контекст.
Asked.kind: symptom/metadata/context/lab, id; только lab требует analyte_id.
Исходящий LogicalTerm нельзя передать как исполняемую цель.

### DiagnosisResult

patient,status,safety,ranking,forward,rounds,questions,investigations,
input_completeness,version,knowledge_version,clinical_probability=false.
Ranking содержит все 15 строк: disease,score,score_status,rank,coverage,
positive_groups,data_status,supporting,contradicting,conflicts,missing,components,
metadata_completeness,laboratory,laboratory_evidence,stage_context.
Неопределённые score/rank — null, score_status=undefined. Safety:
priority,alerts,restrictions,chronic_risks,treatment_safety,coverage.
Предупреждение: code/details; вопрос: id,priority,value,reason. Термы рекурсивно
представлены `{"functor":"name","args":[...]}`; forward содержит conclusion/proof.
Точный ответ: [diagnosis-basic.json](examples/responses/diagnosis-basic.json).

### HybridReport

version=stage13_v1; общий status completed/partial/insufficient_data/invalid_input/
unavailable; engines.prolog/result и engines.ml/result имеют отдельные статусы.
Статусы механизмов: ok/insufficient_data/error/unavailable/invalid_input,
дополнительно у ML unknown_class/input_unrepresentable. ML содержит projection_notes
и quality с доступными метриками именно этой модели.

Comparison: status agreement/overlap_with_different_leader/disagreement/not_comparable,
prolog_candidates,prolog_leaders,matched,prolog_only,ml_only,comparable. Сравниваются
гипотезы с основаниями по самому Prolog, не все справочные строки. Primary_engine=prolog,
primary_ranking и safety не меняются, safety_status=from_prolog либо unavailable_not_safe.
Warnings/explanation описывают политику. При отсутствии Prolog safety=null, не
«безопасно». Баллы не усредняются.
[Пример](examples/responses/diagnosis-basic-hybrid.json), [алгоритм](algorithms.md).

## Карточки и история

| Метод | Путь | Параметры/тело | Ответ |
|---|---|---|---|
| GET | /api/patients | q,limit,offset | 200 items,total,limit,offset |
| POST | /api/patients | PatientCreate | 201 Patient, Location |
| GET | /api/patients/{patient_id} | path ID | 200 Patient |
| PATCH | /api/patients/{patient_id} | revision и непустой набор полей карточки | 200 Patient |
| DELETE | /api/patients/{patient_id} | query revision | 204, без тела |
| GET | /api/patients/{patient_id}/encounters | limit,offset | 200 сокращённая история |
| POST | /api/patients/{patient_id}/encounters | EncounterCreate | 201 Encounter, Location |
| GET | /api/encounters | limit,offset | 200 общая сокращённая история |
| GET | /api/encounters/{encounter_id} | path ID | 200 Encounter |
| PATCH | /api/encounters/{encounter_id} | revision и поля черновика | 200 Encounter |
| POST | /api/encounters/{encounter_id}/diagnose | только revision | 200 завершённый Encounter |
| GET | /api/encounters/{encounter_id}/result | завершённое обследование | 200 сохранённый diagnosis |
| GET | /api/encounters/{encounter_id}/explanation | завершённое обследование | 200 объяснение |
| GET | /api/encounters/{encounter_id}/hybrid | завершённое обследование | 200/422/503 новая оценка снимка |

Пагинация: limit default50, 1..100; offset default0, 0..1e9; q≤200.
Списки явно отклоняют лишние/повторные параметры; у остальных endpoints нельзя
полагаться на универсальный отказ для любых лишних query. Фильтры дат UI выполняются
в JS и не принимаются `/api/encounters`. ID записи — строка ≤100, не Prolog-атом.

PatientCreate: full_name обязательно (trim 1..200), is_synthetic=true обязательно,
age_months/sex как выше, conditions с уникальными condition_id, conditions_completeness
not_collected/partial/explicitly_reviewed. PATCH проверяет текущую revision и
объединённую карточку, не меняет снимки. Patient-ответ добавляет id,revision,
created_at,updated_at,conditions и полноту анамнеза.

EncounterCreate: observed_at необязательно (иначе текущее UTC), observations,labs,
context,asked. Patient/conditions берутся из карточки, не тела этого запроса.
Observed_at — ISO 8601 с часовым поясом, нормализуется в UTC. PATCH заменяет
переданные списки, сохраняет остальные. Revision — integer 1..9223372036854775806,
bool не принимается. Завершённый снимок менять нельзя.

Encounter-ответ: id,patient_id,status,observed_at,revision,created_at,updated_at,
completed_at,patient_snapshot,context,asked,observations,labs,diagnosis.
У черновика diagnosis=null. Saved diagnosis: encounter_id,input_snapshot,result,
algorithm_version,knowledge_version,knowledge_sha256,created_at. Список истории:
id,patient_id,status,observed_at,revision,created_at,completed_at; полный ввод читается
через GET конкретного обследования.

Explanation раскрывает hypotheses, safety, chain, контекст версии и предупреждения;
точные ключи/термы: [saved-explanation.json](examples/responses/saved-explanation.json).
Hybrid history endpoint добавляет context.mode=current_reassessment_of_saved_input,
encounter_id,input_snapshot,saved_knowledge_sha256,saved_result_unchanged=true.
Это новый расчёт по текущим артефактам, не сохранённый исторический гибрид.

## Семантическая сеть

| Метод | Путь | Специальные параметры | Ответ 200 |
|---|---|---|---|
| GET | /api/network | focus,depth | nodes,edges,statistics,node_types,relation_types,notes,knowledge_version,knowledge_sha256,warnings,context |
| GET | /api/network/nodes/{type:id} | path ident | node и инцидентные nodes/edges |
| GET | /api/network/neighbors | node,direction | node_id,direction,nodes,edges |
| GET | /api/network/search | q | items |
| GET | /api/network/path | source,target,direction | found,node_ids,edges,direction,note; при пути также graph |

Node: id,type,local_id,label,type_label,attributes,provenance,position{x,y}.
Edge: id,source,target,relation,label,provenance,predicate,assertion_id,status,
sources,attributes. У synthetic_record отличаются поля происхождения; это
переданные наблюдения, а не новые медицинские утверждения. У найденного пути
также nodes,steps,length; graph имеет формат serialize выше. Полное описание
полей и контекстов — в отчёте этапа 10.

Общие: types/relations (CSV), patient_id либо encounter_id, не оба.
Нет фильтра — всё, пустой CSV — ничего. Depth 0..3, default1 с focus.
Neighbors direction both/out/in; path both/out, default both. Значения ≤200,
дубли/неизвестные имена →422, отсутствующий узел →404. Отсутствие пути — 200
found=false, не медицинское отрицание. Словари и ограничения: [этап 10](semantic-network-stage10.md).

## HTML и локальные файлы

GET `/` →302 `/diagnosis`. GET `/diagnosis`, `/patients`, `/history`, `/diseases`,
`/knowledge`, `/network`, `/ontology`, `/ml`, `/hybrid`, `/evaluation` →HTML.
Evaluation — заглушка, не JSON-API метрик. GET `/static/{filename}` — только static.

Параметры JS-навигации: `/patients?id=...`, `/diagnosis?encounter=...` или patient,
`/diseases?id=...`, `/network?focus=...`, `/hybrid?encounter=...`. Это не новые endpoints.
`/ontology`: kind=class/object_property/data_property/individual (default individual),
q≤200; дубли/неизвестные параметры →422 HTML, недоступный OWL →503 HTML.
`/ontology/download` — фиксированный RDF/XML attachment, не произвольный файл.
`/ml` — готовый отчёт, при отсутствии/повреждении →503 HTML, без обучения.

## Ошибки

Обычная API-ошибка: `{"error":{"code":"...","message":"..."}}`, иногда field.

| HTTP | Code | Причина |
|---|---|---|
| 400 | invalid_json | JSON/дубли/NaN; также отвергнутый Host через общий HTTP handler |
| 404 | not_found | Маршрут, запись или узел |
| 405 | method_not_allowed | Метод |
| 409 | conflict / integrity_conflict | Revision, неизменяемая история, черновик вместо результата, SQL-ограничение |
| 413 | payload_too_large | Лимит тела |
| 415 | unsupported_media_type | Не JSON |
| 422 | invalid_input | Структурная или Prolog-семантическая ошибка |
| 503 | prolog_unavailable / prolog_error / storage_unavailable | Отказ/очередь/таймаут/хранилище |

Гибрид: частичный/недостаточный отчёт →200, invalid_input Prolog →422 с engines,
общий отказ →503 с engines. Структурная ошибка до механизмов →обычный error.
Незавершённое обследование вместо результата →409, отсутствующее →404.
Сырой SQL, путь БД и исключение PySWIP не возвращаются.

## Примеры

[Запросы/ответы](examples/README.md), [полная PowerShell-сессия](examples/api-session.ps1).
Сессия создаёт учебные записи в указанном локальном сервисе; автоматически не
запускается. Сохранённые responses получены test_client только в SQLite :memory:;
их UUID/время не являются ID пользовательской БД.

```powershell
$base = 'http://127.0.0.1:5000'
$body = [IO.File]::ReadAllText((Join-Path $PWD 'docs/examples/requests/diagnosis-basic.json'))
Invoke-RestMethod "$base/api/diagnose" -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body))
Invoke-RestMethod "$base/api/network?focus=disease:influenza&depth=1"
```

Обязательные границы применения: [limitations.md](limitations.md).
