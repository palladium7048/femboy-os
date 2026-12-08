<div align="center">

<img src="assets/brand/femboy-os.svg" alt="Femboy OS" width="170">

# Femboy OS

### Нежный Linux-дистрибутив для тех, кто любит, когда система выглядит как дома

NixOS · Lavender UI · GNOME · COSMIC · Caelestia · Plasma · Nixi

<p>
  <img src="https://img.shields.io/badge/status-experimental-bb9af7?style=for-the-badge" alt="Experimental">
  <img src="https://img.shields.io/badge/NixOS-27.05-7eb6ff?style=for-the-badge&logo=nixos&logoColor=white" alt="NixOS 27.05">
  <img src="https://img.shields.io/badge/theme-dark%20lavender-c9a7eb?style=for-the-badge" alt="Dark lavender theme">
</p>

<p>
  <a href="#что-внутри">Возможности</a> ·
  <a href="#скриншоты">Скриншоты</a> ·
  <a href="#быстрый-старт">Быстрый старт</a> ·
  <a href="docs/architecture.md">Архитектура</a>
</p>

</div>

<p align="center">
  <img src="docs/screenshots/desktop.png" alt="Рабочий стол Femboy OS" width="92%">
</p>

> Femboy OS — это экспериментальный NixOS-дистрибутив с единым Material 3-inspired
> языком, фиолетовой базовой палитрой и несколькими рабочими окружениями.

## Что внутри

| | Возможность | Зачем это нужно |
|---|---|---|
| ✦ | **Единый lavender-дизайн** | GTK, Qt, терминал, установщик и приложения говорят на одном визуальном языке |
| ◈ | **Несколько окружений** | GNOME, COSMIC, Plasma Wayland и Caelestia можно установить вместе и выбирать через GDM |
| ◇ | **Nixi** | Локальный ассистент, учитель Linux, курсы, журнал действий и безопасный брокер инструментов |
| ◎ | **Понятный установщик** | Отдельный выбор окружения, пакетов, репозиториев и тематических наборов |
| ↻ | **Обновление без нового ISO** | Установленная система собирает новую NixOS-генерацию и умеет откатываться |
| ▦ | **Nix-подход** | Воспроизводимые конфигурации, поколения системы и прозрачные изменения |

## Скриншоты

<div align="center">
  <img src="docs/screenshots/welcome.png" alt="Welcome в Femboy OS" width="48%">
  <img src="docs/screenshots/installer.png" alt="Установщик Femboy OS" width="48%">
</div>

<div align="center">
  <img src="docs/screenshots/nixi-chat.png" alt="Чат Nixi" width="48%">
  <img src="docs/screenshots/nixi-learn.png" alt="Учёба с Nixi" width="48%">
</div>

<p align="center">
  <sub>Скриншоты из текущей сборки проекта. Интерфейс ещё развивается вместе с дистрибутивом.</sub>
</p>

## Профили

- `femboy-gnome` — GNOME на Wayland.
- `femboy-cosmic` — COSMIC на Wayland.
- `femboy-caelestia` — Hyprland + Quickshell/Caelestia.
- `femboy-iso` — первый Live-образ с GNOME и Calamares.

Доступные цветовые профили: `lavender`, `lilac`, `orchid`, `periwinkle`,
`wisteria`, `plum`, `dark-lavender`, `rose`, `sky`, `mint`, `peach`, `berry`
и `midnight`. Все варианты сохраняют пастельный характер. Выбор — в
`configuration.nix`:

```nix
femboy.theme.profile = "plum";
```

Профиль меняет акцент и схему GNOME, общие GTK/Qt-переменные, рамки
Hyprland/hyprlock, фон, цвета Welcome и Nixi. Профиль экспортируется также в
`/etc/femboy-os/cosmic-theme.json` и `caelestia-theme.json`. Неизвестное имя
отклоняется при сборке.

После установки можно держать несколько окружений одновременно: GDM показывает
GNOME, COSMIC, Plasma Wayland и Hyprland/Caelestia в меню сессий. Управление
делается без ручного редактирования Nix:

```sh
sudo femboy-desktop list
sudo femboy-desktop add plasma6
sudo femboy-desktop remove cosmic
sudo femboy-desktop only caelestia
sudo femboy-desktop sessions
```

`add` доустанавливает окружение, `remove` убирает его из следующей генерации,
а `only` оставляет один профиль. Caelestia остаётся shell-профилем поверх
Hyprland, а не отдельным display manager.

## Быстрый старт

Проверка flake:

```sh
nix flake check
```

Сборка конфигурации без переключения текущей системы:

```sh
nix build .#nixosConfigurations.femboy-gnome.config.system.build.toplevel
nix build .#nixosConfigurations.femboy-cosmic.config.system.build.toplevel
nix build .#nixosConfigurations.femboy-caelestia.config.system.build.toplevel
nix build .#nixosConfigurations.femboy-iso.config.system.build.isoImage
```

Проверка железа после загрузки:

```sh
femboy-doctor
```

Резервная копия личных файлов и конфигурации:

```sh
femboy-backup /run/media/$USER/drive/femboy-backups
```

Приложения ставятся из Nixpkgs. Если нужного пакета нет, можно передать
Flatpak ID как запасной вариант:

```sh
femboy-app-install package-name org.example.FlatpakId
```

Для реальной установки нужно заменить `hardware-configuration.nix` в
`hosts/femboy/` на файл, созданный установщиком NixOS, и изменить имя
пользователя/пароль в общей конфигурации.

## Nixi — ассистент и учитель

Nixi — встроенная помощница (`femboy-nixi`, `nixi`, Super+N в Caelestia).

- **Подключение**: любой OpenAI-совместимый API (в том числе прокси), Anthropic,
  Claude Code или Codex. Настройка — вкладка «Настройки» или `nixi setup`.
  Ключи лежат в `~/.config/femboy-os/*.key` с правами 600, не в Nix store.
- **Действия на компьютере** идут только через брокер инструментов: безопасное
  чтение — сразу, изменения — после подтверждения (режим `ask`) или сами
  (режим `auto`). Root у модели нет; опасное (обновление системы, удаление
  поколений, перезагрузка, `pkexec`) всегда спрашивает, форматирование дисков
  запрещено всегда. Журнал: `nixi audit`, откат записей файлов: `nixi undo`.
- **Картинки**: `nixi image "…"` или инструмент `generate_image` через любой
  совместимый `/images/generations` эндпоинт.
- **Учёба** в стиле Duolingo (`nixi learn`, вкладка «Учёба»): 4 курса — Linux,
  Femboy OS изнутри (включая разработку именно под нашу систему), Python и
  Rust. XP, серия дней, повторение ошибок. Ответы с командами только
  сверяются с шаблоном и никогда не выполняются.

Подробности и границы безопасности — в [docs/architecture.md](docs/architecture.md).

Арт Nixi: `assets/nixi/faces` (31 эмоция), `assets/nixi/poses` (11 поз),
`assets/nixi/manifest.json`; исходные листы — `assets/nixi-source`, нарезка —
`scripts/slice-nixi.py`.

## Тесты

```sh
python3 -m unittest tests.test_installer tests.test_nixi
tests/run-nixi-gui-smoke.sh /path/to/Xvfb   # рендер окна Nixi в build/previews/nixi
```

Проверка установщика под Xvfb:

```sh
nix build .#installer --no-link --print-out-paths
bash tests/run-installer-smoke.sh /nix/store/<installer> /path/to/Xvfb
```

## Обновление установленной системы

Обновлятор сначала собирает отдельный кандидат и не переключает систему сам.
Без настроенного источника он использует текущие `/etc/nixos` и
`/etc/nixos/femboy-os`:

```sh
sudo femboy-update build
sudo femboy-update switch       # после проверки diff-closures, ответить yes
sudo femboy-update rollback     # откат к предыдущему поколению
```

Чтобы обновлять код дистрибутива из Git, один раз укажи URL репозитория:

```sh
sudo femboy-update source https://example.org/femboy-os.git
sudo femboy-update build
sudo femboy-update switch
```

Проверить или убрать источник можно командами `sudo femboy-update source` и
`sudo femboy-update source clear`. URL проверяется через `git ls-remote`; при
ошибке сборка не начинается. ISO для такого обновления не нужен: установленная
система собирает и активирует новую NixOS-генерацию сама.

## Статус

Версия 0.3 — рабочий прототип. `nix flake check --no-build`, 82 Python-теста,
реальные сборки профилей GNOME, COSMIC, Caelestia и Plasma, Installer и App Center проходят. Полная установка
на реальное железо и загрузка всех окружений пока не подтверждены. Финальный
арт согласован; ISO пока отложен до проверки обновления из установленной
системы и полного runtime-аудита.

Архитектурные решения собраны в [docs/architecture.md](docs/architecture.md).
