# База данных SQLite

Физическая схема версии 1: [database/schema.sql](../database/schema.sql).
Полный актуальный список **всех полей**, типов, NOT NULL, PK и DEFAULT автоматически
получен в памяти из этого файла: [database-fields.md](reference/database-fields.md).
FK, CHECK, индексы и определения триггеров без сокращений:
[database-schema.json](reference/database-schema.json).
ER: [03-database.mmd](diagrams/03-database.mmd).

## Таблицы и значения полей

| Таблица | Назначение, поля и семантика |
|---|---|
| patients | id — UUID; full_name — вымышленное ФИО; age_months — возраст в месяцах или NULL; sex — пол; is_synthetic=1; conditions_completeness — полнота анамнеза; revision — оптимистическая версия; created_at/updated_at — время |
| patient_conditions | patient_id + condition_id — составной PK; state — present/absent/unknown. Повтор одного состояния в текущей карточке не допускается |
| encounters | id, nullable patient_id; status draft/completed; observed_at — ISO 8601 UTC; patient_snapshot_json — снимок карточки и анамнеза; context_json/asked_json — списки; revision и created_at/updated_at/completed_at |
| symptom_observations | encounter_id + position — PK, сохраняет порядок и повторные строки; symptom_id, state, severity; duration_json — null/число/объект min/max |
| lab_results | encounter_id + position — PK; test_id, analyte_id, specimen, workflow, value_json, quality, timing_json; повторные/противоречивые исходные результаты не теряются |
| diagnosis_results | encounter_id — PK и FK (не более одного результата); input_snapshot_json и result_json — полные объекты; algorithm_version, knowledge_version, knowledge_sha256, created_at |

Медицинских справочников в SQLite нет. symptom_id/condition_id/test_id/analyte_id
проверяются Prolog, а не дублирующей таблицей фактов.

## Ограничения

ФИО после trim 1..200 символов. Возраст — integer 0..1800 месяцев либо NULL;
sex: female/male/other/unknown; is_synthetic только 1. Полнота анамнеза:
not_collected/partial/explicitly_reviewed. Revision ≥1; API дополнительно требует
целое положительное значение меньше 9223372036854775807.

position ≥0. State: present/absent/unknown; severity: mild/moderate/severe/unknown,
для состояния не present выраженность обязана быть unknown. JSON проверяется
json_valid, у объектов/списков также json_type. Workflow:
not_done/pending/completed/cancelled, quality: valid/invalid/unknown; до completed
value_json обязан быть null. Структурные/словарные и медицинские ограничения
лаборатории шире SQL-проверок и выполняются прикладным слоем/Prolog.

Связи: conditions→patient CASCADE; encounter→patient SET NULL; наблюдения,
анализы и result→encounter CASCADE. Индекс encounters_patient_date ускоряет
сортировку истории пациента по observed_at DESC,id. FK включаются в каждом
соединении (`PRAGMA foreign_keys=ON`). SQL параметризован.

## Снимки, транзакции и триггеры

Снимок пациента создаётся при создании черновика, не при завершении. Правка карточки
не обновляет старый черновик/результат. При завершении: прочитать и проверить revision
→ вычислить Prolog без write-lock → BEGIN IMMEDIATE → повторить проверку → вставить
result → сменить статус → commit. Исключение откатывает обе записи; гонка даёт 409.

Триггеры запрещают создание encounter сразу completed, завершение без результата,
изменение/удаление завершённого обследования и его дочерних записей/результата.
Единственное техническое исключение — обнуление связи patient_id при удалении
текущей карточки без изменения остальных полей снимка. RecordService удаляет
черновики удаляемой карточки, завершённую историю сохраняет. Прямого HTTP-удаления
результата или «пуржа» истории нет.

## Эксплуатация

DATABASE по умолчанию instance/application.sqlite3. Соединение живёт один Flask
application context, timeout=5 с, при закрытии неподтверждённое откатывается.
Схема устанавливается явно через init-db либо лениво при первом обращении к
хранению. Пустая БД получает v1; чужая непустая v0 или неизвестная версия не
перезаписывается. Автоматических миграций будущих версий нет. Ошибки пути/открытия
и повреждённая БД дают безопасный 503; код не «исправляет» файл удалением.

При необходимости резервирования остановите приложение и сохраните SQLite вместе
с относящимися к нему journal/WAL-файлами, если они есть. Автоматического backup API
нет. Не включайте рабочие БД с карточками в репозиторий. Применённые знания не
архивируются в БД целиком: хеш — идентификатор версии, а не копия старой базы.
Владелец файла может изменить схему; триггеры не являются защитой от владельца.

Реальные integrity_check/foreign_key_check и сценарии восстановления:
[этап 14](final-testing-stage14.md), [история проектирования](database-stage7.md).
