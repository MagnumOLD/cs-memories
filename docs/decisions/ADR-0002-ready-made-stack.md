# ADR-0002: Выбор конкретной готовой CS 1.6/Xash3D-связки

- **Статус:** принято как базовая upstream-связка для интеграции и runtime-приёмки; полная игровая приёмка ещё не пройдена
- **Дата:** 2026-12-19
- **Заменяет:** открытый вопрос о конкретных версиях в ADR-0001
- **Целевая платформа первого релиза и интеграции:** только Windows 10/11 x64 (AMD64)
- **Дополнительные платформы:** отсутствуют; Linux, Win32/x86 и ARM64 не входят в первый релиз

## Решение

Для Counter-Strike: Memories выбирается официальный upstream-набор **Xash3D FWGS + FWGS CS16Client**, с серверной GameDLL и ботами, которые собираются самим CS16Client из закреплённых submodules. Игровые ресурсы `valve/` и `cstrike/` берутся из легальной установки Counter-Strike 1.6 пользователя и не включаются в публичный пакет.

Не подменять внутреннюю GameDLL из CS16Client произвольным бинарником ReGameDLL_CS. В выбранной версии CS16Client серверная часть собирается из закреплённого submodule `Vladislav4KZ/ReGameDLL_CS`; этот конкретный commit является частью согласованной конфигурации.

## Зафиксированные версии

### Xash3D FWGS

- Repository: https://github.com/FWGS/xash3d-fwgs
- Commit: `3b2c686c2b434a54b44a46108dc47ea29606cc7b`
- Commit date: 2026-12-17
- Continuous release tag: `continuous`, build number `4278`
- Release: https://github.com/FWGS/xash3d-fwgs/releases/tag/continuous
- Windows x64 asset: `xash3d-fwgs-win32-amd64.7z`
- Windows x64 SHA-256: `c11dc8c8d9f07c7d00ec222b642bc855775e20ee316f0bce1f18f44aaf46caf3`
- Successful upstream CI: https://github.com/FWGS/xash3d-fwgs/actions/runs/50185960003
  - Windows amd64 job: success.
  - Linux amd64 job: success.
  - Release upload: success.

The upstream branch subsequently moved to `8bf7e770d8ca5d78392c5f7543dfbbd4a390ad3c`, but its 2026-12-18 workflow run did not publish a new release. For the first reproducible integration baseline, use the exact commit and assets above; update only through a separately tested version change.

### CS16Client

- Repository: https://github.com/FWGS/cs16-client
- Commit: `95d69f01dfb117605fe0d5e002f592247bf0875f`
- Commit date: 2026-12-16
- Continuous release tag: `continuous`
- Release: https://github.com/FWGS/cs16-client/releases/tag/continuous
- Windows x64 asset: `CS16Client-Windows-x64.zip`
- Windows x64 SHA-256: `05f2be6011dc9b817239dd04e1de68f33d5a7917217f0532635ac143186d81d0`
- Upstream CI: https://github.com/FWGS/cs16-client/actions/runs/49841363922
  - Windows amd64 job: success.
  - Linux amd64 job: success.
  - The overall run was not fully green because the separate Windows x86 job failed; that does not invalidate the successful amd64 jobs, but Windows x86 is not selected.

The CS16Client repository's README currently contains an outdated generic Windows-X86 download link. Use the actual Windows x64 asset listed in the continuous release, not that stale link.

### CS16Client submodules at the pinned commit

The recursive Git tree for the pinned client commit records:

| Component | Repository | Pinned commit |
|---|---|---|
| ReGameDLL_CS | https://github.com/Vladislav4KZ/ReGameDLL_CS | `29594522d2426af66cf18f9e5a0f4b3aee21bd95` |
| YaPB | https://github.com/yapb/yapb | `9cb17cce58ef1b10fdfb5bf5daa5ef27de837f0b` |
| mainui_cpp | https://github.com/FWGS/mainui_cpp | `6d1691e13dee869382ccf44dd031712400e57a76` |
| MiniUTL | https://github.com/FWGS/MiniUTL | `261460a7889a576c2b98fbc4c240a4e1d21b431d` |

The ReGameDLL submodule is a maintained fork of the upstream ReGameDLL_CS project, not the `rehlds/ReGameDLL_CS` repository's current HEAD. Keep this exact submodule for the initial integration; replacing it is a separate compatibility decision.

CS16Client's CMake configuration enables `BUILD_CLIENT`, `BUILD_MAINUI` and `BUILD_SERVER` by default. The server build adds YaPB and ReGameDLL_CS, and the non-Android package generation creates `extras.pk3`. This is a source/build-configuration finding; the exact contents and runtime behaviour of the downloaded archive still require local package inspection and runtime acceptance.

## Почему выбран этот вариант

1. Это официальный upstream CS16Client, а не случайная сторонняя перепаковка. У него есть готовые desktop artifacts for Windows x64.
2. У Xash3D FWGS есть готовые engine artifacts тех же архитектур, а соответствующие upstream CI jobs завершились успешно.
3. CS16Client реализует именно клиент Counter-Strike 1.6, а не временный HLSDK renderer harness и не Half-Life client.
4. Клиентский репозиторий уже фиксирует ReGameDLL_CS, YaPB, главное меню и дополнительные игровые ресурсы как submodules/части сборки. Это снижает риск собрать несовместимые компоненты вручную.
5. Схема с отдельным получением оригинальных игровых каталогов соответствует требованиям лицензирования и сохраняет оригинальные файлы пользователя без модификации.

## Рассмотренные альтернативы

### Отдельная сборка cppcrafter/cs16-xash3d-android

https://github.com/cppcrafter/cs16-xash3d-android

Это полезный пример воспроизводимого Android arm64 bundle: репозиторий фиксирует upstream commits и выпускает два APK. Однако он ориентирован только на Android arm64, содержит собственные патчи гироскопа/VR/меню и использует более ранние pinned commits. Для основного Windows x64 пакета Counter-Strike: Memories он не подходит. Его патчи не переносить автоматически.

### ReGameDLL_CS / ReHLDS без CS16Client

ReGameDLL_CS — серверная GameDLL, а ReHLDS — dedicated-server engine. Они не предоставляют полноценный клиент с renderer, HUD, меню и вводом. Это не замена выбранной клиентской связке.

### Оригинальный Valve client module

Оригинальный клиентский модуль остаётся важным эталоном поведения и ресурсов, но прежняя диагностика в проекте выявила сбой его инициализации в текущем Xash3D runtime. Поскольку CS16Client является готовой CS 1.6-клиентской реализацией, запуск именно оригинального бинарника не является обязательным условием интеграции.

## Архитектура и ограничения

- Первый целевой комплект — **Windows x64**: использовать только x64 engine и x64 client/GameDLL; не смешивать Win32 и x64 DLL.
- Другие платформы не входят в первый релиз: Linux, Windows x86/Win32 и ARM64 не поддерживаются.
- Не загружать и не использовать Linux или Windows x86 artifacts в составе целевого пакета.
- CS16Client — reverse-engineered client implementation, а не оригинальный Valve `client.dll`. Его совместимость не означает бинарную идентичность или доказанное совпадение каждого кадра/события с оригиналом.
- Оригинальные `valve/` и `cstrike/` должны поступать из легальной установки CS 1.6. Не коммитить их и не включать в публичные релизы без отдельного правового основания.
- Xash3D FWGS распространяется под GPLv3-or-later; CS16Client — GPLv2-or-later с указанным в его LICENSE linking exception; закреплённый ReGameDLL_CS fork — MIT. Перед распространением итогового бинарного пакета требуется полный аудит лицензий всех транзитивных зависимостей и сохранение обязательных notices/source offers.
- У Xash3D и CS16Client есть официальный upstream; сторонние repacks не использовать как основу. Xash3D README отдельно предупреждает о рисках неофициальных сборок.

## Что подтверждено и что ещё не подтверждено

**Подтверждено документами, исходниками, release metadata и CI:**
- существуют опубликованные Windows x64 artifacts обоих основных компонентов;
- выбранные x64 jobs Xash3D и CS16Client завершились успешно на указанных CI runs;
- точные commits и client submodule SHAs закреплены;
- CS16Client build config включает client, main UI, server/GameDLL и YaPB build targets;
- клиент требует оригинальные `valve/` и `cstrike/` из Steam и не поставляет эти данные.

**Не подтверждено на данном этапе:**
- что выбранные engine и client artifacts уже совместно запущены в одном локальном пакете;
- что клиент загрузил утверждённый Dust2 и отобразил все оригинальные модели, текстуры, звуки и анимации;
- что HUD/VGUI, меню, покупка, экономика, раунды и scoreboard полностью соответствуют оригиналу;
- что локальный матч с ботами и сетевой матч прошли runtime-тест;
- что Windows x64 package contents проверены на отсутствие несовпадающих ABI/dependencies.

Следовательно, **Stage A (поиск, сравнение и выбор базовой связки) закрыт**. **Stage B (интеграция и runtime-приёмка) ещё не закрыт.**

## Следующий этап

1. Получить официальные pinned artifacts и проверить архивы, их структуру, хэши, архитектуру и зависимости.
2. Собрать чистую папку игры из Xash3D + CS16Client; подключить локальные оригинальные `valve/` и `cstrike/` без изменения исходной Steam-установки.
3. Запустить клиент на Windows x64, открыть меню и загрузить утверждённый `de_dust2`.
4. Проверить рендеринг карты, текстуры/WAD, модели игроков и оружия, анимации, звуки, HUD/VGUI, меню, ввод и управление.
5. Запустить локальный матч, проверить покупку, деньги, команды, раунды, scoreboard и ботов.
6. Проверить подключение второго клиента и сетевую игру.
7. Зафиксировать логи, скриншоты, результаты и все отклонения от оригинальной CS 1.6. Только после этого принимать решение о точечных изменениях upstream или собственных дополнениях.

Stage B не должен начинаться с переписывания клиента или GameDLL. Сначала собрать и проверить выбранную готовую связку.


## Обязательное платформенное ограничение (решение от 2026-12-19)

Первый релиз Counter-Strike: Memories и этап интеграции нацелены **исключительно на Windows 10/11 x64 (AMD64)**. Использовать только Windows x64 EXE/DLL и 64-битные runtime-зависимости. Win32/x86 и 32-битные зависимости запрещены; 32-битные Windows/процессоры не поддерживаются. ARM64 и Linux не входят в первый релиз.

Упоминания Linux artifacts выше относятся к результатам исторического upstream-исследования и не означают поддержку Linux проектом. Эти файлы не входят в целевой пакет. Аналогично, успешный или неуспешный CI для Windows x86 не влияет на решение: Win32 исключён из проекта. CI Counter-Strike: Memories должен собирать и проверять только Windows x64 для игрового пакета.

32-битное происхождение оригинальных игровых ресурсов (BSP, WAD, MDL, WAV и других данных) не является причиной отказываться от них или запускать 32-битный процесс: эти ресурсы остаются допустимыми в 64-битной игре при совместимости форматов.


## Уточнение решения пользователя — 2026-12-19

Это ADR фиксирует исследованные upstream-версии Xash3D FWGS и CS16Client, но не подтверждает, что их самостоятельное объединение является найденной ранее готовой связкой, которую пользователь утвердил как основу проекта.

Пользователь подтвердил отдельное и приоритетное решение: использовать именно найденную готовую рабочую связку CS 1.6 целиком, как единый комплект. Не заменять её отдельно скачанными/собранными компонентами из этого ADR. До восстановления точного источника и состава найденного комплекта pins, artifacts и runtime-тесты, описанные выше, остаются исследовательскими результатами и не закрывают интеграцию утверждённой основы.

**Статус этого ADR в части выбора основы уточнён:** upstream-кандидат сохранён для справки; он не является окончательным выбором готового комплекта. Следующее действие — восстановить точный источник утверждённой связки и оформить его отдельным проверяемым решением.
