# Параллельные рабочие потоки Counter-Strike: Memories

Документ фиксирует одновременные направления разработки, их границы, зависимости и проверяемые результаты. Это рабочая схема выполнения, а не утверждение, что перечисленные функции уже реализованы.

## Общие правила

- Все направления работают параллельно, если нет реальной технической зависимости.
- Блокировка одного направления не останавливает остальные.
- Исходные ресурсы и эталонные данные неизменяемы; результаты создаются отдельно.
- Любая новая геометрия, текстура или модель должна иметь связь с оригиналом и проверяемый критерий соответствия.
- Не смешивать архитектуры бинарников: клиент и GameDLL в одном пакете должны иметь согласованный ABI.
- Сначала автоматические структурные проверки, затем визуальная проверка и запуск в движке.
- Не включать проприетарные игровые ресурсы и производные без подтверждённого основания для распространения.
- Изменения интегрируются небольшими независимыми коммитами, но проверяются пакетами по завершении логической задачи.

## Потоки разработки

### Runtime gate — updated 2026-12-19

- Dedicated-server map initialization passed with the correctly staged official app 90 Counter-Strike tree: Xash3D opened the pinned ReGameDLL `cs_amd64.so`, opened the approved `de_dust2.bsp`, spawned the map, started the 4-player server and reported `level loaded` in [Run 83](https://github.com/MagnumOLD/cs-memories/actions/runs/50427320025).
- The old 142 missing model/sprite paths from Run 48 were a staging defect: the workflow had not copied `hlds/cstrike` into the runtime root. With the full official `cstrike` tree staged, the temporary client log enumerates the original player, weapon and sprite assets; no missing-model messages were observed in that render log.
- A disposable x64 client module built from pinned [FWGS/hlsdk-portable](https://github.com/FWGS/hlsdk-portable/tree/b562490665c48d273f352d62228577cd003c4d92) initialized OpenGL 4.6 Compatibility, loaded Dust2 and connected to the local server. It is a CI-only generic Half-Life client, not the original CS client; it reports unsupported CS-specific HUD messages (Money, RoundTime, ScoreAttrib, etc.). Screenshot validation is being hardened in the follow-up run.
- The original 32-bit CS client module from the official staging content opens under the pinned i386 Xash3D runtime; OpenGL and VGUI initialize and Steam API/SDL dependencies resolve, but the client crashes during `HUD_Init` in `BuyPresetManager::Reset / KeyValues::operator new`; GDB confirms the `keyvalues()` result is null (`EAX=0` at dereference). This is a KeyValues interface initialization/compatibility failure, not a missing-library failure. The i386 crash evidence is included in Run 86 artifacts. The original x64 CS client module is not present.
- The static collision-hull audit and exact source-hash-locked baseline passed in Run 86: 8,321 clipnodes, 2,149 referenced collision planes, 43 models, and model roots for hulls 1–3. A new point-in-expanded-hull test then checked all 40 CT/T spawn origins: hull 1 and hull 2 both returned `CONTENTS_EMPTY` for every spawn (0 solid spawns); the CI gate passed in Run 93. These checks protect the collision graph and spawn placement, but do not prove movement, jumping, crouching, navigation or line-of-sight.
- The full asset-pipeline suite passed 107 tests on Python 3.11, 3.12 and 3.13 across Windows and Linux in [Run 246](https://github.com/MagnumOLD/cs-memories/actions/runs/50428818739).


### 1. Текстуры и материалы

**Задача:** построить каталог оригинальных текстур Dust2 и основу для неразрушающей модернизации.

Работы:
- сверить все BSP texture slots с WAD-каталогами; (выполнено: 29/29 matched, 5 226/5 226 external face references resolved, zero missing/dimension conflicts);
- зафиксировать approved baseline SHA-256 и сравнивать CT/T spawn positions, bombsite/buyzone brush bounds и world extents с candidate BSP;
- определить фактические текстуры, которые использует карта, и частоту использования;
- построить read-only catalog с source/pixel SHA-256, alpha coverage, entropy, edge density и perceptual near-duplicate candidates;
- визуально проверить близкие варианты и не объединять текстуры по perceptual hash;
- группировать текстуры по назначению и визуальным семействам;
- сохранять palette, masked alpha, исходные пропорции и UV-смысл;
- создать манифесты происхождения, хэшей и критических деталей;
- подготовить процедуры сравнения исходника и производного материала.

Результаты:
- полный BSP↔WAD reconciliation report с per-texture face usage и WAD provenance;
- approved baseline gameplay invariant manifest и automated BSP gameplay audit;
- каталог текстур с dimensions, hashes, image metrics и источниками;
- отчёт по 28 cs_dust texture entries и визуально отмеченным graffiti/door/window/crate variants;
- семь source-hash-locked UV landmark manifests для graffiti, chalk marks и target variants SandRoadTgt/SandRoadTgtA/SandRoadTgtB;
- набор манифестов для первых выбранных материалов;
- визуальные сравнения без потери исходных landmarks.

Зависимости: WAD acquisition, exact-hash approved BSP acquisition, BSP↔WAD reconciliation и baseline self-audit выполнены. Следующий шаг — использовать per-face UV mappings для выбора поверхностей-кандидатов; сравнение candidate map потребует отдельного candidate BSP report.

### 2. Геометрия карты и адаптивная детализация

**Задача:** определить, где геометрия GoldSrc ограничивает качество изображения и где оправдано увеличение плотности полигонов.

Работы:
- разобрать BSP faces, vertices, edges, texinfo и UV;
- построить пространственные группы поверхностей и оценить их геометрическую сложность;
- выделить округлые, фасонные и силуэтно важные элементы;
- разделить render geometry, collision geometry и gameplay/reference geometry;
- определить правила LOD и бюджет детализации;
- проверять габариты, положение, силуэт и landmarks до/после модернизации.

Результаты:
- карта геометрической сложности Dust2;
- список поверхностей-кандидатов на детализацию с обоснованием;
- геометрические эталоны и автоматические отчёты сравнения;
- правила LOD и сохранения игрового масштаба.

Ограничение: совпадение bounds не считается доказательством совпадения поверхности. Для полного контроля силуэта и поверхности потребуется отдельная проверка mesh distance / silhouette overlap.

### 3. Визуальная идентичность и landmarks

**Задача:** не допустить, чтобы модернизация стирала узнаваемые детали оригинала.

Работы:
- фиксировать координаты трещин, сколов, царапин, пятен, потертостей и маркировок;
- вести пары reference/derivative и UV correspondence;
- сравнивать изображения с overlay и difference maps;
- проверять, что характерные детали не переместились, не исчезли и не стали неестественно контрастными;
- отдельно проверять крупные узнаваемые детали и мелкий износ.

Результаты:
- landmark manifests;
- BSP UV face matcher: для каждого landmark выдаёт face indices, repeat-tile offsets, UV overlap/coverage и world bounds; в approved Dust2 3 graffiti/chalk regions привязаны к 2 BSP faces, 2 region принадлежат unused slot, 7 — WAD-only assets;
- сравнительные изображения и отчёты;
- критерии приёмки материалов и моделей;
- перечень отклонений, требующих исправления.

Зависимости: может работать параллельно с каталогом текстур; конкретные landmark manifests привязываются к выбранным исходным ассетам.

### 4. Игровая геометрия и навигационные инварианты

**Задача:** сохранить соревновательную структуру Dust2 независимо от визуальных улучшений.

Работы:
- зафиксировать CT/T spawn points, bombsites, buy zones и важные entity;
- измерить ключевые проходы, проёмы, лестницы, укрытия и высоты;
- отделить визуальные изменения от collision/reference geometry;
- проверять, что изменения не блокируют маршруты, не создают новые прострелы и не меняют укрытия;
- подготовить регрессионные проверки геометрии и игровых entity.

Результаты:
- карта игровых контрольных точек;
- baseline entity inventory;
- проходы и укрытия с измеряемыми контрольными размерами;
- отчёт о совместимости каждой изменённой области.

Эталон: пользователь утвердил второй архив Dust2 как исходный baseline. Не заменять его сторонней сборкой.

### 5. Игровые модели, скелеты и анимации

**Задача:** подготовить инвентаризацию и проверку моделей CT/T, оружия и предметов.

Работы:
- каталогизировать MDL v10, embedded textures, bodyparts, meshes и UV;
- расширить разбор последовательностей, animation groups, controllers, attachments и hitboxes;
- сопоставлять скелет, пропорции, положение деталей и хитбоксы;
- сохранять характерные царапины, маркировки и износ на исходных местах;
- отделять render mesh от collision/hitbox данных.

Результаты:
- модельный asset inventory;
- отчёты по геометрии, скелетам, hitboxes и анимациям;
- проверки соответствия исходной модели и производной;
- список моделей для первого цикла модернизации.

Ограничение: текущий MDL geometry inspector уже декодирует bodyparts, meshes, triangle streams, UV, bone hierarchy и hitbox bounds, sequence descriptors, attachment transforms and compressed sequence-group-0 per-frame animation streams are decoded; external sequence-group payloads and external T.mdl pairing remain unresolved.

### 6. Рендерер и графическая архитектура

**Задача:** исследовать и построить современный графический путь, не выдавая возможности upstream Xash3D за уже готовые функции.

Работы:
- зафиксировать текущие точки расширения renderer Xash3D;
- оценить отдельный renderer backend и минимально инвазивную интеграцию;
- спроектировать материал-пайплайн: base color, normal, height, roughness/metalness там, где они оправданы;
- исследовать освещение, тени, AO, отражения, сглаживание и постобработку;
- определить fallback для старого GoldSrc-содержимого;
- создать измеримые GPU/CPU/frame-time тестовые сцены.

Результаты:
- renderer feasibility report с конкретными upstream точками интеграции; pinned-source API audit подтвердил `REF_API_VERSION 20`, `CL_RENDER_INTERFACE_VERSION 37`, lifecycle в `engine/client/dll_int/ref_common.c`, world/brush path в `ref/gl/gl_rsurf.c` и compatibility immediate-mode calls; shader prototype пока не реализован;
- draft material-sidecar schema/template с source hashes, PBR channels, color spaces, normal-map convention и legacy fallback;
- deterministic heuristic material-map generator; первый `-0csSandWall` starter pack 512×960 создан, но sidecar остаётся `in_progress`;
- архитектурная схема и ADR до крупных изменений;
- минимальный экспериментальный renderer path;
- сравнительные скриншоты и performance captures.

Предварительный renderer feasibility report создан: рекомендуется начать с необязательного shader path в project-owned fork OpenGL renderer, сохранив legacy fallback. Draft material-sidecar schema/template теперь фиксирует source hashes, PBR channels, color spaces, normal-map convention и legacy fallback. Это исследование архитектуры и data contract, не готовый renderer; upstream Xash3D FWGS сам по себе не считается PBR или Vulkan renderer. Ни одна новая графическая возможность не считается готовой без рабочего прототипа и проверки производительности.

### 7. Игровая логика и совместимость

**Задача:** подтвердить, что клиент, GameDLL и исходные ресурсы действительно образуют работающую игру.

Работы:
- проверять согласованность архитектур клиента и GameDLL;
- проверять GoldSrc exports и загрузку игровой библиотеки;
- подготовить runtime smoke tests загрузки карты и ресурсов;
- сверять движение, стрельбу, отдачу, разброс, коллизии и тайминги с оригиналом;
- проверять покупку, раунды, команды, бомбу и игровые события;
- отдельно исследовать ботов, LAN и dedicated-server путь.

Результаты:
- архитектурно согласованные платформенные пакеты;
- runtime smoke-test reports;
- categorized missing-client-asset inventory from actual runtime logs (142 unique paths in Run 48's incomplete CI staging);
- таблица подтверждённой/неподтверждённой совместимости;
- сценарии игровых регрессионных тестов.

Текущее подтверждение: Xash3D и ReGameDLL собираются для Windows Win32 и Linux x64; Windows x64 клиент также собирается. Структурная сборка не равна runtime-подтверждению загрузки DLL и полноценного матча.

### 8. Сборка, CI, тестирование и производительность

**Задача:** сделать каждое направление проверяемым и интегрируемым без ручного смешивания результатов.

Работы:
- поддерживать независимые CI jobs для движка, GameDLL, art pipeline и package validation;
- проверять архитектуру бинарников, exports, обязательные runtime files и структуру пакета;
- тестировать инструменты на Windows/Linux и нескольких версиях Python;
- добавлять regression tests на каждый найденный дефект;
- сохранять build artifacts и отчёты с понятным сроком хранения;
- позднее добавить FPS, frametime, input latency и resource-load benchmarks.

Результаты:
- воспроизводимые платформенные артефакты;
- зелёные матричные тесты;
- package manifests и compatibility reports;
- измеримые performance baselines.

## Расширенный пакет реализации (10 направлений)

Одновременно развиваются десять потоков: BSP/пространственная геометрия; текстуры и материалы; landmarks и визуальная идентичность; игровая геометрия и entity invariants; MDL mesh/skeleton; декодирование анимаций; renderer backend; runtime loading и GameDLL; performance instrumentation; CI/package/release. Это не десять последовательных задач: независимые инструменты, тесты и исследовательские прототипы реализуются одновременно, а результаты сходятся в общие manifests и integration gates.

Текущая фактическая база: BSP inspector выдаёт source SHA-256, face-to-texture UV mapping и entity inventory, face area/world bounds и brush-model bounds; approved Dust2 source audit сопоставил 29/29 WAD texture slots и 5 226 external face references, baseline self-audit passed; отдельный gameplay auditor сравнивает spawn points, bombsite/buyzone brush volumes и world extents с утверждённым baseline; source-side texture catalog строит image metrics и similarity review candidates; BSP UV landmark matcher связывает source UV regions с реальными BSP face mappings и repeat tiles; MDL inspector декодирует mesh/UV, skeleton, hitboxes, sequence descriptors, attachments и compressed sequence-group-0 per-frame animation tracks; geometry comparator проверяет габариты, кости, hitboxes, landmarks, attachments, sequence metadata и decoded per-frame position/rotation tracks (max/RMS error). Это структурные анализаторы, не замена runtime и визуальным проверкам.

## Очерёдность ближайших пакетов

Ниже — параллельные пакеты, а не последовательные этапы:

| Пакет | Потоки | Проверяемый результат |
|---|---|---|
| A. Dust2 source lock | 1, 2, 3, 4 | BSP↔WAD reconciliation, entity baseline, texture/UV catalog |
| B. Model foundation | 3, 5, 8 | MDL animation/attachment parser tests и расширенный geometry report |
| C. Renderer feasibility | 6, 7, 8 | карта upstream renderer extension points, прототипный план и build constraints |
| D. Runtime compatibility | 7, 8 | smoke-test harness и согласованные runtime package checks |
| E. Visual production setup | 1, 2, 3, 4, 5 | шаблоны manifests, landmark review и правила приёмки первых ассетов |

Пакеты A–E выполняются одновременно там, где нет прямой зависимости. Approved BSP теперь воспроизводимо извлекается по exact SHA-256 в CI, поэтому map-specific source audit больше не заблокирован; сравнение с модернизированным candidate BSP начнётся после появления candidate map.

## Контроль интеграции

Каждый пакет должен содержать:
1. исходные файлы и точные версии, на которых основана работа;
2. реализованные изменения;
3. автоматические тесты или воспроизводимую процедуру проверки;
4. ограничения и то, что пока не доказано;
5. ссылку на коммит и CI run.

Не считать документацию, успешную компиляцию или структурный анализ доказательством runtime-работоспособности. Не считать визуальное сходство доказательством сохранения игровой геометрии. Не считать совпадение имён текстур доказательством идентичности пикселей или прав на распространение.
