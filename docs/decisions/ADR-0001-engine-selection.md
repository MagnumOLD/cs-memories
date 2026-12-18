# ADR-0001: Выбор базового движка

- **Статус:** предложено, решение не принято
- **Дата:** 2026-12-18
- **Контекст:** этап I — Фундамент игры

## Контекст и требования

Counter-Strike: Memories должна быть самостоятельной игрой, способной работать с оригинальным GoldSrc-содержимым и сохранять механику Counter-Strike 1.6. При этом проекту потребуется существенно более современная графическая система.

Кандидат должен оцениваться по следующим критериям:
- совместимость с GoldSrc BSP, MDL, WAD и другими необходимыми форматами;
- возможность запуска Counter-Strike game logic и необходимых ресурсов;
- поддержка Windows 10/11 и современного оборудования;
- доступность и расширяемость исходного кода;
- возможность заменить или существенно модернизировать renderer;
- пригодность для локальной игры, ботов и сетевого режима;
- активность сопровождения, лицензия и юридические ограничения.

## Рассматриваемые варианты

### Xash3D FWGS

Основной кандидат на клиентскую GoldSrc-совместимую основу.

Преимущества для проверки:
- ориентирован на совместимость с Half-Life/GoldSrc;
- имеет открытый исходный код;
- поддерживает несколько платформ и графических backend;
- предоставляет основу для загрузки оригинальных форматов ресурсов.

Неизвестные и риски:
- фактическая совместимость с нужной версией Counter-Strike и её игровым модулем;
- объём изменений, необходимых для современного рендерера;
- возможности и ограничения текущего OpenGL renderer;
- совместимость с выбранной серверной и игровой логикой;
- юридические условия включения и распространения производных компонентов.

### ReGameDLL_CS и ReHLDS

Могут рассматриваться как отдельные компоненты игровой логики и серверной части. Они не заменяют клиентский графический движок. Их совместимость с выбранным клиентом и нужными игровыми сценариями необходимо подтвердить тестами.

### Собственная реализация

Даёт больше свободы, но означает существенно больший объём работ по GoldSrc-совместимости, игровым форматам, логике, сетевому взаимодействию и инструментам. Не выбирать этот путь без доказанной технической необходимости.

## План проверки

1. Зафиксировать актуальные исходники и лицензии кандидатов.
2. Собрать чистую upstream-версию на целевой платформе.
3. Проверить загрузку оригинальных GoldSrc-карт, текстур и моделей.
4. Проверить запуск Counter-Strike game logic и базовые игровые сценарии.
5. Изучить точки расширения renderer и оценить объём модернизации.
6. Проверить ввод, звук и сетевую совместимость.
7. Проверить взаимодействие с возможными серверными и bot-компонентами.
8. Сравнить результаты и принять решение отдельным обновлением этого ADR.

## Решение

Пока не принято. Xash3D FWGS остаётся главным кандидатом для практической проверки, но не объявляется окончательной основой проекта до получения воспроизводимых результатов.

## Последствия

До принятия решения не следует:
- копировать крупные объёмы исходного кода кандидатов в репозиторий;
- привязывать структуру всего проекта к неподтверждённым API;
- объявлять совместимость с оригинальной CS 1.6 доказанной;
- включать оригинальные ресурсы Valve в распространяемые сборки без проверки прав.


## Предварительные результаты проверки (2026-12-18)

По актуальным официальным материалам:

- Xash3D FWGS позиционируется как движок для совместимости с Half-Life Engine и расширения GoldSrc. В README перечислены OpenGL, GLESv1, GLESv2 и software renderer. Само наличие этих backend не означает наличия современного PBR renderer или Vulkan backend.
- В README Xash3D указана сборка через Waf. Для Windows на x86 по умолчанию собирается 32-битный вариант; при выборе 64-bit engine игровые библиотеки также требуется пересобирать.
- В описании релиза ReGameDLL_CS указано добавление 64-bit support для использования с Xash3D FWGS. Это делает связку технически интересной, но не заменяет проверку конкретных игровых сценариев.
- ReHLDS описывается как улучшенная реализация HLDS для dedicated server. Это серверный компонент, а не замена клиентскому движку или renderer.

Официальные источники:
- [Xash3D FWGS README](https://github.com/FWGS/xash3d-fwgs/blob/master/README.md)
- [Xash3D FWGS releases](https://github.com/FWGS/xash3d-fwgs/releases)
- [ReGameDLL_CS releases](https://github.com/rehlds/ReGameDLL_CS/releases)
- [ReHLDS repository](https://github.com/rehlds/ReHLDS)

## Текущая оценка

Xash3D FWGS остаётся главным кандидатом на клиентскую основу. ReGameDLL_CS рассматривается как кандидат для игровой логики, в том числе с перспективой 64-bit сборки. ReHLDS рассматривается отдельно для dedicated server.

Решение всё ещё **не принято**. Следующий обязательный шаг — практическая сборка чистых исходников и проверка загрузки Counter-Strike, карт, моделей и игрового модуля. До этих тестов совместимость связки не считается доказанной.


## Зафиксированная upstream-версия и проверка сборки

На 2026-12-18 ветка `master` официального Xash3D FWGS указывает на commit:

- Repository: `FWGS/xash3d-fwgs`
- Commit: `8bf7e770d8ca5d78392c5f7543dfbbd4a390ad3c`
- Commit message: `ref: null: simulate textures being loaded (only checks if imagelib parsed them successfully, doesn't store RGBA data)`

В исходном `wscript` подтверждены:
- ключ `-8 / --64bits` включает 64-bit target;
- для MSVC при этом выбирается target `x64`;
- без `-8` Windows x86/x64 host может собирать 32-bit target по умолчанию для совместимости.

Официальный Windows CI-скрипт upstream использует SDL2 Visual C++ development package, Waf configure/build/install и добавляет `-8` для `amd64`.

В этом репозитории добавлен workflow:
- `.github/workflows/engine-probe.yml`
- Windows x64 на GitHub-hosted runner;
- checkout Xash3D по фиксированному commit SHA с recursive submodules;
- SDL2 development package 2.32.10;
- Waf configure/build/install;
- изолированный build artifact.

Workflow — проверка сборки upstream-движка, а не доказательство совместимости с Counter-Strike. Он пока не подтверждает запуск CS game DLL, загрузку наших карт, моделей, сетевые сценарии или работоспособность будущего renderer.

Ограничение текущей рабочей среды: локальный clone upstream выполнить не удалось из-за отсутствия DNS/network доступа к github.com. Поэтому практическая компиляция должна выполняться GitHub Actions runner; результат нужно проверить по фактическому статусу job и build artifact.

## Следующая техническая проверка

После успешной сборки upstream:
1. проверить, какие клиентские и серверные бинарники реально получены;
2. определить совместимую версию ReGameDLL_CS и способ её сборки под ту же архитектуру;
3. получить законно установленный набор CS 1.6 ресурсов как внешний локальный тестовый input, не коммитить его;
4. проверить запуск клиента и загрузку `de_dust2`;
5. проверить игровые DLL, модели, текстуры, звук и базовый матч;
6. только после этого решить, остаётся ли Xash3D основой проекта.


## Результат первой сборки клиента и уточнение архитектуры GameDLL (2026-12-18)

### Xash3D FWGS

Workflow `.github/workflows/engine-probe.yml` успешно собрал закреплённый upstream commit `8bf7e770d8ca5d78392c5f7543dfbbd4a390ad3c` под Windows x64. Все шаги checkout, submodules, configure, build, install и upload завершились успешно.

Опубликован артефакт `xash3d-fwgs-windows-x64` (23,4 MB, artifact ID `17262988934`). В архиве присутствуют:
- `xash3d.exe`;
- `xash.dll`;
- `ref_gl.dll`;
- `menu.dll`;
- `filesystem_stdio.dll`;
- `mdldec.exe` и `xrcon-tui.exe`;
- `valve/extras.pk3`.

Это подтверждает компиляцию и получение клиентских бинарников, но ещё не подтверждает запуск полноценной игры, загрузку Counter-Strike game DLL или совместимость ресурсов. Запуск с реальными ресурсами остаётся отдельной проверкой.

### ReGameDLL_CS: важное ограничение Windows x64

Проверен официальный tag `5.30.0.814`:
- `msvc/ReGameDLL.sln` и `regamedll/msvc/ReGameDLL.vcxproj` содержат только конфигурации `Win32`, не `x64`;
- корневой `CMakeLists.txt` явно завершает конфигурацию ошибкой на Windows;
- параметр `XASH_COMPAT=ON` в CMake включает Xash3D ABI, 64-bit ABI и специальную схему именования библиотек, но этот CMake-путь ориентирован на POSIX-платформы.

Следовательно, релизное примечание о 64-bit support для Xash3D FWGS само по себе **не доказывает наличие Windows x64 GameDLL**. Не следует помещать 32-bit `mp.dll` рядом с 64-bit клиентом и объявлять связку совместимой.

### Следующий воспроизводимый тест

Добавлен workflow `.github/workflows/regamedll-probe.yml` с двумя независимыми проверками на официальном tag `5.30.0.814`:
1. Windows Win32: сборка upstream unit-test target, запуск тестов и сборка Release `mp.dll`.
2. Linux x64: сборка с `XASH_COMPAT=ON`, проверка ELF64/x86-64 и ожидаемого имени `cs_amd64.so`.

Оба артефакта предназначены для проверки своих платформенных ABI и не взаимозаменяемы. Результаты workflow нужно получить до следующего архитектурного решения.

### Текущий вывод

Xash3D FWGS доказал, что его Windows x64 клиент собирается. ReGameDLL_CS имеет отдельный Linux x64 Xash3D-совместимый путь и традиционный Windows Win32 путь. **Единая Windows x64 связка пока не подтверждена.** Нужно отдельно исследовать варианты получения совместимой Windows x64 GameDLL или пересмотреть архитектурный выбор до реализации графического рендерера.


## Результаты ReGameDLL compatibility probe (2026-12-18, run #6)

GitHub Actions run [50383808431](https://github.com/MagnumOLD/cs-memories/actions/runs/50383808431) завершился успешной сборкой обеих целевых библиотек:

- **Windows Win32:** `regamedll/msvc/ReGameDLL.vcxproj`, Release, MSVC v143. Компиляция и линковка прошли с 0 ошибками; получен `mp.dll`. PE COFF Machine проверен как `0x014C` (x86). Артефакт `regamedll-cs-windows-win32`, ID `17265785507`.
- **Linux x64:** CMake с `XASH_COMPAT=ON`; получен `cs_amd64.so`. `file` и `readelf` подтвердили ELF64 / x86-64. Артефакт `regamedll-cs-linux-x64-xash`, ID `17264588180`.

Первоначальный сбой Windows после успешной компиляции был вызван не DLL, а попыткой вызвать `dumpbin.exe`, отсутствующий в PATH. Проверка заменена на чтение PE-заголовка непосредственно из файла. В последующем запуске она прошла. В логе Windows остались три предупреждения C4101 о неиспользуемой локальной переменной `flRndSound` в upstream `ggrenade.cpp`; ошибок компиляции нет. Linux-компилятор также выводит предупреждения о скрытых виртуальных методах; сборка и проверки завершились успешно.

Первый запуск также выявил несовместимость выбранных для теста архитектур: ранее собранный Windows-клиент Xash3D был x64, а штатный Windows-проект ReGameDLL на этом tag предоставляет только Win32. Смешивать эти бинарники в одном процессе нельзя.

Для устранения этого препятствия добавлен отдельный job `build-xash3d-windows-win32` в `engine-probe.yml`. Он использует MSVC x86, SDL2 Visual C++ package и явный Waf ключ `-4`, затем проверяет PE machine каждого установленного EXE/DLL. Run [50384088619](https://github.com/MagnumOLD/cs-memories/actions/runs/50384088619) запущен; его результат необходимо проверить отдельно.

## Ограничения, которые остаются открытыми

1. Успешная компиляция и совпадение x86 архитектуры ещё не доказывают, что Xash3D загрузит эту конкретную ReGameDLL.
2. Требуется проверить экспортируемые точки входа, загрузку `cstrike` и запуск с легально полученными локальными ресурсами CS 1.6.
3. Для Linux x64 собрана GameDLL, но парный Linux x64 клиент Xash3D и runtime-проверка пока отсутствуют.
4. Для Windows x64 GameDLL на этом upstream tag штатной конфигурации не найдено; не следует пытаться использовать Win32 DLL с x64 клиентом.
5. Предупреждения компилятора upstream зафиксированы отдельно от ошибок: они не блокируют сборку и не являются доказанной причиной проблем совместимости.

Следующий критерий успешного этапа — не просто зелёные jobs, а запуск одной архитектурно согласованной пары Xash3D + ReGameDLL и подтверждённая загрузка игрового модуля.


## Addendum: Windows Win32 compatibility results (2026-12-18)

This addendum supersedes the earlier pending-status notes above for the Windows Win32 build pair.

- Xash3D FWGS Windows x64 and Win32 builds both completed successfully in [engine run 50384088619](https://github.com/MagnumOLD/cs-memories/actions/runs/50384088619).
- ReGameDLL_CS Windows Win32 and Linux x64 Xash3D-ABI builds both completed successfully in [GameDLL run 50384399701](https://github.com/MagnumOLD/cs-memories/actions/runs/50384399701).
- The Windows GameDLL PE validation confirmed the required exports `GiveFnptrsToDll`, `GetEntityAPI`, and `GetNewDLLFunctions`.
- The two Windows Win32 artifacts were assembled and independently validated in [package run 50385689140](https://github.com/MagnumOLD/cs-memories/actions/runs/50385689140). Artifact `cs-memories-win32-compatibility-probe` (ID `17266156398`) contains the x86 client and `cstrike/dlls/mp.dll`. Local PE inspection confirmed the expected x86 architecture and required exports.

The Windows x86 pair is now build- and package-validated. It is **not yet runtime-validated**: Xash3D has not yet been observed loading this GameDLL, and no Counter-Strike match has been started. The engine selection therefore remains provisional.

A Linux x64 Xash3D build job has now been added alongside the Windows jobs so it can be paired with the already successful Linux x64 ReGameDLL artifact. Its result is pending at the time of this addendum.


## Дополнительный результат: Windows Win32 engine + GameDLL (2026-12-18)

Два независимых workflow завершились успешно:
- Xash3D Windows x64 и Win32: https://github.com/MagnumOLD/cs-memories/actions/runs/50384088619 — оба job success; Win32 job проверяет архитектуру каждого установленного EXE/DLL.
- ReGameDLL_CS Windows Win32 и Linux x64: https://github.com/MagnumOLD/cs-memories/actions/runs/50384399701 — оба job success; Windows проверяет PE32, x86 machine и обязательные GoldSrc exports GiveFnptrsToDll, GetEntityAPI, GetNewDLLFunctions.

Скачанные артефакты проверены повторно локальным анализом PE-заголовков. Xash3D Win32 содержит xash3d.exe, xash.dll, ref_gl.dll, menu.dll, filesystem_stdio.dll, vgui.dll, утилиты и valve/extras.pk3; все PE-бинарники имеют machine 0x014C. ReGameDLL содержит cstrike/dlls/mp.dll, также x86.

В engine-probe.yml добавлена сборка ReGameDLL в Win32 job Xash3D и включение cstrike/dlls/mp.dll в общий артефакт. После завершения этого CI run появится единый архитектурно согласованный пакет. Даже его успешная сборка не заменит runtime-проверку загрузки GameDLL и запуска матча с легально полученными ресурсами CS 1.6.

Решение о выборе движка пока не принято. Главный открытый риск — реальная загрузка и совместимость игровой DLL, а также объём работ по модернизации renderer.


## Параллельная сборка согласованных платформенных пакетов (2026-12-19)

Workflow `.github/workflows/engine-probe.yml` объединяет в одном запуске три независимых направления:

- Windows x64: Xash3D FWGS client и engine tests;
- Windows Win32: Xash3D FWGS, GameDLL ReGameDLL_CS той же архитектуры, engine tests и PE-проверка;
- Linux x64: Xash3D FWGS, GameDLL ReGameDLL_CS с `XASH_COMPAT=ON`, engine tests и ELF-проверка.

Windows Win32 и Linux x64 GameDLL теперь собираются рядом с соответствующими клиентами в одном job и попадают в единый платформенный artifact. Отдельные package workflows выполняют структурную и архитектурную проверку этих комплектов. Это исключает ручное смешивание результатов разных запусков.

Полная матрица [run 50387723386](https://github.com/MagnumOLD/cs-memories/actions/runs/50387723386) на момент записи ещё выполняла компиляцию. Успешный runtime запуск, загрузка GameDLL и старт матча по-прежнему не подтверждены.


## Обновление результатов матрицы сборки (2026-12-19)

Полный matrix run [50389428423](https://github.com/MagnumOLD/cs-memories/actions/runs/50389428423) завершился успешно на всех трёх job:

- Windows Win32: Xash3D FWGS, engine tests, ReGameDLL_CS Win32, проверка PE x86 и упаковка согласованной пары.
- Windows x64: Xash3D FWGS client и engine tests.
- Linux x64: Xash3D FWGS, engine tests, ReGameDLL_CS с `XASH_COMPAT=ON`, проверка ELF64/x86-64.

Это подтверждает воспроизводимую сборку трёх платформенных конфигураций на закреплённых upstream версиях. Это **не** подтверждает runtime-запуск клиента с GameDLL, загрузку утверждённого `de_dust2`, полноценный матч или пригодность текущего renderer для графики нового поколения. Решение о движке остаётся предварительным до runtime-проверок и отдельного renderer feasibility assessment.
