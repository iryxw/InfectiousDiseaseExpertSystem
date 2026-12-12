# Этап 11. OWL-онтология

Дата проверки: 10 декабря 2026 года. Онтология создана из существующих знаний Prolog,
загружена Owlready2 и Protégé Desktop 5.6.9, проверена HermiT. Диагностические
алгоритмы, факты и правила в `knowledge/` не изменены. Следующий этап не начат.

## Архитектура и воспроизводимость

`knowledge/facts.pl` остаётся источником медицинских знаний. `ontology/export.pl`
подключает существующие `rules.pl` и `semantic_network.pl`, формирует JSON справочных
узлов и связей, а также существующих проверенных стадий и инкубационных периодов.
Файл экспорта не загружается диагностическим движком и не содержит новых медицинских
фактов. Прямой, обратный и продукционный диагностический вывод не переносится в OWL.

`services/ontology.py` генерирует RDF/XML через Owlready2. Зафиксированный результат —
`ontology/infectious-diseases.owl`. При открытии веб-раздела он читается локально,
без Java, Prolog, внешних импортов и изменений SQLite. Каждое чтение использует
собственный `World`, закрываемый после использования. HermiT запускается только
явно из Python/CLI, результаты вывода не записываются поверх исходного OWL.

IRI онтологии: `https://example.org/infectious-disease-expert-system/ontology`.
Это стабильное пространство имён, а не адрес сетевого сервиса. IRI экземпляра
строится как `…/ontology#disease:influenza`: `type:local_id` точно совпадает с ID
семантической сети, `local_id` совпадает с атомом Prolog. Стадии имеют ID
`disease_stage:pertussis_catarrhal` и аналогичные. Русские подписи — `rdfs:label@ru`.

Метаданные `knowledgeSHA256` и `knowledgeVersion` фиксируют исходную базу. Текущий
отпечаток: `741183710af99406afc7f947d80c185953e5b75b16faab8d5ca4ed903ab2c370`.
При изменении Prolog нужно явно пересоздать OWL и повторить проверки; автоматической
синхронизации редактирования OWL обратно в Prolog нет.

## Классы, свойства и ограничения

Иерархия: `owl:Thing → Entity →` двенадцать запрошенных классов `Patient`, `Symptom`,
`Disease`, `DiseaseGroup`, `Pathogen`, `LaboratoryTest`, `TestResult`, `Treatment`,
`Contraindication`, `ChronicCondition`, `DiseaseStage`, `Examination`, а также
`SymptomObservation`. Последний отделяет наблюдение с выраженностью/длительностью
от общего справочного понятия симптома. Все 13 непосредственных подклассов `Entity`
попарно несовместимы одной аксиомой `AllDisjointClasses`. Это различие ролей модели:
болезнь не является симптомом, пациент — видом исследования и т. п.

Группы заболеваний и конкретные болезни являются экземплярами, их принадлежность
не заменяется наследованием классов. Подтипы справочных симптомов также связываются
отношением экземпляров, не смешиваются с `rdfs:subClassOf`.

| Object Property | Domain | Range | Inverse |
|---|---|---|---|
| hasSymptom | Disease ∪ SymptomObservation | Symptom | isSymptomOf |
| causedBy | Disease | Pathogen | causes |
| belongsToGroup | Disease | DiseaseGroup | hasMember |
| detectedBy | Disease | LaboratoryTest | investigates |
| hasChronicCondition | Patient | ChronicCondition | isChronicConditionOf |
| hasContraindication | Treatment | Contraindication | restrictsTreatment |
| hasStage | Disease | DiseaseStage | isStageOf |
| hasTestResult | Examination | TestResult | isTestResultOf |
| hasTreatment | Disease | Treatment | isTreatmentReferenceFor |
| hasChronicRisk | Disease | ChronicCondition | isRiskFor |
| symptomSubtypeOf | Symptom | Symptom | hasSymptomSubtype |

Дополнительное `hasChronicRisk` сохраняет значение `condition_risk/5`: фактор риска
болезни не превращается в хронический анамнез пациента. Контекст обязательных условий
риска сохраняется в аннотации связи. `detectedBy` означает исходную релевантность
исследования с аналитами и ролью; универсального правила подтверждения диагноза нет.
`hasSymptom` для болезни означает справочный профиль, не обязательный симптом каждого
пациента. Для клинических наблюдений подготовлен отдельный класс; импорт пациентских
карточек, отрицательных/неизвестных наблюдений в онтологию на этом этапе не выполняется.

| Data Property | Domain | Range | Значение |
|---|---|---|---|
| name | Entity | xsd:string | Подпись; в Python `display_name`, чтобы не затенять встроенный `name` |
| age | Patient | xsd:integer | Полных лет; данных пациентов в OWL нет |
| sex | Patient | xsd:string | Схема без вымышленных значений |
| severity | SymptomObservation | xsd:string | Выраженность конкретного наблюдения |
| duration | SymptomObservation | xsd:decimal | Часы; неизвестность не кодируется нулём |
| incubationPeriod | Disease | xsd:string | Исходные часы, вид интервала и конечное событие |
| resultValue | TestResult | xsd:string | Значение с контекстом результата, без числовой интерпретации |
| referenceRange | TestResult | xsd:string | Референс конкретной лаборатории, универсальные нормы не введены |

Owlready2 `float` сериализуется как `xsd:decimal` в данном файле. Инкубационные периоды
сохранены строками вида `hours(72,96); reported_median_interval; endpoint=…`,
чтобы не смешать диапазон, медианный интервал и приблизительную точку. Исходная
структура и источник также находятся в аннотации аксиомы.

Три универсальных ограничения: `Disease ⊑ causedBy only Pathogen`,
`Disease ⊑ hasStage only DiseaseStage`, `Examination ⊑ hasTestResult only TestResult`.
Они закрепляют типизацию связей. Нет минимальных/точных кардинальностей, обязательных
симптомов, единственного возбудителя, функциональности групп, транзитивных медицинских
цепочек, закрытия списка значений или SWRL-правил. Пустая информация остаётся
неизвестной в семантике открытого мира. Domain/range в OWL выводят типы, а не заменяют
валидацию пользовательского ввода. Проверки возраста и клинического контекста
остаются в существующем прикладном слое.

## Источники и статистика

Каждая исходная связь получает аннотацию OWL-аксиомы `evidence` с JSON исходной записи:
предикат, assertion ID, статус, источники (ID, заголовок, URL, locator), условия,
аналит, роль, стадия и учебный вес, если они присутствуют в Prolog. Параллельные
утверждения между теми же объектами сохраняются отдельными значениями аннотации.
Членство в группе и подтип симптома помечены `structural`, не получают вымышленных
медицинских источников. Узловые атрибуты сохраняются в `prologMetadata`.

| Показатель | Количество |
|---|---:|
| Собственные классы | 14 |
| Объектные свойства, включая обратные | 22 |
| Свойства данных | 8 |
| Экземпляры | 119 |
| Болезни / симптомы / возбудители | 15 / 40 / 14 |
| Группы / анализы / хронические состояния | 5 / 15 / 10 |
| Справочные виды лечения / противопоказания / стадии | 10 / 5 / 5 |
| Исходные утверждения семантической сети | 194 |
| Дополнительные утверждения о стадиях / инкубации | 5 / 15 |
| Пациенты / обследования / результаты / наблюдения | 0 / 0 / 0 / 0 |
| Внешние импорты / SWRL-правила | 0 / 0 |

Protégé показывает 15 классов, учитывая `owl:Thing`; Owlready2 считает 14 собственных.
В обзоре Protégé: 1064 аксиомы, 538 логических аксиом, 168 деклараций.
Полный протокол и примеры сохранены в
[ontology-verification.json](screenshots/stage11/ontology-verification.json).

## HermiT, окружение и Protégé

Python **3.13.3**, Owlready2 **0.51**. Реальный встроенный HermiT Owlready2 успешно
выполнил классификацию и вывод свойств с обеими Java:

- Oracle Java **1.8.0_503**, 64 bit, системная команда `java`;
- Temurin OpenJDK **11.0.25+9**, 64 bit, `jre/bin/java.exe` из Protégé 5.6.9.

В обоих случаях `consistent=true`, `unsatisfiable_classes=[]`. Отдельные pytest
проверяют вывод `Disease` из domain `causedBy` для синтетического объекта без
заранее заданного типа, обратное свойство `causes`, согласованность болезни без
записанных симптомов. Намеренное присвоение гриппу несовместимого типа `Symptom`
обнаружено HermiT как `OwlReadyInconsistentOntologyError`. Все тестовые изменения
выполняются в отдельных мирах в памяти и не сохраняются в OWL.

Файл действительно открыт в **Protégé Desktop 5.6.9** с его встроенной Java 11.
Визуально проверены метрики, аннотации, отсутствие импортов и корректная кириллица.
CLI launcher не принимает обычный Windows-путь: первая попытка дала
`URISyntaxException`. Корректный запуск выполняется с экранированным `file:` URI:

```powershell
$owlUri = ([Uri](Join-Path $PWD 'ontology/infectious-diseases.owl')).AbsoluteUri
& "$env:LOCALAPPDATA\Programs\Protege-5.6.9\Protege.exe" $owlUri
```

Скриншот: [Protégé — открытая онтология](screenshots/stage11/protege-1.png).
HermiT проверялся программно через Owlready2; снимок Protégé не выдаётся за запуск
reasoner в GUI. Настройки автообновления установленного Protégé не менялись:
при первом запуске редактор самостоятельно проверял обновления. Онтология не имеет
сетевых импортов; для её загрузки обновления не требуются. Полный запрет сетевых
соединений Java/Protégé на уровне ОС в этом этапе не проверялся.

## Сервис и примеры запросов

```python
from services.ontology import OntologyService

service = OntologyService()
try:
    onto = service.ontology
    print(service.statistics())
    print(service.entities("class", "Disease"))  # Disease, DiseaseGroup, DiseaseStage
    print(service.entities("object_property", "causedBy"))
    print(service.entities("data_property", "age"))
    print(service.entities("individual", "disease:influenza"))  # свойства и evidence
    flu = onto["disease:influenza"]
    print(onto.causedBy[flu])  # pathogen:influenza_viruses
    print(onto.hasSymptom[flu])
    print(list(onto.Disease.instances()))  # 15
    print(service.reason())  # требует локальную Java, меняет только World в памяти
finally:
    service.close()
```

Поиск регистронезависимый по названию или стабильному ID; пустой запрос показывает
все сущности выбранного типа, неизвестный текст — пустой список. Неизвестный тип,
нестроковый или слишком длинный запрос вызывает `ValueError`. Пользовательский текст
не исполняется как Prolog, SPARQL или Python.

## Веб-интерфейс

`/ontology`: локальный просмотр классов с родителями/ограничениями и disjoint,
объектных свойств с domain/range/inverse, свойств данных и экземпляров с источниками.
Фильтры `kind=class|object_property|data_property|individual`, `q` до 200 символов.
Контекст утверждения раскрывается отдельно; ссылки источников открываются с
`noopener noreferrer`. Ввод экранируется Jinja. Неизвестные/повторные параметры
дают 422, недоступный или повреждённый OWL — 503 с предложением повторить загрузку.
`/ontology/download` отдаёт фиксированный OWL как вложение. Все маршруты только GET.

Скриншоты, просмотренные после генерации:

- [Грипп и источники](screenshots/stage11/01-influenza.png);
- [Классы](screenshots/stage11/02-classes.png);
- [Domain, range и inverse](screenshots/stage11/03-property.png);
- [Мобильный экран](screenshots/stage11/04-mobile.png).

## Проверки и команды

```powershell
# Пересоздать OWL из Prolog, загрузить и проверить HermiT:
.\.venv\Scripts\python.exe -m services.ontology --build --reason
# Только читать существующий OWL (без Prolog и Java):
.\.venv\Scripts\python.exe -m services.ontology
# Сохранить отчёт HermiT с Java 8 и Java 11 установленного Protégé:
.\.venv\Scripts\python.exe tests/verify_ontology_stage11.py
# Все pytest и прежние PL-Unit, с протоколами и кодами завершения:
.\.venv\Scripts\python.exe tests/run_stage11_checks.py
# Браузер и скриншоты, включая сценарии этапа 8:
.\.venv\Scripts\python.exe tests/ui_stage11.py
```

Python: **207 passed**, включая все **191** прежних и **16** новых случаев.
PL-Unit: **127/127 passed**. Протоколы:
[pytest.log](screenshots/stage11/pytest.log), [plunit.log](screenshots/stage11/plunit.log),
[коды завершения](screenshots/stage11/test-results.json).
Проверены загрузка и повторная генерация OWL, иерархия, disjoint, все основные
domain/range/inverse, свойства данных, ограничения, совпадение 194 утверждений
и их источников с Prolog, стадии, инкубация, поиск и независимость миров,
реальный вывод/противоречие HermiT, экранирование HTML, пустой/длинный ввод,
ошибочные параметры, повреждённый OWL и скачивание.

Браузер: Chrome **158.0.8127.108**, Playwright **1.65.3**, 1440×1000 и 390×844.
Проверены поиск, классы, свойства, источники, отсутствие совпадений, мобильная
компоновка без горизонтального переполнения; сохранённое обследование не меняется.
Протокол: [verification.json](screenshots/stage11/verification.json).
Дополнительно повторены все браузерные сценарии этапов 8–10; результаты отдельно в
[regression-stage10/verification.json](screenshots/stage11/regression-stage10/verification.json).
Ошибок `pageerror` нет. Использовалась временная SQLite только с вымышленными данными.

Первые запуски выявили ограничение временных каталогов pytest в Windows-песочнице,
а в браузерном сценарии — необходимость выбирать болезнь по точному ID, возвращаться
к экрану диагностики после callback и уточнить селекторы вложенных `summary`.
Финальные проверки выполнены после исправлений, с доступом к временным каталогам
и локальному Chrome. Верификатор OWL запускался с Python audit hook, блокирующим
внешние Python-соединения; дочерние JVM этим hook не контролируются.

## Изменённые файлы и ограничения

Созданы `ontology/export.pl`, `ontology/infectious-diseases.owl`,
`services/ontology.py`, `templates/ontology.html`, `static/css/ontology.css`,
`tests/test_ontology.py`, `tests/ui_stage11.py`, `tests/verify_ontology_stage11.py`,
`tests/run_stage11_checks.py`, `tests/capture_protege_stage11.py`, этот отчёт,
скриншоты и протоколы в `docs/screenshots/stage11/`.

Изменены `web.py`, `templates/base.html`, `tests/test_app.py`, `README.md`.
`AGENTS.md`, `Kursovoy_otchet.docx` и `knowledge/` не изменены. Контрольные суммы
двух защищённых файлов совпадают с протоколом предыдущего офлайн-аудита.
Новых зависимостей нет, коммиты и отправка кода не выполнялись.

Онтология — справочная проекция выбранных отношений, не полный экспорт каждого
предиката. Она не включает сезонность, диагностические правила, историю пациентов,
референсные значения лабораторий и назначения. Классы клинических записей и их
свойства подготовлены как схема. Это намеренные границы этапа: отсутствие записей
не заполняется придуманными сведениями. Логическая согласованность OWL не является
клинической валидацией знаний или доказательством безопасности лечения.
