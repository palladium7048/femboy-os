import QtQuick 2.15
import QtQuick.Layouts 1.15

Rectangle {
    id: root
    color: "#17121B"
    property int slide: 0
    property var titles: [qsTr("Твоё маленькое пространство."), qsTr("Сначала проверим основу."), qsTr("Выбери свой ритм."), qsTr("Диск — это важно."), qsTr("Можно пробовать. Можно вернуться.")]
    property var descriptions: [qsTr("Мягкие цвета, спокойный рабочий стол и Nixi. Осталось совсем немного — устраивайся поудобнее."), qsTr("Установщик проверит UEFI, память, питание и интернет. Если что-то не подходит, он предупредит до записи на диск."), qsTr("Можно выбрать один или несколько наборов: игры, код, дизайн, ИИ, медиа и общение. Ненужное не ставится."), qsTr("При автоматической разметке выбранный диск будет переформатирован. Перед продолжением проверь модель диска и сделай резервную копию."), qsTr("Обновления сохраняют предыдущие поколения системы. Если что-то пойдёт не так, у тебя всегда есть путь назад.")]
    property var tips: [qsTr("Привет! Я Nixi. Я рядом на каждом шаге и объясню непонятные слова."), qsTr("Для этой версии нужен UEFI. Если увидишь этот экран с USB, значит режим загрузки выбран правильно."), qsTr("GNOME — хороший первый выбор. Наборы приложений можно комбинировать: например, Код + Медиа + ИИ."), qsTr("Не уверена в диске — остановись на шаге разметки. Ничего не изменится, пока ты не нажмёшь продолжить."), qsTr("После установки я встречу тебя в системе. Старое поколение можно выбрать в GRUB при загрузке.")]
    property var pictures: ["nixi-terminal-night.png", "nixi-moonlight.png", "nixi-night-study.png", "velvet-moon.png", "nixi-starlight.png"]
    function onActivate() { timer.start() }
    function onLeave() { timer.stop() }
    Timer { id: timer; interval: 8500; repeat: true; onTriggered: root.slide = (root.slide + 1) % root.titles.length }
    Image { anchors.fill: parent; source: root.pictures[root.slide]; fillMode: Image.PreserveAspectCrop; opacity: 0.24; clip: true }
    Rectangle { anchors.fill: parent; color: "#17121B"; opacity: 0.72 }
    ColumnLayout {
        anchors.fill: parent; anchors.margins: 28; spacing: 14
        Text { text: "✦  FEMBOY OS  /  LAVENDER"; color: "#8064A8"; font.pixelSize: 12; font.bold: true; font.letterSpacing: 2 }
        Text { text: root.titles[root.slide]; font.pixelSize: 28; font.bold: true; color: "#F6EFFF"; Layout.fillWidth: true; wrapMode: Text.WordWrap }
        Text { text: root.descriptions[root.slide]; font.pixelSize: 15; color: "#C4B6CC"; Layout.fillWidth: true; wrapMode: Text.WordWrap }
        Item { Layout.fillHeight: true; Layout.fillWidth: true
            Image { source: "pose-01.png"; anchors.left: parent.left; anchors.bottom: parent.bottom; width: 190; height: 300; fillMode: Image.PreserveAspectFit; smooth: true }
            Rectangle { anchors.left: parent.left; anchors.leftMargin: 128; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; height: 112; radius: 22; color: "#2A2131"; border.color: "#574365"; border.width: 1
                Text { anchors.fill: parent; anchors.margins: 18; text: root.tips[root.slide]; color: "#F6EFFF"; font.pixelSize: 16; wrapMode: Text.WordWrap; verticalAlignment: Text.AlignVCenter }
            }
        }
        Row { spacing: 7; Repeater { model: root.titles.length; Rectangle { width: index === root.slide ? 28 : 8; height: 8; radius: 4; color: index === root.slide ? "#8064A8" : "#DDD0E9" } } }
        Text { text: qsTr("Я рядом на каждом шаге установки · Nixi"); color: "#8B7897"; font.pixelSize: 12; font.italic: true }
    }
}
