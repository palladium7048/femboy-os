import io.calamares.core 1.0
import io.calamares.ui 1.0

import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.3

Item {
    id: root
    width: parent ? parent.width : 900
    height: parent ? parent.height : 620

    readonly property color ink: "#f8f2ff"
    readonly property color muted: "#cbbbd8"
    readonly property color panel: "#211a2b"
    readonly property color panelRaised: "#2d2139"
    readonly property color accent: "#d8a8ff"
    readonly property color accentStrong: "#b878ed"
    property var selectedIds: config.packageChoice ? String(config.packageChoice).split(",") : ["repo-nixpkgs"]

    readonly property var categories: [
        { title: "Игры", icon: "◆", bundle: "bundle-gaming", packages: [
            { id: "steam", name: "Steam", description: "Игры, Proton и библиотека Steam" },
            { id: "lutris", name: "Lutris", description: "Запуск игр из разных магазинов" },
            { id: "heroic", name: "Heroic Games Launcher", description: "Epic, GOG и Amazon Games" },
            { id: "mangohud", name: "MangoHud", description: "FPS и телеметрия поверх игры" },
            { id: "protonup-qt", name: "ProtonUp-Qt", description: "Управление Proton-GE и Wine-GE" },
            { id: "prismlauncher", name: "Prism Launcher", description: "Удобный Minecraft launcher" }
        ]},
        { title: "Код", icon: "</>", bundle: "bundle-development", packages: [
            { id: "vscode", name: "Visual Studio Code", description: "Редактор кода с расширениями" },
            { id: "neovim", name: "Neovim", description: "Быстрый терминальный редактор" },
            { id: "gcc", name: "GCC", description: "Компилятор C и C++" },
            { id: "rustup", name: "Rustup", description: "Инструменты Rust" },
            { id: "python3", name: "Python 3", description: "Python и базовые инструменты" },
            { id: "nodejs", name: "Node.js", description: "JavaScript runtime и npm" }
        ]},
        { title: "Дизайн", icon: "✦", bundle: "bundle-design", packages: [
            { id: "gimp", name: "GIMP", description: "Редактор растровой графики" },
            { id: "inkscape", name: "Inkscape", description: "Векторная графика" },
            { id: "krita", name: "Krita", description: "Рисование и иллюстрации" },
            { id: "blender", name: "Blender", description: "3D, анимация и рендеринг" }
        ]},
        { title: "ИИ", icon: "✧", bundle: "bundle-ai", packages: [
            { id: "ollama", name: "Ollama", description: "Локальные языковые модели" },
            { id: "jupyter", name: "Jupyter", description: "Ноутбуки для экспериментов и данных" }
        ]},
        { title: "Медиа", icon: "♫", bundle: "bundle-media", packages: [
            { id: "vlc", name: "VLC", description: "Надёжный видеоплеер для любых форматов" },
            { id: "shotcut", name: "Shotcut", description: "Понятный видеоредактор" },
            { id: "obs-studio", name: "OBS Studio", description: "Запись экрана и стриминг" },
            { id: "mpv", name: "mpv", description: "Лёгкий плеер для продвинутых настроек" },
            { id: "amberol", name: "Amberol", description: "Музыкальный плеер" }
        ]},
        { title: "Связь", icon: "♡", bundle: "bundle-communication", packages: [
            { id: "vesktop", name: "Vesktop", description: "Discord-клиент для Linux" }
        ]},
        { title: "Репозитории", icon: "⌁", bundle: "", packages: [
            { id: "repo-nixpkgs", name: "Nixpkgs", description: "Основной репозиторий — включён по умолчанию" },
            { id: "repo-nix-community", name: "Nix Community", description: "Дополнительные community-пакеты" },
            { id: "repo-cuda", name: "NixOS CUDA", description: "Кэш пакетов CUDA и NVIDIA" }
        ]}
    ]

    function updateSelection(id, checked, bundle, packageIds) {
        var next = selectedIds.slice(0)
        // "Install all" is a compact representation of the whole category.
        // Expanding it when an individual checkbox is touched makes every
        // checkbox truthful and lets the user exclude one package.
        if (bundle && next.indexOf(bundle) >= 0 && id !== bundle) {
            var expanded = packageIds.slice(0)
            var excluded = expanded.indexOf(id)
            if (!checked && excluded >= 0)
                expanded.splice(excluded, 1)
            next.splice(next.indexOf(bundle), 1)
            for (var item of expanded)
                if (next.indexOf(item) < 0)
                    next.push(item)
            selectedIds = next
            config.packageChoice = next.join(",")
            return
        }
        var index = next.indexOf(id)
        if (checked && index < 0)
            next.push(id)
        else if (!checked && index >= 0)
            next.splice(index, 1)
        selectedIds = next
        config.packageChoice = next.join(",")
    }

    Rectangle {
        anchors.fill: parent
        color: "#17121f"
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 14

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 3
            Label { text: "Программы и репозитории"; color: root.ink; font.pixelSize: 28; font.bold: true }
            Label { text: "Выберите нужные приложения. Можно отметить несколько вкладок и отдельные пакеты."; color: root.muted; font.pixelSize: 14 }
        }

        TabBar {
            id: tabs
            Layout.fillWidth: true
            spacing: 4
            background: Rectangle { color: root.panel; radius: 12 }
            Repeater {
                model: root.categories
                TabButton {
                    text: modelData.icon + "  " + modelData.title
                    width: 96
                    contentItem: Label {
                        text: parent.text
                        color: parent.checked ? root.ink : root.muted
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        font.pixelSize: 12
                        font.bold: parent.checked
                        elide: Text.ElideRight
                    }
                    background: Rectangle { color: parent.checked ? root.accentStrong : "transparent"; radius: 10 }
                }
            }
        }

        StackLayout {
            id: pages
            currentIndex: tabs.currentIndex
            Layout.fillWidth: true
            Layout.fillHeight: true
            Repeater {
                model: root.categories
                Item {
                    property string categoryBundle: modelData.bundle
                    property var categoryPackageIds: modelData.packages.map(function (item) { return item.id })
                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 10
                        Rectangle {
                            visible: modelData.bundle !== ""
                            Layout.fillWidth: true
                            height: 66
                            color: root.panelRaised
                            radius: 12
                            border.color: root.accentStrong
                            border.width: 1
                            CheckBox {
                                anchors.fill: parent
                                anchors.leftMargin: 16
                                text: "Установить всё: " + modelData.title
                                checked: root.selectedIds.indexOf(modelData.bundle) >= 0
                                onToggled: root.updateSelection(modelData.bundle, checked, "", [])
                                indicator: Rectangle { x: 0; y: (parent.height - 22) / 2; width: 22; height: 22; radius: 6; color: parent.checked ? root.accent : "transparent"; border.color: parent.checked ? root.accent : root.muted; border.width: 2; Text { anchors.centerIn: parent; text: "✓"; color: "#291934"; visible: parent.parent.checked; font.bold: true } }
                                contentItem: Label { leftPadding: 34; text: parent.text; color: root.ink; verticalAlignment: Text.AlignVCenter; font.pixelSize: 16; font.bold: true }
                            }
                        }
                        ScrollView {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            ScrollBar.horizontal: ScrollBar { policy: ScrollBar.AlwaysOff }
                            ScrollBar.vertical: ScrollBar {
                                policy: ScrollBar.AsNeeded
                                background: Rectangle { implicitWidth: 7; color: "transparent" }
                                contentItem: Rectangle { implicitWidth: 7; radius: 4; color: root.accentStrong }
                            }
                            ColumnLayout {
                                width: parent.width
                                spacing: 8
                                Repeater {
                                    model: modelData.packages
                                    Rectangle {
                                        Layout.fillWidth: true
                                        height: 62
                                        color: root.panel
                                        radius: 10
                                        CheckBox {
                                            anchors.fill: parent
                                            anchors.leftMargin: 14
                                            text: modelData.name + "\n" + modelData.description
                                            checked: root.selectedIds.indexOf(modelData.id) >= 0 || (categoryBundle !== "" && root.selectedIds.indexOf(categoryBundle) >= 0)
                                            onToggled: root.updateSelection(modelData.id, checked, categoryBundle, categoryPackageIds)
                                            indicator: Rectangle { x: 0; y: (parent.height - 22) / 2; width: 22; height: 22; radius: 6; color: parent.checked ? root.accent : "transparent"; border.color: parent.checked ? root.accent : root.muted; border.width: 2; Text { anchors.centerIn: parent; text: "✓"; color: "#291934"; visible: parent.parent.checked; font.bold: true } }
                                            contentItem: Label { leftPadding: 34; text: parent.text; color: root.ink; verticalAlignment: Text.AlignVCenter; font.pixelSize: 14; lineHeight: 1.1 }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
