import QtQuick
import QtQuick.Controls

Rectangle {
    id: root
    width: Screen.width
    height: Screen.height
    color: config.background

    property string fontFamily: config.font || "Montserrat SemiBold"
    property int sessionIndex: sessionModel.lastIndex

    function doLogin() {
        message.text = ""
        sddm.login(user.text, password.text, root.sessionIndex)
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            password.text = ""
            message.color = config.error
            message.text = "Wrong password"
            password.forceActiveFocus()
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

    Column {
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -40
        spacing: 14

        Text {
            id: clock
            anchors.horizontalCenter: parent.horizontalCenter
            color: config.text
            font.family: root.fontFamily
            font.pixelSize: 64
        }
        Text {
            id: date
            anchors.horizontalCenter: parent.horizontalCenter
            color: config.text
            opacity: 0.8
            font.family: root.fontFamily
            font.pixelSize: 20
        }

        Item { width: 1; height: 40 }

        Field {
            id: user
            text: userModel.lastUser
            placeholderText: "Username"
            KeyNavigation.tab: password
            onAccepted: password.forceActiveFocus()
        }
        Field {
            id: password
            echoMode: TextInput.Password
            placeholderText: keyboard.capsLock ? "Password (Caps Lock on)" : "Password"
            focus: true
            KeyNavigation.tab: user
            onAccepted: root.doLogin()
        }

        Text {
            id: message
            anchors.horizontalCenter: parent.horizontalCenter
            height: 20
            font.family: root.fontFamily
            font.pixelSize: 14
        }
    }

    Row {
        anchors.bottom: parent.bottom
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottomMargin: 32
        spacing: 12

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
        Key { text: "Restart"; visible: sddm.canReboot; onClicked: sddm.reboot() }
        Key { text: "Shut down"; visible: sddm.canPowerOff; hoverColor: config.error; onClicked: sddm.powerOff() }
    }

    component Field: TextField {
        width: 280
        height: 55
        horizontalAlignment: TextInput.AlignHCenter
        color: config.text
        placeholderTextColor: Qt.rgba(1, 1, 1, 0.4)
        font.family: root.fontFamily
        font.pixelSize: 16
        background: Rectangle {
            radius: 8
            color: config.surface
            border.width: 1
            border.color: parent.activeFocus ? config.accent : Qt.rgba(1, 1, 1, 0.15)
        }
    }

    component Key: AbstractButton {
        id: key
        property color hoverColor: config.accent
        padding: 10
        leftPadding: 16
        rightPadding: 16
        font.family: root.fontFamily
        font.pixelSize: 14
        contentItem: Text {
            text: key.text
            font: key.font
            color: key.hovered ? config.background : config.text
        }
        background: Rectangle {
            radius: 8
            color: key.hovered ? key.hoverColor : config.surface
        }
    }
}
