# Руководство разработчика и передача проекта

Проверенная платформа — Windows x64, Python 3.13.3. Фактические версии и границы
совместимости — [testing.md](testing.md). Не устанавливайте новые версии вместо
зафиксированных без повторной проверки PySWIP, HermiT и joblib.

## Установка

В новом каталоге с исходниками, без переноса чужой .venv:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
# Необязательно для приложения, необходимо для браузерных тестов:
.\.venv\Scripts\python.exe -m pip install -r requirements-ui.txt
.\.venv\Scripts\python.exe -m pip check
```

requirements.txt фиксирует основные библиотеки; lock — зафиксированный набор их
транзитивных зависимостей. Браузерные зависимости ставятся отдельно через
requirements-ui.txt; его транзитивный UI-набор не полностью включён в основной lock.
Для офлайн-установки предварительно подготовьте совместимый wheelhouse и установщики
SWI-Prolog/Java/Chrome на машине подготовки; наличие такого набора в проекте не
заявляется. Пример команд — [offline-audit.md](offline-audit.md). Уже установленное
приложение не требует скачивания пакетов при запуске. Установка на новой машине
полностью без предварительно подготовленных пакетов не проверена.

При отказе ensurepip во временном системном каталоге можно задать TEMP/TMP внутри
рабочей .tmp в текущем терминале; это локальное решение проблемы окружения, не
обязательная настройка всех компьютеров. Не переносите системные каталоги удалением.

## SWI-Prolog и PySWIP

Сначала установите 64-разрядный SWI-Prolog; официальная ссылка проверенной версии
сохранена в [environment-stage1.md](environment-stage1.md). На машине передачи
используйте совместимый установщик, не старый пользовательский junction из отчёта.

Проверен SWI-Prolog 11.0.2 x64 в C:\Tools\swipl, путь без кириллицы. Для текущего
PowerShell (поправьте путь под фактическую установку):

```powershell
$env:PATH = 'C:\Tools\swipl\bin;' + $env:PATH
$env:SWI_HOME_DIR = 'C:\Tools\swipl'
$env:LIBSWIPL_PATH = 'C:\Tools\swipl\bin\libswipl.dll'
swipl --version
.\.venv\Scripts\python.exe -c "from pyswip import Prolog; print(list(Prolog().query('X is 2 + 3')))"
```

После изменения пользовательских переменных откройте новый терминал/перезапустите
IDE. Нативная разрядность Python/SWI должна совпадать. Не переписывайте Windows
registry/junction по образцу исторического ремонта окружения этапа 1: это описание
той установки, не универсальная инструкция новой машине.

## Java, Protégé, OWL

Установите/распакуйте официальный Protégé Desktop 5.6.9 с bundled JRE; ссылка
на официальный релиз — в [отчёте окружения](environment-stage1.md). Пример ниже
использует фактическое размещение в LOCALAPPDATA\Programs\Protege-5.6.9;
для другого размещения измените путь к launcher, а не файлы знаний.

Встроенный HermiT Owlready2 проверен с Java 8u503 и Java 11.0.25 из Protégé 5.6.9.
Protégé использует свой JRE; системную Java для него переустанавливать не требуется.
Java нужна для reasoner, не для HTML-просмотра готового OWL.

```powershell
java -version
.\.venv\Scripts\python.exe -m services.ontology --reason
$owlUri = ([Uri](Join-Path $PWD 'ontology/infectious-diseases.owl')).AbsoluteUri
& "$env:LOCALAPPDATA\Programs\Protege-5.6.9\Protege.exe" $owlUri
```

Обычный Windows-путь launcher ранее не разбирал корректно, используйте file: URI.
В редакторе не заменяйте основной источник знаний: OWL — производный артефакт.
Явная регенерация после согласованного изменения Prolog:

```powershell
.\.venv\Scripts\python.exe -m services.ontology --build --reason
```

Эта команда перезаписывает OWL, поэтому для простого чтения не используйте --build.
HermiT выполняется программно; не выдавайте скриншот открытия Protégé за reasoner-прогон.

## Запуск и конфигурация

```powershell
.\.venv\Scripts\python.exe -m flask --app app init-db
# Необязательные три вымышленные карточки; повтор не перезаписывает существующие:
.\.venv\Scripts\python.exe -m flask --app app seed-demo
.\.venv\Scripts\python.exe app.py
```

init-db не удаляет данные. check-db только проверяет соединение, при отсутствии
файла создаёт пустой файл, не предметные таблицы. Схема ставится и лениво через API.
Сервер — 127.0.0.1:5000, debug=False; завершение Ctrl+C. Не запускайте несколько
старых экземпляров на одном порту. Смена файлов .pl требует перезапуска процесса.

Config: DATABASE=BASE_DIR/instance/application.sqlite3,
KNOWLEDGE_DIR=BASE_DIR/knowledge, MAX_CONTENT_LENGTH=1 MiB,
TRUSTED_HOSTS=[localhost,127.0.0.1]. create_app(test_config) позволяет переопределять
эти значения в тестах. Автоматического чтения произвольных переменных .env код не
реализует; SWI использует свои переменные окружения. Пути не зависят от cwd приложения,
но приведённые shell-команды рассчитаны на запуск из корня проекта.

## Проверки

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp .tmp/pytest-manual
swipl -q -s tests/api_bridge.pl -g "consult('tests/inference.pl'),consult('tests/knowledge_base.pl'),consult('tests/environment.pl'),run_tests" -t halt
# Полный аудит и Chrome с ограничением сети, отдельный каталог протоколов:
.\.venv\Scripts\python.exe tests/stage14_audit.py --phase repeat --browser
# Проверка актуальности документации и примеров в изолированной БД:
.\.venv\Scripts\python.exe tests/documentation_stage15.py
# При необходимости полный повтор Python/PL-Unit с протоколами этапа 15:
.\.venv\Scripts\python.exe tests/documentation_stage15.py --regression
```

Браузерные тесты используют установленный Google Chrome, не скачивают браузер
автоматически. Windows-песочница агента требовала разрешённого доступа к временным
каталогам и запуску Chrome; это ограничение среды аудита, не новое требование
пользовательской установки. Старые stage*-скрипты сохраняют исторические пути
протоколов; для нового полного прогона предпочтителен stage14_audit --phase repeat.

## ML и гибрид

Для чтения модели/классификации не нужен Prolog; используйте доверенные артефакты
и совпадающую версию sklearn. JSON ML-случая отличается от DiagnosisInput:

```powershell
.\.venv\Scripts\python.exe -m services.ml --case docs/examples/requests/ml-case.json
```

Явные **изменяющие артефакты** команды доступны, но не нужны для передачи и обычной
демонстрации: `python -m services.ml --generate --train` пересоздаёт датасет,
переобучает модели и графики; `tests/compare_hybrid_stage13.py` пересчитывает
сравнительный отчёт. Запускайте их только в согласованном эксперименте, не ради
замены низкой Accuracy. Не загружайте присланные пользователем joblib/pickle.

## Изменения и обслуживание

Следуйте AGENTS.md. Не редактируйте медицинскую логику без проверки источника и
согласованного этапа. Новые правила требуют PL-Unit и граничных сценариев.
При изменении API обновляйте [api.md](api.md), реестр маршрутов и примеры;
при изменении схемы — миграционный план, версию и диаграмму. Не исправляйте
повреждённую рабочую БД её удалением. Завершённые снимки неизменяемы.

`documentation_stage15.py --generate` регенерирует справочные маршруты/поля,
JSON-запросы и копии иллюстраций; без флага он сверяет их с кодом и выполняет
примеры в памяти. После будущего согласованного изменения кода baseline нужно
обновлять осознанно, а не обходить проверку неизменности. Штатный runtime не
должен импортировать этот документирующий скрипт.

Передача: исходники, requirements*, ontology, synthetic data/ml и доверенные
артефакты, docs и tests. Не передавайте .venv, .tmp, логи с приватными данными и
рабочую instance как обязательную часть дистрибутива. Установщики/wheelhouse —
отдельно подготовленные компоненты. Источники и ограничения — [limitations.md](limitations.md).
