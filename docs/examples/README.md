# Запросы и фактические ответы

JSON в requests — только синтетические данные. Responses сгенерированы через
Flask test_client в SQLite :memory:; UUID и время — иллюстрации, не ID рабочей БД.
В responses содержатся полные отчёты без сокращения 15 строк и safety.

| Запрос | Назначение |
|---|---|
| [diagnosis-empty.json](requests/diagnosis-empty.json) | Недостаточность |
| [diagnosis-basic.json](requests/diagnosis-basic.json) | Наблюдения cough/fever |
| [diagnosis-safety.json](requests/diagnosis-safety.json) | Предупреждение и известный анамнестический контекст |
| [diagnosis-conflict.json](requests/diagnosis-conflict.json) | Конфликт present/absent |
| [patient-create.json](requests/patient-create.json) | Создание вымышленной карточки |
| [patient-patch.json](requests/patient-patch.json) | Изменение с revision=1 |
| [encounter-create.json](requests/encounter-create.json) | Начальный черновик |
| [encounter-patch.json](requests/encounter-patch.json) | Новый список наблюдений с revision=1 |
| [encounter-complete.json](requests/encounter-complete.json) | Завершение после PATCH, revision=2 |
| [ml-case.json](requests/ml-case.json) | Отдельный формат ML, неизменённая копия примера этапа 12 |

Пары diagnosis-*.json и diagnosis-*-hybrid.json в responses показывают фактические
два API. Saved-result/explanation/hybrid — одна последовательная сессия; их
получение не меняет завершённый снимок. ML-classification — результат замороженной
модели, а не вновь обученной.

[api-session.ps1](api-session.ps1) выполняет последовательность на уже запущенном
локальном приложении и **создаёт учебные записи**. Не запускайте его на иной БД,
которую не собирались пополнять; он не удаляет историю автоматически.
Проверка документации вместо этого использует изолированное in-memory хранилище.

Каждый PATCH/завершение в реальном клиенте должен использовать актуальную revision
из предыдущего ответа; зафиксированные числа файлов подходят только данной
последовательности. Не подставляйте сохранённые демонстрационные UUID как реальные.
