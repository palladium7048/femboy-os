# HANDOFF — читай это первым

Состояние на 06.12.2026. Проект **Femboy OS**: дистрибутив на NixOS (flake, x86_64, UEFI),
темы в пастельно-фиолетовой палитре, ассистент и учитель **Nixi**. Язык общения с владельцем —
русский. Владелец просил работать автономно, без промежуточных отчётов, пока он сам не остановит.

## Что это и где что лежит

| Путь | Что |
|---|---|
| `flake.nix` | конфигурации `femboy-gnome/-cosmic/-caelestia/-iso`, пакеты `iso artwork nekobox welcome installer nixi`, devShell |
| `modules/` | `common` (система), `desktops` (набор окружений), `theme` (GNOME dconf), `welcome`, `maintenance` (`femboy-update`, `femboy-desktop`), `nixi` (служба `femboy-agentd`, опция `femboy.nixi.enable`) |
| `profiles/` | `gnome`, `cosmic`, `caelestia`, `iso` (Live + Calamares + polkit-правило установщика) |
| `installer/`, `packages/installer.nix` | Calamares-брендинг, патч upstream-модуля `nixos`, копирование проекта в `/etc/nixos/femboy-os` |
| `apps/welcome` | GTK4-приветствие (Live: кнопка «Установить»; в списке есть Nixi) |
| `apps/nixi/nixi/` | **Nixi**: `config` `broker` `providers` `images` `agent` `server` `client` `learn` `cli` `gui` + `courses/*.json` |
| `assets/nixi/` | `faces/` (31), `poses/` (11), `manifest.json`; `assets/nixi-source/` — исходные листы (в установщик не попадают) |
| `scripts/` | `femboy-update.sh`, `slice-nixi.py` (нарезка стикер-листа; нужен venv с pillow/numpy/scipy) |
| `tests/` | юнит-тесты, GUI-смоки, прогон установщика и загрузка ISO в QEMU |
| `docs/` | `architecture.md` (решения), `project-journal.md` (история) |

## Что сделано и проверено

- **Nixi** — демон (Unix-сокет 0600, проверка uid пира), CLI `nixi`, окно `femboy-nixi` (чат / учёба / настройки,
  маскот меняет лицо по состоянию). Провайдеры: `openai-compat` (любой Chat Completions, в т.ч. прокси),
  `anthropic`, `claude-code`, `codex`. Картинки: `/images/generations`. Секреты: `~/.config/femboy-os/*.key` (600) или env.
- **Брокер** (`broker.py`) — единственный путь модели к ПК: allow/confirm/deny, журнал `audit.jsonl`,
  откат записей (`nixi undo`), очистка окружения команд, `run_privileged` только через `pkexec` и всегда с вопросом.
  Это защитные слои на шаблонах, **не песочница** — не обещать обратного.
- **Обучение** — 4 курса (Linux, Femboy OS изнутри + разработка под нашу систему, Python, Rust), 24 урока, 118 упражнений.
  Валидатор загрузки требует, чтобы эталонный ответ принимался шаблонами. Команды из ответов никогда не исполняются.
  Только русский текст.
- **Тесты**: `python3 -m unittest tests.test_installer tests.test_nixi` → 82 теста, все проходят.
  GUI-смоки Nixi и Welcome проходят (`tests/run-nixi-gui-smoke.sh <Xvfb>`, `tests/run-gui-smoke.sh`).
- **Сборка**: `nix flake check --no-build` проходит; реально собираются профили
  Caelestia, Installer и App Center. Финальный арт согласован, но ISO пока не
  собирается: сначала проверяется обновление уже установленной системы.
- **Реальная загрузка**: ISO грузится в QEMU+KVM+OVMF в GNOME Live за ~30 с, Welcome стартует сам,
  Nixi есть в доке и в Welcome (`tests/run-iso-boot.sh`, скриншоты в `build/previews/boot`).
- **Текущий носитель**: запись USB в этой итерации не выполнялась. Старые
  записи о `/dev/sda` и хэшах относятся к историческим сборкам и не являются
  доказательством актуальности текущего образа.
- **Очистка хоста**: по разрешению владельца удалены Ollama с моделями и Prism Launcher со сборками;
  Happ не трогался, исходники проекта сохранены.
- **FurrOS** (ориентир, который назвал владелец) изучен только как идея: проект приостановлен из-за проверки
  лицензий (ядро CachyOS, арт, шрифты). Код и арт оттуда **не брать**.

## НЕ сделано / не проверено (по приоритету)

1. ~~Запуск установщика в Live~~ — **подтверждено** (06.12 на ISO с polkit-исправлением): в живой системе
   `pkaction` показывает действие `org.femboyos.installer` с путём на нашу обёртку `calamares` и `allow_gui`,
   `pkcheck` отвечает `yes` без пароля для `wheel`, а `pkexec calamares` из сессии GNOME открывает окно
   «Добро пожаловать в установщик Femboy OS · Lavender» (скриншот в `build/previews/serial/installer2.png`).
   Установка до конца не проходилась (см. п. 2).
2. **Полная установка** (виртуальный диск в QEMU → перезагрузка → первый вход) ни разу не выполнялась.
   `tests/generate-install-fixtures.py` проверяет только генерацию конфигурации.
3. **Тур GNOME, иконка Nixi и визуальная полировка установщика исправлены в исходниках**.
   Они войдут в следующий ISO после согласования ASCII-арта; полная установка на виртуальный диск
   всё ещё не проходилась.
4. **Служба `femboy-agentd`** в живой системе не запускалась (проверен только бинарь из store). Песочные опции systemd
   сознательно не включены, чтобы не сломать `pkexec`.
5. **Реальные провайдеры не пробовались** (только фейковый HTTP-сервер и подмена процессов). `claude -p` и `codex exec`
   флаги сверены по `--help` версий 2.1.336 / 0.154.0. `claude-code` и `codex` в систему не включены (unfree) —
   пользователь ставит сам. Картинки с настоящим сервисом не генерировались.
6. **Флешка**: новая запись не выполнялась. Любая будущая запись требует снова проверить `lsblk` и
   подтвердить устройство у владельца.
7. **COSMIC** пока не загружался на реальном железе. **Caelestia** уже реально собирался; загрузка
   на реальном железе не проверена. Для них установщик не добавляет
   upstream-блоки рабочего стола (модуль не знает этих id) — всё держится на `common.nix` и профиле.
8. ~~Цветовые профили~~ — **сделано**: опция `femboy.theme.profile` (`modules/theme.nix`), `theme/tokens.json`
   (ключи `primary accent border gnomeAccent dark`), `/etc/femboy-os/theme.json` с блоком `selected`; применяется
   в dconf GNOME, Hyprland/hyprlock (`profiles/caelestia.nix`), Welcome и Nixi (`nixi/theme.py`, при ошибке чтения —
   откат на lavender). Проверка в Nix: `tests/theme-eval.nix`
   (`nix eval --impure --raw --expr 'import ./tests/theme-eval.nix { flake = builtins.getFlake (toString ./.); profile = "plum"; }'`).
   Не проверено: вид профилей кроме lavender и dark-lavender в живой сессии; акцент GNOME везде `purple`
   (в палитре GNOME нет сиреневого).
9. `femboy-gnome/-cosmic/-caelestia` собранные напрямую не содержат пользователя (он создаётся только установщиком).
10. Дополнительно: нет git-репозитория (flake копирует каталог целиком, включая `build/`; хэш ISO зависит от любого
    лишнего файла); тесты не подключены к `nix flake check`; английские строки в GUI Nixi неполные.

## Как тестировать ISO без мыши (надёжно)

`tests/iso_serial.py ISO QEMU КОМАНДЫ [--gui]` грузит ядро и initrd прямо из ISO (параметры берёт из `grub.cfg`),
выводит консоль в serial и выполняет построчно команды из файла прямо в госте; строка `@shot имя` снимает экран
в `build/previews/serial/`, `@wait N` ждёт. Без `--gui` дисплей-менеджер замаскирован (чистая консоль),
с `--gui` стартует GNOME. Готовый набор проверок: `tests/iso-selftest.txt`. Управление через монитор QEMU
мышью ненадёжно (в VM оно пропало) — пользуйтесь этим харнессом. `pkexec` не запускать из подоболочки
`( … &)`: «Refusing to render service to dead parents»; запускать `nohup pkexec … &` из живой оболочки.

Конфигурации УСТАНОВЛЕННОЙ системы проверяются так: `tests/generate-install-fixtures.py <main.py upstream> <каталог>`
(upstream — несобранный `modules/nixos/main.py` из `calamares-nixos-extensions.src`, лежащий не менее чем в 7 уровнях
вложенности) и `nix eval path:<каталог>/gnome/etc/nixos#nixosConfigurations.femboy.config.system.build.toplevel.drvPath`.
На 06.12 вычисляются все три профиля, включая Nixi.

## Грабли, на которые уже наступили

- **Диск**: корень 80 ГБ, при сборке ISO легко упирается в 100% (`No space left on device` в mksquashfs).
  Перед актуальной сборкой были удалены ссылка на старый `result-iso` и неиспользуемые Nix-пути; `nix-collect-garbage`
  освободил 12,6 ГиБ. После сборки оставалось 32 ГБ свободно. `result` (первый ISO, он на флешке) не трогали.
- **`pkill -f '<текст команды>'` убивает собственную оболочку** (шаблон совпадает с её командной строкой). Использовать
  `pkill -x <имя>` или PID. То же с `pgrep -f "nix build"` — всегда «находит» сам себя.
- Фоновые `cmd &` внутри цепочки `a && b && cmd &` уводят в фон всю цепочку — используйте `run_in_background`.
- `nix build`/`nix eval` на хосте нужен `NIX_CONFIG="experimental-features = nix-command flakes"`.
- Pillow/numpy/scipy на хосте нет: `python3 -m venv /tmp/nixi-venv && /tmp/nixi-venv/bin/pip install pillow numpy scipy`
  (только для `slice-nixi.py`).
- Xvfb для GUI-тестов: `/nix/store/*xorg-server-*/bin/Xvfb` (есть в store; в PATH нет). QEMU/OVMF/xdotool:
  `build/test-tools/` (симлинк в store, это GC-корень).
- GTK-снимок окна пустой, если сделать его в том же такте, что и изменение интерфейса — разводить по шагам
  (см. `tests/nixi_gui_smoke.py`).
- Слипшиеся стикеры в листе (три сидячие позы, две головы) не режутся — пропускаются; не «чинить» ручной нарезкой
  без проверки глазами.
- Расширение `.desktop` и `FBO_ARTWORK`: GUI Nixi ищет арт в `$FBO_ARTWORK/femboy-os/nixi`, затем в репозитории.

## Как быстро убедиться, что всё на месте

```sh
cd /home/palladium7048/Work/femboy-os
python3 -m unittest tests.test_installer tests.test_nixi          # 81 OK
export NIX_CONFIG="experimental-features = nix-command flakes"
nix flake check --no-build                                        # all checks passed
nix build .#nixi --no-link --print-out-paths
tests/run-nixi-gui-smoke.sh /nix/store/<…>-xorg-server-<…>/bin/Xvfb
```

## Правила работы с владельцем

- Отвечать по-русски, коротко. Он разрешил действовать без вмешательства, но **запись на USB** и удаление его
  данных — только после явного подтверждения устройства.
- Не создавать лишних планов и документов; обновлять `docs/project-journal.md` по итогам работы.
- Честно отделять «проверено» от «не проверено» (см. списки выше).
