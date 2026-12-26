import QtQuick
import QtQuick.Controls
import QtQuick.Effects

// Matches the lock screen (hyprlock.conf): photo with shaded top and bottom, date
// and clock above, name, frosted password pill and hint below. Unlike hyprlock,
// QML can blur live, so the glass here is real.
Rectangle {
    id: root
    width: Screen.width
    height: Screen.height
    color: "black"

    // Qt doesn't resolve style names like "Montserrat SemiBold" as fontconfig does, so weights are set apart.
    property string fontFamily: "Montserrat"
    property int sessionIndex: sessionModel.lastIndex
    property int photoCount: parseInt(config.photoCount) || 0
    property real fieldY: height * 0.868

    property bool knownUser: userModel.lastUser !== ""

    function doLogin() {
        hint.error = false
        hint.text = ""
        sddm.login(root.knownUser ? userModel.lastUser : user.text, password.text, root.sessionIndex)
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            password.text = ""
            hint.error = true
            hint.text = "Wrong password"
            password.forceActiveFocus()
        }
        // pam_u2f's cue comes through here once the password is in and it waits for a touch.
        function onInformationMessage(message) {
            hint.error = false
            hint.text = /touch|fido|u2f/i.test(message) ? "Touch your security key" : message
        }
    }

    Item {
        id: scene
        anchors.fill: parent

        Image {
            anchors.fill: parent
            fillMode: Image.PreserveAspectCrop
            source: root.photoCount ? "photos/" + Math.floor(Math.random() * root.photoCount) + ".jpg" : ""
        }
        Rectangle {
            anchors { top: parent.top; left: parent.left; right: parent.right }
            height: parent.height * 0.45
            gradient: Gradient {
                GradientStop { position: 0; color: Qt.rgba(0, 0, 0, 0.4) }
                GradientStop { position: 1; color: "transparent" }
            }
        }
        Rectangle {
            anchors { bottom: parent.bottom; left: parent.left; right: parent.right }
            height: parent.height * 0.4
            gradient: Gradient {
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 1; color: Qt.rgba(0, 0, 0, 0.45) }
            }
        }
    }

    Timer {
        interval: 1000; running: true; repeat: true; triggeredOnStart: true
        onTriggered: {
            const now = new Date()
            clock.text = Qt.formatTime(now, "HH:mm")
            date.text = Qt.formatDate(now, "dddd, d MMMM")
        }
    }

    Label {
        id: date
        y: root.height * 0.17 - height / 2
        anchors.horizontalCenter: parent.horizontalCenter
        opacity: 0.9
        font.pixelSize: 24
    }
    Label {
        id: clock
        y: root.height * 0.248 - height / 2
        anchors.horizontalCenter: parent.horizontalCenter
        opacity: 0.95
        font.weight: Font.Medium
        font.pixelSize: 96
    }

    Label {
        y: root.fieldY - 52 - height / 2
        anchors.horizontalCenter: parent.horizontalCenter
        visible: root.knownUser
        text: userModel.lastUser
        font.pixelSize: 21
    }
    // Only when there is no last user to offer, as on a first boot.
    Glass {
        y: root.fieldY - 52 - height / 2
        width: 260; height: 40
        anchors.horizontalCenter: parent.horizontalCenter
        visible: !root.knownUser
        // Only this pill can lose focus, so only it shows focus, as on macOS's login screen.
        focused: user.activeFocus
        Field {
            id: user
            hint: "Username"
            KeyNavigation.tab: password
            onAccepted: password.forceActiveFocus()
        }
    }

    Glass {
        y: root.fieldY - height / 2
        width: 260; height: 40
        anchors.horizontalCenter: parent.horizontalCenter
        Field {
            id: password
            echoMode: TextInput.Password
            hint: keyboard.capsLock ? "Caps Lock is on" : "Enter Password"
            focus: true
            onAccepted: root.doLogin()
        }
    }

    Label {
        id: hint
        property bool error: false
        y: root.fieldY + 47 - height / 2
        anchors.horizontalCenter: parent.horizontalCenter
        color: error ? config.error : "white"
        opacity: 0.9
        font.pixelSize: 17
    }

    Row {
        anchors { left: parent.left; bottom: parent.bottom; margins: 24 }
        Key {
            text: (sessionModel.data(sessionModel.index(root.sessionIndex, 0), Qt.UserRole + 4) || "Session") + "  ▾"
            onClicked: sessionMenu.popup()
            Menu {
                id: sessionMenu
                Repeater {
                    model: sessionModel
                    MenuItem {
                        text: model.name
                        onTriggered: root.sessionIndex = index
                    }
                }
            }
        }
    }
    Row {
        anchors { right: parent.right; bottom: parent.bottom; margins: 24 }
        spacing: 10
        Key { text: "Restart"; visible: sddm.canReboot; onClicked: sddm.reboot() }
        Key { text: "Shut down"; visible: sddm.canPowerOff; onClicked: sddm.powerOff() }
    }

    component Label: Text {
        color: "white"
        font.family: root.fontFamily
        font.weight: Font.DemiBold
    }

    // A frosted patch of the photo, cut with a margin so the blur doesn't pull in its edges.
    component Glass: Item {
        id: glass
        property real radius: height / 2
        property bool focused: false
        readonly property int pad: 32

        ShaderEffectSource {
            id: patch
            visible: false
            width: glass.width + 2 * glass.pad
            height: glass.height + 2 * glass.pad
            sourceItem: scene
        }
        // Positioners place the glass after it is created, so read where it ended up once they settle.
        function place() {
            const p = glass.mapToItem(scene, -glass.pad, -glass.pad)
            patch.sourceRect = Qt.rect(p.x, p.y, patch.width, patch.height)
        }
        Component.onCompleted: Qt.callLater(place)
        onWidthChanged: Qt.callLater(place)
        Connections {
            target: root
            function onWidthChanged() { Qt.callLater(glass.place) }
            function onHeightChanged() { Qt.callLater(glass.place) }
        }
        MultiEffect {
            id: frosted
            width: patch.width
            height: patch.height
            source: patch
            autoPaddingEnabled: false
            blurEnabled: true
            blur: 1
            blurMax: 48
            brightness: 0.06
            saturation: 0.15
        }
        ShaderEffectSource {
            id: crop
            visible: false
            anchors.fill: parent
            sourceItem: frosted
            hideSource: true
            sourceRect: Qt.rect(glass.pad, glass.pad, glass.width, glass.height)
        }
        Rectangle {
            id: shape
            anchors.fill: parent
            radius: glass.radius
            visible: false
            layer.enabled: true
        }
        MultiEffect {
            anchors.fill: parent
            source: crop
            maskEnabled: true
            maskSource: shape
            maskThresholdMin: 0.5
            maskSpreadAtMin: 1
        }
        Rectangle {
            anchors.fill: parent
            radius: glass.radius
            gradient: Gradient {
                GradientStop { position: 0; color: Qt.tint(Qt.alpha(config.background, 0.32), Qt.rgba(1, 1, 1, 0.16)) }
                GradientStop { position: 0.5; color: Qt.alpha(config.background, 0.32) }
            }
            border.width: glass.focused ? 1.5 : 1
            border.color: Qt.rgba(1, 1, 1, glass.focused ? 0.8 : 0.35)
            Behavior on border.color { ColorAnimation { duration: 150 } }
        }
    }

    // The style hides its placeholder on focus, and the password field always has it.
    component Field: TextField {
        id: field
        property string hint
        anchors.fill: parent
        horizontalAlignment: TextInput.AlignHCenter
        verticalAlignment: TextInput.AlignVCenter
        color: "white"
        font.family: root.fontFamily
        font.weight: Font.Medium
        font.pixelSize: 13
        // The glass's rim brightens for focus instead; a caret would sit on the placeholder.
        cursorDelegate: Item {}
        background: Text {
            visible: field.text === "" && field.preeditText === ""
            text: field.hint
            color: Qt.rgba(1, 1, 1, 0.85)
            font: field.font
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
    }

    component Key: AbstractButton {
        id: key
        implicitWidth: label.implicitWidth + 32
        implicitHeight: 36
        font.family: root.fontFamily
        font.pixelSize: 14
        contentItem: Text {
            id: label
            text: key.text
            font: key.font
            color: "white"
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
        background: Glass {
            Rectangle {
                anchors.fill: parent
                radius: height / 2
                color: Qt.rgba(1, 1, 1, key.hovered ? 0.14 : 0)
            }
        }
    }
}
