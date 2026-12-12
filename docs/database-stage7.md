# Этап 7. Пациенты и история обследований

10 декабря 2026 года, Europe/Moscow. SQLite schema version: **1**. Медицинские правила и алгоритм вывода Prolog сохранены.

## 1. Структура и границы

SQLite хранит вымышленные карточки, их анамнез, обследования и исторические результаты. Медицинских справочников, весов и правил в SQLite нет: словарные идентификаторы проверяет Prolog. GET /api/conditions читает chronic_condition/2 из базы знаний.

Файл по умолчанию — `instance/application.sqlite3`, исключён из Git. Определения таблиц и защитных триггеров — в `database/schema.sql`.

| Таблица | Поля и назначение | Связи / ограничения |
|---|---|---|
| patients | id, full_name, age_months, sex, is_synthetic, conditions_completeness, revision, created_at, updated_at | UUID PK; непустое ФИО; is_synthetic=1; возраст 0..1800 месяцев либо NULL; допустимые значения пола и полноты анамнеза |
| patient_conditions | patient_id, condition_id, state | Составной PK; FK patients ON DELETE CASCADE; present/absent/unknown |
| encounters | id, patient_id, status, observed_at, patient_snapshot_json, context_json, asked_json, revision, created_at, updated_at, completed_at | UUID PK; FK patients ON DELETE SET NULL; draft/completed; проверка JSON и согласованности статуса с completed_at |
| symptom_observations | encounter_id, position, symptom_id, state, severity, duration_json | Составной PK; FK encounters ON DELETE CASCADE; сохраняется порядок и повторные исходные наблюдения; допустимые состояния/выраженности |
| lab_results | encounter_id, position, test_id, analyte_id, specimen, workflow, value_json, quality, timing_json | Составной PK; FK encounters ON DELETE CASCADE; до завершения анализа значение только JSON null |
| diagnosis_results | encounter_id, input_snapshot_json, result_json, algorithm_version, knowledge_version, knowledge_sha256, created_at | PK и FK encounters; максимум один результат обследования; JSON-объекты; SHA256 длиной 64 символа |

Индекс encounters_patient_date обслуживает историю по пациенту и времени. Медицинские ID намеренно не ссылаются на локальный SQL-справочник: их существование, мишени/материалы и применимость стадий проверяет Prolog перед сохранением. Обычные FK защищают связи хранимых экземпляров.

Длительность, интервал, качественный/числовой результат, контекст и asked сохраняются в JSON-формате контракта этапа 6. Не теряется различие между unknown, absent, pending и negative. conditions_completeness: not_collected / partial / explicitly_reviewed, по умолчанию not_collected. Пустой список анамнеза не порождает отрицательных медицинских фактов.

## 2. ER-диаграмма

```mermaid
erDiagram
    PATIENTS ||--o{ PATIENT_CONDITIONS : current_history
    PATIENTS o|--o{ ENCOUNTERS : nullable_current_link
    ENCOUNTERS ||--o{ SYMPTOM_OBSERVATIONS : contains
    ENCOUNTERS ||--o{ LAB_RESULTS : contains
    ENCOUNTERS ||--o| DIAGNOSIS_RESULTS : completed_result
    PATIENTS {
        text id PK
        text full_name
        integer age_months
        text sex
        integer is_synthetic
        text conditions_completeness
        integer revision
    }
    PATIENT_CONDITIONS {
        text patient_id PK,FK
        text condition_id PK
        text state
    }
    ENCOUNTERS {
        text id PK
        text patient_id FK
        text status
        text observed_at
        text patient_snapshot_json
        text context_json
        text asked_json
        integer revision
        text completed_at
    }
    SYMPTOM_OBSERVATIONS {
        text encounter_id PK,FK
        integer position PK
        text symptom_id
        text state
        text severity
        text duration_json
    }
    LAB_RESULTS {
        text encounter_id PK,FK
        integer position PK
        text test_id
        text analyte_id
        text specimen
        text workflow
        text value_json
        text quality
        text timing_json
    }
    DIAGNOSIS_RESULTS {
        text encounter_id PK,FK
        text input_snapshot_json
        text result_json
        text algorithm_version
        text knowledge_version
        text knowledge_sha256
        text created_at
    }
```

У draft результат отсутствует; completed обязан иметь один результат. У нового обследования есть действующая карточка, а у исторического она может быть удалена. JSON-снимок — независимое значение, не FK.

## 3. Исторические снимки и удаление

Карточка, возраст и анамнез копируются **при создании черновика**. Изменение текущего пациента не меняет ни существующий черновик, ни завершённую историю. Чтобы использовать новые сведения, создаётся новое обследование. Возраст копируется из карточки; дата рождения/автоматический пересчёт возраста пока не реализованы.

При завершении сохраняются точный нормализованный DiagnosisInput, полный DiagnosisResult, версии и отпечаток загруженных .pl файлов. Safety, ranking, questions, investigations, forward и все основания вывода сохраняются без изменения. Просмотр не повторяет диагностику и работает даже без доступных файлов Prolog.

SQL-триггеры запрещают изменение/удаление завершённого обследования, его наблюдений, анализов и результата, а также добавление новых дочерних строк. Нельзя создать обследование сразу completed или завершить его без результата. Единственное разрешённое изменение завершённой строки — обнуление связи patient_id без изменения других полей.

Удаление пациента физически удаляет текущую карточку, текущие состояния и черновики. **Завершённые обследования остаются** с patient_id=NULL, сохраняя вымышленные ФИО и исходный ID в снимке. Это сохранение истории, а не полное стирание всех сведений. После удаления доступны общий список обследований и чтение по ID; история несуществующей карточки возвращает 404.

Триггеры защищают от ошибок приложения, но не от владельца файла SQLite, который может изменить схему. SHA256 служит аудиту загруженной версии, не заменяет архив старых файлов знаний: они не копируются в SQLite.

## 4. Транзакции и конкуренция

Соединение — на контекст Flask, foreign_keys=ON, таймаут SQLite 5 секунд. Чтение карточки с анамнезом и обследования с дочерними строками согласовано read-транзакцией. Составные изменения используют BEGIN IMMEDIATE с commit/rollback. При закрытии соединения незавершённая транзакция откатывается.

Все значения передаются SQL-параметрами `?`. В запросах нет пользовательских имён таблиц/колонок. Поиск использует instr/casefold; кавычки, `%` и SQL-фрагменты считаются буквальным текстом. Unicode casefold обеспечивает русский поиск без дополнительного расширения SQLite.

PATCH и удаление требуют актуальную revision. Устаревший запрос получает 409. Версия увеличивается при изменении; версия обследования независима от версии карточки.

Завершение: прочитать черновик → проверить revision/status → вызвать существующий DiagnosisService **без SQLite write-lock** → открыть BEGIN IMMEDIATE → повторно проверить revision/status → вставить вход/полный результат → изменить draft на completed → commit. Если Prolog недоступен, черновик не меняется. Если ввод изменился во время расчёта, результат отбрасывается с 409. Из двух одновременных завершений сохраняется одно; ошибка записи откатывает и результат, и статус.

knowledge_sha256 вычисляется PrologService при первоначальной загрузке файлов, поэтому относится к загруженной версии, а не к возможному более позднему редактированию исходников. Для применения изменений знаний по-прежнему требуется перезапуск процесса.

## 5. JSON API

Прежние POST /api/diagnose и /api/questions остаются stateless. Новые маршруты:

| Метод | Маршрут | Назначение |
|---|---|---|
| GET | /api/conditions | Справочник хронических состояний Prolog |
| POST | /api/patients | Создать карточку, 201 + Location |
| GET | /api/patients | Список/поиск: q, limit=1..100, offset; total/items |
| GET | /api/patients/{id} | Карточка с актуальными состояниями |
| PATCH | /api/patients/{id} | Частичное редактирование с revision |
| DELETE | /api/patients/{id}?revision=N | Удалить текущую карточку/черновики, 204 |
| POST | /api/patients/{id}/encounters | Создать черновик, 201 + Location |
| GET | /api/patients/{id}/encounters | История карточки, limit/offset |
| GET | /api/encounters | Общая история, включая отделённые снимки |
| GET | /api/encounters/{id} | Входные сведения и сохранённый результат |
| PATCH | /api/encounters/{id} | Изменить только черновик с revision |
| POST | /api/encounters/{id}/diagnose | Вывод и атомарное завершение |
| GET | /api/encounters/{id}/result | Сохранённые input_snapshot/result и версии; draft → 409 |

Ошибки: 422 — ввод; 404 — отсутствующая запись; 409 — старая версия, неизменяемая история или конфликт целостности; 503 — недоступность SQLite/Prolog. Сырой SQL, внутренние пути и тело обследования не включаются в ошибки. Прежние правила Content-Type/JSON и лимиты списков сохранены.

### Примеры

POST /api/patients:

```json
{
  "full_name":"Учебный Пациент (вымышленный)",
  "age_months":240,
  "sex":"unknown",
  "is_synthetic":true,
  "conditions":[{"condition_id":"asthma","state":"present"}],
  "conditions_completeness":"partial"
}
```

ID и даты генерирует сервер, начальная revision=1. ФИО и is_synthetic=true обязательны. Дубли condition_id не допускаются. PATCH принимает те же поля плюс revision; conditions полностью заменяет список, а отсутствие поля его сохраняет.

POST /api/patients/{id}/encounters:

```json
{
  "observed_at":"2026-12-10T12:00:00+03:00",
  "observations":[{"symptom_id":"cough","state":"unknown"}],
  "labs":[],
  "context":[],
  "asked":[]
}
```

Допустим и `{}`. Дата по умолчанию — момент создания. Переданная дата обязана содержать часовой пояс, сохраняется UTC. Форматы списков — из [API этапа 6](api.md). patient/conditions здесь не принимаются: они берутся из карточки в снимок. Перед сохранением вызывается validate_case/1 Prolog без выполнения диагностики.

PATCH обследования принимает те же изменяемые поля и revision; списки заменяются целиком. Менять status, patient_id или снимок карточки нельзя.

POST /api/encounters/{id}/diagnose:

```json
{"revision":1}
```

Ответ — обследование со status=completed, revision=2 и diagnosis, содержащим input_snapshot, полный result, algorithm_version, knowledge_version, knowledge_sha256 и created_at. Учебный балл не является клинической вероятностью; ограничения лечения не превращаются в назначения.

## 6. Инициализация и демонстрация

```powershell
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe -m flask --app app seed-demo
.\.venv\Scripts\python.exe app.py
```

init-db создаёт схему без DROP/очистки, устанавливает user_version=1. Повторный запуск сохраняет данные. Storage-маршруты также лениво создают схему пустой БД; обычный get_db/check-db не меняет её, сохраняя прежний контракт. Инициализация сериализована между потоками. Неизвестная версия или непустая неверсионированная база не перезаписывается: требуется отдельная проверка/миграция.

data/demo_patients.json содержит три явно вымышленные карточки: Альфа, Бета, Гамма. seed-demo использует стабильные UUID, пропускает существующие карточки, не переписывает редактирование и не создаёт фиктивных результатов. Каждый импорт карточки транзакционен. Повторный импорт без удаления карточек добавляет 0 записей.

В рабочей локальной БД фактически созданы **3 карточки**. При HTTP-проверке для Альфы создано одно обследование и выполнен реальный учебный вывод; сохранены 15 гипотез и предупреждение безопасности. Это синтетический сценарий, не экспериментальная оценка качества. Временная карточка проверки CRUD удалена. Файл БД не добавляется в Git.

## 7. Проверки, файлы и запуск

Созданы database/schema.sql, database/repository.py, models/records.py, services/records.py, data/demo_patients.json, tests/test_records.py и этот документ. Дополнены database/__init__.py, services/prolog.py, knowledge/api_bridge.pl, app.py, api.py, README.md, docs/api.md. Новых зависимостей нет. Изменения Prolog-моста — только чтение chronic_condition/2 и вызов validate_case/1, без изменения медицинского вывода.

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --tb=short
swipl -q -s tests/api_bridge.pl -g "consult('tests/inference.pl'),consult('tests/knowledge_base.pl'),consult('tests/environment.pl'),run_tests" -t halt
```

Заключительный общий прогон: **134 passed in 21.37s**, включая все 78 прежних Python-сценариев и 56 новых проверок хранения. PL-Unit: **120/120 passed**. Оба прогона завершились с кодом 0.

Аудит рабочей SQLite в режиме только чтения: user_version=1, integrity_check=ok, foreign_key_check — пустой список нарушений. Количество строк: patients=3, patient_conditions=2, encounters=1, symptom_observations=2, lab_results=0, diagnosis_results=1. Лабораторные сценарии проверены во временных тестовых БД. Контрольные SHA256 AGENTS.md и Kursovoy_otchet.docx совпали с исходными. Git-репозиторий в текущем каталоге не инициализирован; правила исключения локальных данных уже заданы в .gitignore, коммиты не создавались.

Проверены схема/повторная инициализация, FK, синтетичность карточек, CRUD/русский поиск/SQL-инъекции, версии, неизвестные и пустые данные, неизменяемость, исходный анамнез, точное совпадение сохранённого результата со stateless API, чтение после перезапуска, история без доступных файлов Prolog, rollback записи пациента/завершения, отсутствие write-lock во время вывода и конкурентные операции. Новые storage-тесты используют временные файлы БД.

Старые Flask-экземпляры на 5000/5001 идентифицированы по PID, командной строке и пути .venv и остановлены. Запущен **один актуальный HTTP-сервер: http://127.0.0.1:5000**, debug=False. Проверен один listener 5000, listener 5001 отсутствует. Windows создаёт .venv-launcher и дочерний python.exe — это один экземпляр Flask, не два сервера. Живые CRUD/обследования/история дали ожидаемые 201/200/204.

Ограничения: только локальные синтетические данные, без авторизации/GUI/ML, без изменения завершённой истории и HTTP-пуржа снимков. Форматы наблюдений и лаборатории ограничены этапами 5–6; медицинские предупреждения и интерпретация анализов остаются частичными. Старые файлы знаний не архивируются в SQLite, автоматические миграции будущих версий схемы ещё не реализованы. AGENTS.md и Kursovoy_otchet.docx не изменяются.
