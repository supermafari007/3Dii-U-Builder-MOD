import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

ApplicationWindow {
    id: win
    visible: false
    width: 1280
    height: 740
    minimumWidth: 1020
    minimumHeight: 620
    title: "3Dii-U Builder MOD"
    color: bgColor

    property string page: "build"
    property bool showLog: false
    property string compatSearch: ""
    property string compatTab: "wiiu"
    property string compatStatusFilter: "all"
    property string zoomKind: ""
    property bool qrZoomOpen: false
    property string qrZoomKind: "apk"
    property bool buildDoneOverlay: false
    property bool ttJustBuilt: false

    Timer {
        id: ttTransitionTimer
        interval: 2600
        repeat: false
        onTriggered: {
            win.buildDoneOverlay = false
            win.ttMode = ""
            win.ttJustBuilt = true
            win.page = "transfer"
            app.refreshTransferTools()
        }
    }

    Connections {
        target: app
        function onBuildsCompleted() {
            app.refreshTransferTools()
            win.buildDoneOverlay = true
            ttTransitionTimer.restart()
        }
    }
    property string gdirSearch: ""
    property var gdirSelected: ({})
    property int gdirSelectedCount: 0
    property string ttMode: ""
    property var ttSelected: ({})
    property int ttSelectedCount: 0

    function ttToggle(path) {
        var next = Object.assign({}, win.ttSelected)
        if (next[path]) delete next[path]
        else next[path] = true
        win.ttSelected = next
        win.ttSelectedCount = Object.keys(next).length
    }
    function ttSelectAll() {
        var items = app.ttPackages || []
        var next = {}
        for (var i = 0; i < items.length; i++) next[items[i].path] = true
        win.ttSelected = next
        win.ttSelectedCount = Object.keys(next).length
    }
    function ttClearSel() {
        win.ttSelected = ({})
        win.ttSelectedCount = 0
    }
    function ttSelectedPaths() {
        var items = app.ttPackages || []
        var out = []
        for (var i = 0; i < items.length; i++) if (win.ttSelected[items[i].path]) out.push(items[i].path)
        return out
    }
    function ttSelectedNames() {
        var items = app.ttPackages || []
        var out = []
        for (var i = 0; i < items.length; i++) if (win.ttSelected[items[i].path]) out.push(items[i].name)
        return out
    }

    function langNative(code) {
        var langs = app.languages || []
        for (var i = 0; i < langs.length; i++) {
            if (langs[i].code === code) return langs[i].native
        }
        return (code || "EN").toUpperCase()
    }
    function langShort(code) {
        var langs = app.languages || []
        for (var i = 0; i < langs.length; i++) {
            if (langs[i].code === code) return langs[i].short
        }
        return (code || "EN").toUpperCase()
    }
    function gdirFiltered() {
        var items = app.gamesDirItems || []
        var q = win.gdirSearch.trim().toLowerCase()
        if (!q) return items
        var out = []
        for (var i = 0; i < items.length; i++) {
            var it = items[i]
            if ((it.name || "").toLowerCase().indexOf(q) >= 0 ||
                (it.product || "").toLowerCase().indexOf(q) >= 0 ||
                (it.titleId || "").toLowerCase().indexOf(q) >= 0 ||
                (it.filename || "").toLowerCase().indexOf(q) >= 0) {
                out.push(it)
            }
        }
        return out
    }
    function gdirToggle(path) {
        var next = Object.assign({}, win.gdirSelected)
        if (next[path]) delete next[path]
        else next[path] = true
        win.gdirSelected = next
        win.gdirSelectedCount = Object.keys(next).length
    }
    function gdirSelectAllVisible() {
        var vis = win.gdirFiltered()
        var next = Object.assign({}, win.gdirSelected)
        for (var i = 0; i < vis.length; i++) next[vis[i].path] = true
        win.gdirSelected = next
        win.gdirSelectedCount = Object.keys(next).length
    }
    function gdirClearSelection() {
        win.gdirSelected = ({})
        win.gdirSelectedCount = 0
    }
    function gdirSelectedPaths() {
        var items = app.gamesDirItems || []
        var out = []
        for (var i = 0; i < items.length; i++) {
            if (win.gdirSelected[items[i].path]) out.push(items[i].path)
        }
        return out
    }

    // Typography: Windows 11 Segoe UI Variable (Display + Text) with smooth antialiasing
    readonly property string fontDisplay: T.display || "Segoe UI Variable Display"
    readonly property string fontBody:    T.font    || "Segoe UI Variable Text"
    readonly property string fontMono:    T.mono    || "Cascadia Mono"

    // Exact Mockup Palette: Deep Slate (Dark) & Crisp Daylight Slate (Light) + Wii U Cyan + Nintendo Red + Emerald Status
    readonly property bool isDark: app.dark
    readonly property color bgColor:         isDark ? "#0D121C" : "#EEF2F7"
    readonly property color railColor:       isDark ? "#0B0F18" : "#F8FAFD"
    readonly property color cardColor:       isDark ? "#141C2A" : "#FFFFFF"
    readonly property color cardInner:       isDark ? "#192335" : "#F3F6FB"
    readonly property color inputBg:         isDark ? "#1D283B" : "#EDF2F8"
    readonly property color borderColor:     isDark ? "#26344B" : "#D4DEEC"
    readonly property color borderLight:     isDark ? "#344766" : "#BCC9DC"
    readonly property color textPrimary:     isDark ? "#F5F8FF" : "#111927"
    readonly property color textMuted:       isDark ? "#91A0BC" : "#55647D"
    readonly property color cyan:            "#00BCEB"
    readonly property color cyanBright:      isDark ? "#2AE0FF" : "#0088B0"
    readonly property color red:             "#E01B24"
    readonly property color redBright:       isDark ? "#FF3352" : "#C81926"
    readonly property color emerald:         isDark ? "#22D8AA" : "#0D9470"
    readonly property color emeraldBorder:   isDark ? "#1B8568" : "#6BCBB0"
    readonly property color emeraldFill:     isDark ? "#102B28" : "#E6F8F2"
    readonly property color emeraldBadgeTxt: isDark ? "#D6F5EA" : "#0A664D"
    readonly property color cyanPillBg:      isDark ? "#102838" : "#E5F6FC"
    readonly property color cyanPillBorder:  isDark ? "#198DB3" : "#6BC7E5"
    readonly property color dangerBg:        isDark ? "#2A141B" : "#FDECEF"
    readonly property color dangerBtnBg:     isDark ? "#22141B" : "#FEF2F4"
    readonly property color dangerBtnHover:  isDark ? "#321822" : "#FBDCE1"
    readonly property color dangerBorder:    isDark ? "#8F2A36" : "#E58A96"
    readonly property color dangerText:      isDark ? "#FF5263" : "#C81E2B"
    readonly property color softBtnBg:       isDark ? "#1F2A3E" : "#EBF1F8"
    readonly property color softBtnHover:    isDark ? "#2A3750" : "#DCE6F2"
    readonly property color pillHoverBg:     isDark ? "#253146" : "#E1EAF5"
    readonly property color pillActiveBg:    isDark ? "#123244" : "#DCF4FC"
    readonly property color railHoverBg:     isDark ? "#151D2B" : "#EBF1F8"
    readonly property color railAct0:        isDark ? "#0D3A4E" : "#D9F3FC"
    readonly property color railAct1:        isDark ? "#182334" : "#ECF2F9"
    readonly property color railAct2:        isDark ? "#331624" : "#FCE5E9"
    readonly property color cardHoverBg:     isDark ? "#1B2840" : "#E9F1FA"
    readonly property color editingCardBg:   isDark ? "#13293A" : "#E2F5FC"
    readonly property color faqOpenBg:       isDark ? "#162133" : "#EFF8FC"
    readonly property color trackBg:         isDark ? "#273347" : "#D9E2EF"
    readonly property color chipBg:          isDark ? "#1B2940" : "#E5F0FA"

    // Crisp vector icon rendered via Canvas (scaled 28x28 coordinate space, smooth strokes)
    component NavIcon: Canvas {
        id: navCanvas
        property string kind: "build"
        property color strokeColor: win.textMuted
        width: 28; height: 28
        renderStrategy: Canvas.Immediate
        antialiasing: true
        smooth: true
        Component.onCompleted: requestPaint()
        onAvailableChanged: if (available) requestPaint()
        onVisibleChanged: if (visible) requestPaint()
        onWidthChanged: if (width > 0) requestPaint()
        onHeightChanged: if (height > 0) requestPaint()
        onStrokeColorChanged: requestPaint()
        onKindChanged: requestPaint()
        Connections {
            target: win
            function onVisibleChanged() { if (win.visible) navCanvas.requestPaint() }
        }
        Timer {
            interval: 60; running: true; repeat: false
            onTriggered: navCanvas.requestPaint()
        }
        onPaint: {
            var ctx = getContext("2d");
            ctx.reset();
            var sx = width / 24.0;
            var sy = height / 24.0;
            ctx.scale(sx, sy);
            ctx.strokeStyle = strokeColor;
            ctx.fillStyle = strokeColor;
            ctx.lineWidth = 1.9;
            ctx.lineCap = "round";
            ctx.lineJoin = "round";
            if (kind === "build") {
                // Stylized 3D cube + hammer/package build icon
                ctx.beginPath();
                ctx.moveTo(12, 3.2); ctx.lineTo(19.6, 7.4); ctx.lineTo(19.6, 16.4);
                ctx.lineTo(12, 20.6); ctx.lineTo(4.4, 16.4); ctx.lineTo(4.4, 7.4); ctx.closePath();
                ctx.stroke();
                ctx.beginPath();
                ctx.moveTo(4.4, 7.4); ctx.lineTo(12, 11.6); ctx.lineTo(19.6, 7.4);
                ctx.moveTo(12, 11.6); ctx.lineTo(12, 20.6);
                ctx.stroke();
            } else if (kind === "queue") {
                // Modern layered queue + badge plus
                ctx.beginPath();
                ctx.moveTo(3.5, 6.5); ctx.lineTo(14.5, 6.5);
                ctx.moveTo(3.5, 12.0); ctx.lineTo(14.5, 12.0);
                ctx.moveTo(3.5, 17.5); ctx.lineTo(11.5, 17.5);
                ctx.stroke();
                ctx.beginPath();
                ctx.arc(17.5, 15.5, 4.2, 0, Math.PI * 2);
                ctx.stroke();
                ctx.beginPath();
                ctx.moveTo(17.5, 13.5); ctx.lineTo(17.5, 17.5);
                ctx.moveTo(15.5, 15.5); ctx.lineTo(19.5, 15.5);
                ctx.stroke();
            } else if (kind === "settings") {
                // Smooth precision gear
                ctx.beginPath(); ctx.arc(12, 12, 3.3, 0, Math.PI * 2); ctx.stroke();
                ctx.beginPath(); ctx.arc(12, 12, 6.7, 0, Math.PI * 2); ctx.stroke();
                for (var i = 0; i < 8; i++) {
                    var a = i * Math.PI / 4;
                    ctx.beginPath();
                    ctx.moveTo(12 + Math.cos(a) * 6.7, 12 + Math.sin(a) * 6.7);
                    ctx.lineTo(12 + Math.cos(a) * 9.3, 12 + Math.sin(a) * 9.3);
                    ctx.stroke();
                }
            } else if (kind === "compat") {
                // Wii U GamePad / Console screen icon
                ctx.beginPath();
                ctx.roundedRect(2.5, 5.5, 19, 13, 4.0, 4.0);
                ctx.stroke();
                ctx.beginPath();
                ctx.roundedRect(7.2, 8.2, 9.6, 7.6, 1.2, 1.2);
                ctx.stroke();
                // D-pad & ABXY dots
                ctx.beginPath();
                ctx.moveTo(4.8, 10.6); ctx.lineTo(4.8, 13.4);
                ctx.moveTo(3.4, 12.0); ctx.lineTo(6.2, 12.0);
                ctx.stroke();
                ctx.beginPath(); ctx.arc(19.2, 10.7, 0.85, 0, Math.PI * 2); ctx.fill();
                ctx.beginPath(); ctx.arc(19.2, 13.3, 0.85, 0, Math.PI * 2); ctx.fill();
            } else if (kind === "help") {
                // Question mark in circle
                ctx.beginPath(); ctx.arc(12, 12, 9.0, 0, Math.PI * 2); ctx.stroke();
                ctx.beginPath();
                ctx.arc(12, 9.4, 2.4, Math.PI, Math.PI * 0.25, false);
                ctx.lineTo(12, 13.6);
                ctx.stroke();
                ctx.beginPath(); ctx.arc(12, 16.8, 1.0, 0, Math.PI * 2); ctx.fill();
            } else if (kind === "trash") {
                // Crisp vector trash can
                ctx.beginPath();
                ctx.moveTo(4, 6); ctx.lineTo(20, 6);
                ctx.moveTo(9, 6); ctx.lineTo(9, 3.8); ctx.lineTo(15, 3.8); ctx.lineTo(15, 6);
                ctx.moveTo(6.5, 6); ctx.lineTo(7.5, 19.6); ctx.lineTo(16.5, 19.6); ctx.lineTo(17.5, 6);
                ctx.moveTo(10, 10); ctx.lineTo(10, 16);
                ctx.moveTo(14, 10); ctx.lineTo(14, 16);
                ctx.stroke();
            } else if (kind === "edit") {
                // Pencil edit icon
                ctx.beginPath();
                ctx.moveTo(4.5, 19.5); ctx.lineTo(8.5, 18.5); ctx.lineTo(18.5, 8.5);
                ctx.lineTo(15.5, 5.5); ctx.lineTo(5.5, 15.5); ctx.closePath();
                ctx.stroke();
            } else if (kind === "info") {
                // Clean info circle (i)
                ctx.beginPath(); ctx.arc(12, 12, 9.0, 0, Math.PI * 2); ctx.stroke();
                ctx.beginPath(); ctx.arc(12, 7.8, 1.0, 0, Math.PI * 2); ctx.fill();
                ctx.beginPath(); ctx.moveTo(12, 11.2); ctx.lineTo(12, 16.8); ctx.stroke();
            } else if (kind === "github") {
                // Crisp GitHub Octocat mark
                ctx.beginPath();
                ctx.moveTo(9, 19.5);
                ctx.bezierCurveTo(4.2, 20.9, 4.2, 17.0, 2.5, 16.5);
                ctx.moveTo(15, 21.5); ctx.lineTo(15, 17.8);
                ctx.bezierCurveTo(15.1, 16.6, 14.7, 15.5, 14.0, 14.8);
                ctx.bezierCurveTo(17.1, 14.4, 20.4, 13.3, 20.4, 8.0);
                ctx.bezierCurveTo(20.4, 6.6, 19.9, 5.3, 19.0, 4.3);
                ctx.bezierCurveTo(19.4, 3.1, 19.3, 1.8, 18.7, 0.8);
                ctx.bezierCurveTo(18.7, 0.8, 17.5, 0.5, 15.0, 2.2);
                ctx.bezierCurveTo(13.0, 1.7, 11.0, 1.7, 9.0, 2.2);
                ctx.bezierCurveTo(6.5, 0.5, 5.3, 0.8, 5.3, 0.8);
                ctx.bezierCurveTo(4.7, 1.8, 4.6, 3.1, 5.0, 4.3);
                ctx.bezierCurveTo(4.1, 5.3, 3.6, 6.6, 3.6, 8.0);
                ctx.bezierCurveTo(3.6, 13.3, 6.9, 14.4, 10.0, 14.8);
                ctx.bezierCurveTo(9.3, 15.5, 8.9, 16.6, 9.0, 17.8);
                ctx.lineTo(9.0, 21.5);
                ctx.stroke();
            } else if (kind === "refresh") {
                // Balanced dual-arc sync/update icon with two crisp arrowheads
                ctx.beginPath();
                ctx.arc(12, 12, 7.6, -Math.PI * 0.85, -Math.PI * 0.12, false);
                ctx.stroke();
                ctx.beginPath();
                ctx.moveTo(19.2, 6.2); ctx.lineTo(19.6, 10.2); ctx.lineTo(15.6, 9.8);
                ctx.stroke();
                ctx.beginPath();
                ctx.arc(12, 12, 7.6, Math.PI * 0.15, Math.PI * 0.88, false);
                ctx.stroke();
                ctx.beginPath();
                ctx.moveTo(4.8, 17.8); ctx.lineTo(4.4, 13.8); ctx.lineTo(8.4, 14.2);
                ctx.stroke();
            } else if (kind === "recent") {
                // Clean history / clock icon
                ctx.beginPath(); ctx.arc(12, 12, 8.6, 0, Math.PI * 2); ctx.stroke();
                ctx.beginPath();
                ctx.moveTo(12, 7.2); ctx.lineTo(12, 12.2); ctx.lineTo(15.8, 14.2);
                ctx.stroke();
            } else if (kind === "coffee") {
                // Stylized warm coffee cup with handle & gentle steam waves
                ctx.beginPath();
                ctx.moveTo(4.5, 9.5); ctx.lineTo(16.0, 9.5); ctx.lineTo(15.0, 17.2);
                ctx.quadraticCurveTo(14.7, 19.2, 12.6, 19.2);
                ctx.lineTo(7.9, 19.2);
                ctx.quadraticCurveTo(5.8, 19.2, 5.5, 17.2);
                ctx.closePath();
                ctx.stroke();
                ctx.beginPath();
                ctx.moveTo(15.8, 11.2);
                ctx.bezierCurveTo(19.4, 11.2, 19.4, 15.8, 15.3, 15.8);
                ctx.stroke();
                ctx.beginPath();
                ctx.moveTo(8.2, 6.8); ctx.quadraticCurveTo(7.4, 5.2, 8.4, 3.8);
                ctx.moveTo(12.0, 6.8); ctx.quadraticCurveTo(11.2, 5.2, 12.2, 3.8);
                ctx.stroke();
            } else if (kind === "transfer") {
                // Dual transfer arrows (Wii U Transfer Tools)
                ctx.beginPath();
                ctx.moveTo(4.5, 8.5); ctx.lineTo(18.5, 8.5);
                ctx.moveTo(14.8, 5.0); ctx.lineTo(18.8, 8.5); ctx.lineTo(14.8, 12.0);
                ctx.moveTo(19.5, 15.5); ctx.lineTo(5.5, 15.5);
                ctx.moveTo(9.2, 12.0); ctx.lineTo(5.2, 15.5); ctx.lineTo(9.2, 19.0);
                ctx.stroke();
            } else if (kind === "wifi") {
                ctx.beginPath(); ctx.arc(12, 17.5, 1.3, 0, Math.PI * 2); ctx.fill();
                ctx.beginPath(); ctx.arc(12, 17.5, 4.8, -Math.PI * 0.78, -Math.PI * 0.22); ctx.stroke();
                ctx.beginPath(); ctx.arc(12, 17.5, 8.5, -Math.PI * 0.78, -Math.PI * 0.22); ctx.stroke();
                ctx.beginPath(); ctx.arc(12, 17.5, 12.0, -Math.PI * 0.75, -Math.PI * 0.25); ctx.stroke();
            } else if (kind === "usb") {
                // Clean modern USB flash drive icon
                ctx.beginPath(); ctx.roundedRect(7.5, 3.0, 9.0, 5.5, 1.2, 1.2); ctx.stroke();
                ctx.fillRect(9.8, 5.0, 1.4, 1.8);
                ctx.fillRect(12.8, 5.0, 1.4, 1.8);
                ctx.beginPath(); ctx.roundedRect(5.8, 8.5, 12.4, 12.2, 2.6, 2.6); ctx.stroke();
                ctx.beginPath(); ctx.moveTo(9.2, 13.8); ctx.lineTo(14.8, 13.8); ctx.stroke();
                ctx.beginPath(); ctx.arc(12.0, 17.2, 1.1, 0, Math.PI * 2); ctx.fill();
            } else if (kind === "sd") {
                ctx.beginPath();
                ctx.moveTo(6.5, 3.8); ctx.lineTo(14.5, 3.8); ctx.lineTo(18.2, 7.5);
                ctx.lineTo(18.2, 20.2); ctx.lineTo(6.5, 20.2); ctx.closePath();
                ctx.stroke();
                ctx.beginPath();
                ctx.moveTo(9.5, 7.0); ctx.lineTo(9.5, 10.2);
                ctx.moveTo(12.2, 7.0); ctx.lineTo(12.2, 10.2);
                ctx.moveTo(14.8, 8.0); ctx.lineTo(14.8, 10.2);
                ctx.stroke();
            } else if (kind === "android") {
                ctx.beginPath(); ctx.roundedRect(7.0, 3.5, 10.0, 17.0, 2.2, 2.2); ctx.stroke();
                ctx.beginPath(); ctx.moveTo(10.5, 17.8); ctx.lineTo(13.5, 17.8); ctx.stroke();
            } else if (kind === "issue") {
                // Crisp feedback / report speech-bubble with exclamation mark
                ctx.beginPath();
                ctx.moveTo(4.0, 6.4);
                ctx.quadraticCurveTo(4.0, 4.0, 6.4, 4.0);
                ctx.lineTo(17.6, 4.0);
                ctx.quadraticCurveTo(20.0, 4.0, 20.0, 6.4);
                ctx.lineTo(20.0, 14.6);
                ctx.quadraticCurveTo(20.0, 17.0, 17.6, 17.0);
                ctx.lineTo(9.4, 17.0);
                ctx.lineTo(5.2, 20.4);
                ctx.lineTo(5.2, 17.0);
                ctx.quadraticCurveTo(4.0, 16.8, 4.0, 14.6);
                ctx.closePath();
                ctx.stroke();
                ctx.beginPath(); ctx.moveTo(12.0, 7.6); ctx.lineTo(12.0, 11.4); ctx.stroke();
                ctx.beginPath(); ctx.arc(12.0, 14.0, 1.0, 0, Math.PI * 2); ctx.fill();
            }
        }
    }

    // Top bar glowing status pill (boot9 OK, seeddb OK, otp OK, SysFiles OK) with hover tooltip
    component TopStatusPill: Rectangle {
        id: tsp
        property string name: ""
        property string tip: ""
        property bool ok: false
        property bool cyanStyle: false
        signal clicked()
        implicitHeight: 32
        implicitWidth: pRow.implicitWidth + 26
        radius: 16
        color: ok ? (cyanStyle ? win.cyanPillBg : win.emeraldFill) : win.dangerBg
        border.width: 1.2
        border.color: ok ? (cyanStyle ? win.cyanPillBorder : win.emeraldBorder) : win.dangerBorder
        RowLayout {
            id: pRow
            anchors.centerIn: parent
            spacing: 7
            Rectangle {
                width: 8; height: 8; radius: 4
                color: tsp.ok ? win.emerald : win.redBright
            }
            Text {
                text: tsp.name
                color: win.textPrimary
                font.family: win.fontBody
                font.pixelSize: 13
                font.weight: Font.Medium
            }
            Text {
                text: tsp.ok ? app.tr.status_ok : app.tr.status_missing
                color: tsp.ok ? win.emerald : win.redBright
                font.family: win.fontBody
                font.pixelSize: 13
                font.weight: Font.Bold
            }
        }
        MouseArea {
            id: tspMa
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: tsp.clicked()
        }
        ToolTip {
            visible: tspMa.containsMouse && tsp.tip !== ""
            delay: 220
            timeout: 6000
            y: tsp.height + 6
            contentItem: Text {
                text: tsp.tip
                color: win.textPrimary
                font.family: win.fontBody
                font.pixelSize: 12
                wrapMode: Text.WordWrap
                width: Math.min(implicitWidth, 270)
            }
            background: Rectangle {
                radius: 8
                color: win.cardColor
                border.width: 1
                border.color: win.cyan
            }
        }
    }

    // Dark/Light adaptive outlined pill button
    component ActionPill: Rectangle {
        id: ap
        property string label: ""
        property bool active: false
        property bool primary: false
        property bool dangerOutline: false
        property bool enabledBtn: true
        signal clicked()
        implicitHeight: 36
        implicitWidth: apTxt.implicitWidth + 28
        radius: primary ? 10 : 18
        opacity: enabledBtn ? 1.0 : 0.45
        color: primary ? (apMa.containsMouse ? "#22D3FF" : win.cyan)
             : dangerOutline ? (apMa.containsMouse ? win.dangerBtnHover : win.dangerBtnBg)
             : active ? win.pillActiveBg
             : (apMa.containsMouse ? win.pillHoverBg : win.inputBg)
        border.width: primary ? 0 : 1
        border.color: dangerOutline ? win.dangerBorder : (active ? win.cyan : win.borderLight)

        // Soft outer cyan glow on primary "Compilar ahora" button
        Rectangle {
            visible: ap.primary && ap.enabledBtn
            anchors.fill: parent
            anchors.margins: -3
            z: -1
            radius: ap.radius + 3
            color: "transparent"
            border.width: 3
            border.color: Qt.rgba(0, 0.74, 0.92, apMa.containsMouse ? 0.42 : 0.25)
        }

        Text {
            id: apTxt
            anchors.centerIn: parent
            text: ap.label
            color: ap.primary ? "#07131A" : (ap.dangerOutline ? win.dangerText : (ap.active ? win.cyanBright : win.textPrimary))
            font.family: win.fontBody
            font.pixelSize: 14
            font.weight: ap.primary ? Font.Bold : Font.Medium
        }
        MouseArea {
            id: apMa
            anchors.fill: parent
            hoverEnabled: true
            enabled: ap.enabledBtn
            cursorShape: Qt.PointingHandCursor
            onClicked: ap.clicked()
        }
    }

    // Rectangular flat adaptive button (e.g. "Cambiar")
    component SoftButton: Rectangle {
        id: sb
        property string label: ""
        property bool primary: false
        property bool enabledBtn: true
        signal clicked()
        implicitHeight: 34
        implicitWidth: sbTxt.implicitWidth + 26
        radius: 8
        opacity: enabledBtn ? 1.0 : 0.45
        color: primary ? (sbMa.containsMouse ? "#22D3FF" : win.cyan)
                       : (sbMa.containsMouse ? win.softBtnHover : win.softBtnBg)
        border.width: primary ? 0 : 1
        border.color: win.borderLight
        Text {
            id: sbTxt
            anchors.centerIn: parent
            text: sb.label
            color: sb.primary ? "#07131A" : win.textPrimary
            font.family: win.fontBody
            font.pixelSize: 13
            font.weight: sb.primary ? Font.Bold : Font.Medium
        }
        MouseArea {
            id: sbMa
            anchors.fill: parent
            hoverEnabled: true
            enabled: sb.enabledBtn
            cursorShape: Qt.PointingHandCursor
            onClicked: sb.clicked()
        }
    }

    // Custom Nintendo Red Toggle Switch (for Online Play - Experimental Mode)
    component RedSwitch: Rectangle {
        id: rs
        property bool checked: false
        property bool switchEnabled: true
        signal toggled(bool value)
        width: 46; height: 24; radius: 12
        opacity: switchEnabled ? 1.0 : 0.45
        color: (checked && switchEnabled) ? win.red : win.trackBg
        border.width: 1
        border.color: (checked && switchEnabled) ? win.redBright : win.borderLight
        Behavior on color { ColorAnimation { duration: 140 } }
        Rectangle {
            width: 18; height: 18; radius: 9
            y: 3
            x: (rs.checked && rs.switchEnabled) ? parent.width - width - 3 : 3
            color: "#FFFFFF"
            Behavior on x { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
        }
        MouseArea {
            anchors.fill: parent
            enabled: rs.switchEnabled
            cursorShape: rs.switchEnabled ? Qt.PointingHandCursor : Qt.ForbiddenCursor
            onClicked: if (rs.switchEnabled) rs.toggled(!rs.checked)
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // ==================== TOP BAR (62 px, crisp typography & emblem) ====================
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 62
            color: win.railColor
            Rectangle {
                anchors.bottom: parent.bottom; width: parent.width; height: 1
                color: win.borderColor
            }

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 18
                anchors.rightMargin: 20
                spacing: 12

                // Left Logo + Title + Red MOD Pill
                RowLayout {
                    spacing: 12
                    Image {
                        source: app.newLogoUrl || appIcon
                        Layout.preferredWidth: 40; Layout.preferredHeight: 40
                        fillMode: Image.PreserveAspectFit; smooth: true; mipmap: true
                    }
                    Text {
                        text: "3Dii-U Builder"
                        color: win.textPrimary
                        font.family: win.fontDisplay
                        font.pixelSize: 21
                        font.weight: Font.DemiBold
                        font.letterSpacing: 0.3
                    }
                    Rectangle {
                        implicitHeight: 24
                        implicitWidth: modTxt.implicitWidth + 18
                        radius: 12
                        color: win.red
                        Text {
                            id: modTxt; anchors.centerIn: parent
                            text: "MOD"; color: "#FFFFFF"
                            font.family: win.fontDisplay
                            font.pixelSize: 12; font.weight: Font.Bold; font.letterSpacing: 0.6
                        }
                    }
                }

                Item { Layout.fillWidth: true }

                // 4 Status Pills with brief hover tooltips
                RowLayout {
                    spacing: 8
                    TopStatusPill {
                        name: "boot9"; ok: app.boot9Ok; cyanStyle: true; onClicked: app.chooseKeys()
                        tip: app.tr.tip_boot9
                    }
                    TopStatusPill {
                        name: "seeddb"; ok: app.seeddbOk; onClicked: app.chooseKeys()
                        tip: app.tr.tip_seeddb
                    }
                    TopStatusPill {
                        name: "otp"; ok: app.otpOk; onClicked: app.chooseOtp()
                        tip: app.tr.tip_otp
                    }
                    TopStatusPill {
                        name: "SysFiles"; ok: app.sysOk; onClicked: app.chooseSystem()
                        tip: app.tr.tip_sys
                    }
                }

                Item { Layout.preferredWidth: 8 }

                // Direct Report / Issues button (report bugs, errors, suggestions)
                Rectangle {
                    id: topIssueBtn
                    implicitHeight: 30; implicitWidth: topIssueRow.implicitWidth + 22; radius: 15
                    color: topIssueMa.containsMouse ? win.pillActiveBg : win.inputBg
                    border.width: 1; border.color: topIssueMa.containsMouse ? win.cyan : win.borderLight
                    Behavior on color { ColorAnimation { duration: 120 } }
                    Behavior on border.color { ColorAnimation { duration: 120 } }
                    RowLayout {
                        id: topIssueRow
                        anchors.centerIn: parent; spacing: 6
                        NavIcon { width: 15; height: 15; kind: "issue"; strokeColor: topIssueMa.containsMouse ? win.cyanBright : win.cyan }
                        Text {
                            text: app.tr.btn_issues_short
                            color: topIssueMa.containsMouse ? win.cyanBright : (win.isDark ? "#FFFFFF" : win.textPrimary)
                            font.family: win.fontBody; font.pixelSize: 11; font.weight: Font.DemiBold
                        }
                    }
                    MouseArea {
                        id: topIssueMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: app.openReportModal()
                    }
                    ToolTip {
                        visible: topIssueMa.containsMouse
                        delay: 220; timeout: 5000
                        y: topIssueBtn.height + 6
                        contentItem: Text {
                            text: app.tr.tip_issues
                            color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 12
                            wrapMode: Text.WordWrap; width: Math.min(implicitWidth, 260)
                        }
                        background: Rectangle { radius: 8; color: win.cardColor; border.width: 1; border.color: win.cyan }
                    }
                }

                Item { Layout.preferredWidth: 6 }

                // Quick Light / Dark Theme Toggle Button
                Rectangle {
                    id: topThemeBtn
                    implicitHeight: 30; implicitWidth: 34; radius: 15
                    color: topThemeMa.containsMouse ? win.pillHoverBg : win.inputBg
                    border.width: 1; border.color: topThemeMa.containsMouse ? win.cyan : win.borderLight
                    Behavior on color { ColorAnimation { duration: 120 } }
                    Behavior on border.color { ColorAnimation { duration: 120 } }
                    Text {
                        anchors.centerIn: parent
                        text: win.isDark ? "☾" : "☀"
                        color: topThemeMa.containsMouse ? win.cyanBright : (win.isDark ? "#93C5FD" : "#D97706")
                        font.pixelSize: 15
                    }
                    MouseArea {
                        id: topThemeMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: app.setThemeMode(win.isDark ? "light" : "dark")
                    }
                    ToolTip {
                        visible: topThemeMa.containsMouse
                        delay: 220; timeout: 4000
                        y: topThemeBtn.height + 6
                        contentItem: Text {
                            text: app.tr.tip_toggle_theme || "Cambiar entre tema claro y oscuro"
                            color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 12
                        }
                        background: Rectangle { radius: 8; color: win.cardColor; border.width: 1; border.color: win.cyan }
                    }
                }

                Item { Layout.preferredWidth: 6 }

                // Compact 8-Language Selector Dropdown
                Rectangle {
                    id: topLangBtn
                    implicitHeight: 30; implicitWidth: topLangRow.implicitWidth + 20; radius: 15
                    color: topLangMa.containsMouse || topLangPopup.opened ? win.pillHoverBg : win.inputBg
                    border.width: 1; border.color: topLangPopup.opened ? win.cyan : win.borderLight
                    RowLayout {
                        id: topLangRow
                        anchors.centerIn: parent; spacing: 6
                        Text { text: "🌐"; font.pixelSize: 12 }
                        Text {
                            text: win.langShort(app.uiLang)
                            color: win.cyanBright; font.family: win.fontBody; font.pixelSize: 11; font.weight: Font.Bold
                        }
                        Text { text: topLangPopup.opened ? "▴" : "▾"; color: win.textMuted; font.pixelSize: 11 }
                    }
                    MouseArea {
                        id: topLangMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: topLangPopup.opened ? topLangPopup.close() : topLangPopup.open()
                    }
                    Popup {
                        id: topLangPopup
                        x: topLangBtn.width - width
                        y: topLangBtn.height + 6
                        width: 224
                        padding: 6
                        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
                        background: Rectangle {
                            radius: 12; color: win.cardColor; border.width: 1; border.color: win.borderLight
                        }
                        contentItem: ColumnLayout {
                            spacing: 3
                            // Auto (System)
                            Rectangle {
                                id: topAutoOpt
                                Layout.fillWidth: true; implicitHeight: 32; radius: 7
                                property bool sel: app.uiLangPref === "auto"
                                color: topAutoOpt.sel ? win.pillActiveBg : (tlAutoMa.containsMouse ? win.pillHoverBg : "transparent")
                                RowLayout {
                                    anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; spacing: 8
                                    Text {
                                        text: "OS"
                                        color: topAutoOpt.sel ? win.cyanBright : win.textMuted
                                        font.family: win.fontMono; font.pixelSize: 11; font.weight: Font.Bold
                                        Layout.preferredWidth: 24
                                    }
                                    Text {
                                        text: app.tr.lang_auto
                                        color: topAutoOpt.sel ? win.cyanBright : win.textPrimary
                                        font.family: win.fontBody; font.pixelSize: 12; font.weight: topAutoOpt.sel ? Font.DemiBold : Font.Normal
                                        Layout.fillWidth: true; elide: Text.ElideRight
                                    }
                                    Text { visible: topAutoOpt.sel; text: "✓"; color: win.cyanBright; font.pixelSize: 12; font.weight: Font.Bold }
                                }
                                MouseArea {
                                    id: tlAutoMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: { app.setUiLanguage("auto"); topLangPopup.close() }
                                }
                            }
                            Rectangle { Layout.fillWidth: true; height: 1; color: win.borderColor }
                            Repeater {
                                model: app.languages
                                delegate: Rectangle {
                                    id: topLangOpt
                                    Layout.fillWidth: true; implicitHeight: 30; radius: 7
                                    property bool sel: app.uiLangPref === modelData.code
                                    color: topLangOpt.sel ? win.pillActiveBg : (tlOptMa.containsMouse ? win.pillHoverBg : "transparent")
                                    RowLayout {
                                        anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; spacing: 8
                                        Text {
                                            text: modelData.short
                                            color: topLangOpt.sel ? win.cyanBright : win.textMuted
                                            font.family: win.fontMono; font.pixelSize: 11; font.weight: Font.Bold
                                            Layout.preferredWidth: 24
                                        }
                                        Text {
                                            text: modelData.native
                                            color: topLangOpt.sel ? win.cyanBright : win.textPrimary
                                            font.family: win.fontBody; font.pixelSize: 12; font.weight: topLangOpt.sel ? Font.DemiBold : Font.Normal
                                            Layout.fillWidth: true
                                        }
                                        Text { visible: topLangOpt.sel; text: "✓"; color: win.cyanBright; font.pixelSize: 12; font.weight: Font.Bold }
                                    }
                                    MouseArea {
                                        id: tlOptMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: { app.setUiLanguage(modelData.code); topLangPopup.close() }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        // ==================== STARTUP UPDATE NOTIFICATION BANNER ====================
        Rectangle {
            visible: app.updateState === "available" || app.updateState === "ready"
            Layout.fillWidth: true
            Layout.preferredHeight: 44
            color: win.cyanPillBg
            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: win.cyanPillBorder }
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: 20; anchors.rightMargin: 18; spacing: 12
                NavIcon { width: 18; height: 18; kind: "refresh"; strokeColor: win.cyanBright }
                Text {
                    text: app.updateState === "ready"
                        ? (app.tr.upd_ready_banner + " " + (app.updateTitle || ""))
                        : (app.tr.upd_avail_banner + " " + (app.updateTitle || "3Dii-U Builder MOD"))
                    color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 13; font.weight: Font.DemiBold
                    Layout.fillWidth: true; elide: Text.ElideRight
                }
                ActionPill {
                    implicitHeight: 30; primary: true
                    label: app.updateState === "ready" ? app.tr.btn_restart_now : app.tr.btn_install_update
                    onClicked: app.updateState === "ready" ? app.restartForUpdate() : app.startUpdate()
                }
                Text {
                    text: "✕"; color: win.textMuted; font.pixelSize: 14; font.weight: Font.Bold
                    MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: app.laterUpdate() }
                }
            }
        }

        // ==================== BODY ====================
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            // ==================== LEFT ICON RAIL (108 px compact, 32px bold icons, readable labels) ====================
            Rectangle {
                Layout.preferredWidth: 108
                Layout.fillHeight: true
                color: win.railColor
                clip: true
                Rectangle {
                    anchors.right: parent.right; width: 1; height: parent.height
                    color: win.borderColor
                }

                ColumnLayout {
                    anchors.fill: parent
                    anchors.topMargin: 16
                    anchors.bottomMargin: 12
                    spacing: 8

                    Repeater {
                        model: [
                            { id: "build",    icon: "build",    label: app.tr.nav_build },
                            { id: "recent",   icon: "recent",   label: app.tr.nav_recent },
                            { id: "transfer", icon: "transfer", label: app.tr.nav_transfer },
                            { id: "settings", icon: "settings", label: app.tr.nav_settings },
                            { id: "compat",   icon: "compat",   label: app.tr.nav_compat }
                        ]
                        delegate: Item {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 80
                            property bool isActive: win.page === modelData.id

                            // Cyan-left to Red-right glowing active background
                            Rectangle {
                                anchors.fill: parent
                                anchors.leftMargin: 4; anchors.rightMargin: 4
                                radius: 12
                                visible: isActive || navMa.containsMouse
                                gradient: Gradient {
                                    orientation: Gradient.Horizontal
                                    GradientStop { position: 0.0; color: isActive ? win.railAct0 : win.railHoverBg }
                                    GradientStop { position: 0.6; color: isActive ? win.railAct1 : win.railHoverBg }
                                    GradientStop { position: 1.0; color: isActive ? win.railAct2 : win.railHoverBg }
                                }
                            }
                            // Left Cyan accent bar
                            Rectangle {
                                visible: isActive
                                width: 3.5; height: 48; radius: 2
                                anchors.left: parent.left; anchors.verticalCenter: parent.verticalCenter
                                color: win.cyan
                            }
                            // Right Red accent bar
                            Rectangle {
                                visible: isActive
                                width: 3.5; height: 48; radius: 2
                                anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                                color: win.red
                            }

                            ColumnLayout {
                                anchors.centerIn: parent
                                spacing: 7
                                NavIcon {
                                    Layout.alignment: Qt.AlignHCenter
                                    width: 32; height: 32
                                    kind: modelData.icon
                                    strokeColor: isActive ? win.cyanBright : win.textMuted
                                }
                                Text {
                                    Layout.alignment: Qt.AlignHCenter
                                    Layout.preferredWidth: 98
                                    text: modelData.label
                                    color: isActive ? win.cyanBright : win.textMuted
                                    font.family: win.fontBody
                                    font.pixelSize: modelData.label.length > 14 ? 11 : 13
                                    lineHeight: 1.08
                                    wrapMode: Text.WordWrap
                                    maximumLineCount: 2
                                    font.weight: isActive ? Font.Bold : Font.DemiBold
                                    horizontalAlignment: Text.AlignHCenter
                                }
                            }
                            MouseArea {
                                id: navMa
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: win.page = modelData.id
                            }
                        }
                    }

                    Item { Layout.fillHeight: true }

                    // Ayuda & Acerca de pinned cleanly at the bottom
                    Repeater {
                        model: [
                            { id: "help",  icon: "help", label: app.tr.nav_help },
                            { id: "about", icon: "info", label: app.tr.nav_about }
                        ]
                        delegate: Item {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 68
                            property bool isActive: win.page === modelData.id

                            Rectangle {
                                anchors.fill: parent
                                anchors.leftMargin: 4; anchors.rightMargin: 4
                                radius: 12
                                visible: isActive || botMa.containsMouse
                                gradient: Gradient {
                                    orientation: Gradient.Horizontal
                                    GradientStop { position: 0.0; color: isActive ? win.railAct0 : win.railHoverBg }
                                    GradientStop { position: 0.6; color: isActive ? win.railAct1 : win.railHoverBg }
                                    GradientStop { position: 1.0; color: isActive ? win.railAct2 : win.railHoverBg }
                                }
                            }
                            Rectangle {
                                visible: isActive; width: 3.5; height: 40; radius: 2
                                anchors.left: parent.left; anchors.verticalCenter: parent.verticalCenter; color: win.cyan
                            }
                            Rectangle {
                                visible: isActive; width: 3.5; height: 40; radius: 2
                                anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; color: win.red
                            }
                            ColumnLayout {
                                anchors.centerIn: parent; spacing: 5
                                NavIcon {
                                    Layout.alignment: Qt.AlignHCenter; width: 28; height: 28
                                    kind: modelData.icon
                                    strokeColor: isActive ? win.cyanBright : win.textMuted
                                }
                                Text {
                                    Layout.alignment: Qt.AlignHCenter
                                    Layout.preferredWidth: 100
                                    text: modelData.label
                                    color: isActive ? win.cyanBright : win.textMuted
                                    font.family: win.fontBody; font.pixelSize: 12
                                    font.weight: isActive ? Font.Bold : Font.DemiBold
                                    horizontalAlignment: Text.AlignHCenter
                                }
                            }
                            MouseArea {
                                id: botMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: win.page = modelData.id
                            }
                        }
                    }
                }
            }

            // ==================== CENTER + RIGHT WORKSPACE ====================
            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true

                // ==================== PAGE 1: BUILD (EXACT MOCKUP 1) ====================
                RowLayout {
                    visible: win.page === "build"
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 16

                    // CENTER 3-CARD STACK
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        spacing: 14

                        // ---- CARD 1: SELECTED GAME HEADER ----
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: app.hasGame ? 148 : 185
                            radius: 14
                            color: win.cardColor
                            border.width: 1
                            border.color: app.hasGame ? win.borderColor : Qt.rgba(0, 0.74, 0.92, 0.45)

                            // Empty state (no game selected yet)
                            ColumnLayout {
                                visible: !app.hasGame
                                anchors.centerIn: parent
                                spacing: 10
                                Rectangle {
                                    Layout.alignment: Qt.AlignHCenter
                                    width: 48; height: 48; radius: 24
                                    color: "#102838"; border.width: 1.5; border.color: win.cyan
                                    Text { anchors.centerIn: parent; text: "+"; color: win.cyanBright; font.pixelSize: 28; font.weight: Font.Bold }
                                }
                                Text {
                                    Layout.alignment: Qt.AlignHCenter
                                    text: app.tr.select_game_title
                                    color: win.textPrimary; font.pixelSize: 17; font.weight: Font.Bold
                                }
                                Text {
                                    Layout.alignment: Qt.AlignHCenter
                                    text: app.tr.select_game_sub
                                    color: win.textMuted; font.pixelSize: 12
                                }
                                RowLayout {
                                    Layout.alignment: Qt.AlignHCenter
                                    spacing: 10
                                    ActionPill {
                                        label: app.tr.btn_choose_game
                                        primary: true
                                        onClicked: app.chooseGame()
                                    }
                                    SoftButton {
                                        label: app.tr.btn_games_dir
                                        implicitHeight: 34
                                        onClicked: app.openGamesDirectory()
                                    }
                                }
                            }

                            // Selected game (exact mockup 1)
                            RowLayout {
                                visible: app.hasGame
                                anchors.fill: parent
                                anchors.margins: 16
                                spacing: 18

                                // 3DS Cover / Icon thumbnail
                                Rectangle {
                                    Layout.preferredWidth: 114
                                    Layout.preferredHeight: 114
                                    radius: 10
                                    color: win.cardInner
                                    border.width: 1; border.color: win.borderLight
                                    clip: true
                                    Image {
                                        anchors.fill: parent
                                        source: app.tileUrl || app.iconArtUrl || app.icon
                                        fillMode: Image.PreserveAspectCrop; smooth: true
                                    }
                                    MouseArea {
                                        anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                        onClicked: app.chooseGame()
                                    }
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    spacing: 10

                                    // Game Title + Change button
                                    RowLayout {
                                        Layout.fillWidth: true
                                        spacing: 10
                                        Text {
                                            text: app.gameName
                                            color: win.textPrimary
                                            font.family: win.fontDisplay
                                            font.pixelSize: 27
                                            font.weight: Font.Bold
                                            font.letterSpacing: 0.2
                                            elide: Text.ElideRight
                                            Layout.fillWidth: true
                                        }
                                        Rectangle {
                                            visible: app.editingQueueIndex >= 0
                                            implicitHeight: 26; implicitWidth: edTag.implicitWidth + 18; radius: 13
                                            color: "#103344"; border.width: 1; border.color: win.cyan
                                            Text {
                                                id: edTag; anchors.centerIn: parent
                                                text: app.tr.queue_editing_badge + " #" + (app.editingQueueIndex + 1)
                                                color: win.cyanBright; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.Bold
                                            }
                                        }
                                        SoftButton { label: app.tr.btn_change_game; implicitHeight: 30; onClicked: app.chooseGame() }
                                        ActionPill {
                                            label: app.tr.btn_games_dir
                                            implicitHeight: 30
                                            active: app.gamesDir !== ""
                                            onClicked: app.openGamesDirectory()
                                        }
                                    }

                                    // 3 Colored Badges: Region (Cyan) · TitleID (Green) · Status (Red)
                                    RowLayout {
                                        spacing: 8
                                        Rectangle {
                                            implicitHeight: 24; implicitWidth: rTxt.implicitWidth + 18; radius: 12
                                            color: "#1AA3D6"
                                            Text { id: rTxt; anchors.centerIn: parent; text: app.meta.split("·")[0].trim() || "3DS"; color: "#FFFFFF"; font.pixelSize: 12; font.weight: Font.Bold }
                                        }
                                        Rectangle {
                                            visible: app.meta.indexOf("·") >= 0
                                            implicitHeight: 24; implicitWidth: idTxt.implicitWidth + 18; radius: 12
                                            color: win.emeraldFill; border.width: 1; border.color: win.emeraldBorder
                                            Text { id: idTxt; anchors.centerIn: parent; text: app.meta.indexOf("·") >= 0 ? app.meta.split("·")[1].trim() : ""; color: win.emeraldBadgeTxt; font.pixelSize: 12; font.family: win.fontMono }
                                        }
                                        Rectangle {
                                            visible: app.badge !== ""
                                            implicitHeight: 24; implicitWidth: stTxt.implicitWidth + 18; radius: 12
                                            color: app.known ? win.emeraldFill : win.red
                                            border.width: app.known ? 1 : 0; border.color: win.emeraldBorder
                                            Text { id: stTxt; anchors.centerIn: parent; text: app.badge; color: app.known ? win.emeraldBadgeTxt : "#FFFFFF"; font.pixelSize: 12; font.weight: Font.DemiBold }
                                        }
                                    }

                                    // 4 Quick Extra Pills: + Actualización · + DLC · + Mod · + Partida 3DS
                                    RowLayout {
                                        spacing: 8
                                        ActionPill {
                                            implicitHeight: 30
                                            label: "+ " + app.tr.btn_update + (app.hasUpdate ? " ✓" : "")
                                            active: app.hasUpdate
                                            onClicked: app.hasUpdate ? app.removeExtra("update") : app.chooseExtra("update")
                                        }
                                        ActionPill {
                                            implicitHeight: 30
                                            label: "+ " + app.tr.btn_dlc + (app.hasDlc ? " ✓" : "")
                                            active: app.hasDlc
                                            onClicked: app.hasDlc ? app.removeExtra("dlc") : app.chooseExtra("dlc")
                                        }
                                        ActionPill {
                                            id: modPillBtn
                                            implicitHeight: 30
                                            label: "+ " + app.tr.btn_mod + (app.hasMod ? " ✓" : "")
                                            active: app.hasMod
                                            onClicked: app.hasMod ? app.removeExtra("mod") : modPickMenu.open()
                                            Menu {
                                                id: modPickMenu
                                                y: modPillBtn.height + 4
                                                background: Rectangle {
                                                    implicitWidth: 270
                                                    radius: 10
                                                    color: win.cardColor
                                                    border.width: 1
                                                    border.color: win.borderLight
                                                }
                                                MenuItem {
                                                    text: app.tr.mod_pick_file || "Archivo (.zip / .7z / .rar / .xdelta)"
                                                    contentItem: Text { text: parent.text; color: win.textPrimary; font.pixelSize: 12; verticalAlignment: Text.AlignVCenter }
                                                    background: Rectangle { radius: 6; color: parent.highlighted ? win.cyanPillBg : "transparent" }
                                                    onTriggered: app.chooseMod("file")
                                                }
                                                MenuItem {
                                                    text: app.tr.mod_pick_folder || "Carpeta de Mod / Texture Pack"
                                                    contentItem: Text { text: parent.text; color: win.textPrimary; font.pixelSize: 12; verticalAlignment: Text.AlignVCenter }
                                                    background: Rectangle { radius: 6; color: parent.highlighted ? win.cyanPillBg : "transparent" }
                                                    onTriggered: app.chooseMod("folder")
                                                }
                                            }
                                        }
                                        ActionPill {
                                            implicitHeight: 30
                                            label: app.tr.btn_gamebanana || "GameBanana"
                                            onClicked: app.openGameBanana()
                                        }
                                        ActionPill {
                                            implicitHeight: 30
                                            label: "+ " + app.tr.btn_save + (app.hasSave ? " ✓" : "")
                                            active: app.hasSave
                                            onClicked: app.hasSave ? app.removeSave() : app.bringSave()
                                        }
                                    }
                                    // Separate WUP / Copy Vanilla Save options when a Mod or HD Texture Pack is active
                                    RowLayout {
                                        visible: app.hasGame && (app.hasMod || app.hdPackEnabled)
                                        Layout.fillWidth: true
                                        spacing: 14
                                        RowLayout {
                                            spacing: 6
                                            RedSwitch {
                                                checked: app.separateMod
                                                switchEnabled: !app.building
                                                onToggled: function(v) { app.setSeparateMod(v) }
                                            }
                                            Text {
                                                text: app.tr.mod_separate_wup || "Instalar aparte (WUP separado)"
                                                color: win.textPrimary
                                                font.family: win.fontBody; font.pixelSize: 12
                                            }
                                        }
                                        RowLayout {
                                            visible: app.separateMod && !app.hasSave
                                            spacing: 6
                                            RedSwitch {
                                                checked: app.vanillaSave
                                                switchEnabled: !app.building
                                                onToggled: function(v) { app.setVanillaSave(v) }
                                            }
                                            Text {
                                                text: app.tr.mod_copy_vanilla_save || "Copiar partida del juego original"
                                                color: win.textMuted
                                                font.family: win.fontBody; font.pixelSize: 12
                                            }
                                        }
                                        Item { Layout.fillWidth: true }
                                    }
                                }
                            }
                        }

                        // ---- CARD 2: PREVISUALIZACIÓN DE ARTE WII U (EXACT WII U VC TEMPLATE 16:9 + ICON) ----
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            radius: 14
                            color: win.cardColor
                            border.width: 1
                            border.color: win.borderColor

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 18
                                spacing: 12

                                RowLayout {
                                    Layout.fillWidth: true
                                    Text {
                                        text: app.tr.art_preview_title
                                        color: win.textPrimary
                                        font.family: win.fontDisplay
                                        font.pixelSize: 19
                                        font.weight: Font.DemiBold
                                        Layout.fillWidth: true
                                    }

                                    // Compact 3-way Boot Sound Slider (Virtual Console | Jingle ROM | Personalizado)
                                    RowLayout {
                                        spacing: 8
                                        Text {
                                            text: app.tr.boot_sound_label
                                            color: win.textPrimary
                                            font.family: win.fontDisplay; font.pixelSize: 13; font.weight: Font.DemiBold
                                        }
                                        Rectangle {
                                            id: soundSlider
                                            readonly property int activeIdx: app.bootSoundMode === "jingle" ? 1 : (app.bootSoundMode === "custom" ? 2 : 0)
                                            readonly property real segW: 108
                                            implicitHeight: 30; implicitWidth: segW * 3 + 6; radius: 15
                                            color: win.inputBg; border.width: 1; border.color: win.borderLight
                                            Rectangle {
                                                y: 3
                                                x: 3 + soundSlider.activeIdx * soundSlider.segW
                                                width: soundSlider.segW
                                                height: parent.height - 6
                                                radius: 12
                                                color: win.cyan
                                                Behavior on x { NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }
                                            }
                                            RowLayout {
                                                anchors.fill: parent; anchors.margins: 3; spacing: 0
                                                Repeater {
                                                    model: [
                                                        { id: "vc",     label: app.tr.boot_sound_vc },
                                                        { id: "jingle", label: app.tr.boot_sound_jingle },
                                                        { id: "custom", label: app.tr.boot_sound_custom }
                                                    ]
                                                    delegate: Item {
                                                        Layout.preferredWidth: soundSlider.segW; Layout.fillHeight: true
                                                        property bool sel: app.bootSoundMode === modelData.id
                                                        Text {
                                                            anchors.centerIn: parent
                                                            width: parent.width - 8
                                                            text: modelData.label
                                                            elide: Text.ElideRight
                                                            horizontalAlignment: Text.AlignHCenter
                                                            color: sel ? "#07131A" : win.textMuted
                                                            font.family: win.fontBody; font.pixelSize: 11; font.weight: Font.Bold
                                                        }
                                                        MouseArea {
                                                            anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                                            onClicked: app.setBootSoundMode(modelData.id)
                                                        }
                                                    }
                                                }
                                            }
                                            MouseArea {
                                                id: soundTipMa; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton
                                            }
                                            ToolTip {
                                                visible: soundTipMa.containsMouse
                                                delay: 280; timeout: 6000
                                                y: soundSlider.height + 6
                                                contentItem: Text {
                                                    text: app.tr.boot_sound_tip
                                                    color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 12
                                                    wrapMode: Text.WordWrap; width: Math.min(implicitWidth, 280)
                                                }
                                                background: Rectangle { radius: 8; color: win.cardColor; border.width: 1; border.color: win.cyan }
                                            }
                                        }
                                        SoftButton {
                                            visible: app.bootSoundMode === "custom"
                                            implicitHeight: 30
                                            enabledBtn: app.hasGame
                                            label: app.hasGameSound ? ("✓ " + app.tr.btn_change) : ".wav / .btsnd"
                                            onClicked: app.chooseGameSound()
                                        }
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    spacing: 14

                                    // 1. Pantalla TV (Clean sub-card with header + 16:9 VC preview + action row)
                                    Rectangle {
                                        Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 1
                                        radius: 12; color: win.cardInner; border.width: 1; border.color: win.borderColor
                                        ColumnLayout {
                                            anchors.fill: parent; anchors.margins: 12; spacing: 10
                                            RowLayout {
                                                Layout.fillWidth: true
                                                Text { text: app.tr.preview_tv; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 13; font.weight: Font.DemiBold; Layout.fillWidth: true }
                                                Text { text: "16:9"; color: win.textMuted; font.family: win.fontMono; font.pixelSize: 10; font.weight: Font.Bold }
                                            }
                                            Item {
                                                Layout.fillWidth: true; Layout.fillHeight: true
                                                Rectangle {
                                                    id: tvBox
                                                    readonly property real wFit: Math.min(parent.width, parent.height * 16 / 9)
                                                    width: Math.max(120, wFit)
                                                    height: width * 9 / 16
                                                    anchors.centerIn: parent
                                                    radius: 9
                                                    color: win.bgColor
                                                    border.width: 1; border.color: win.borderLight
                                                    clip: true
                                                    StartupPreview_qt5 {
                                                        anchors.fill: parent
                                                        kind: "tv"
                                                        visible: app.hasGame
                                                        onActivated: function(k) { win.zoomKind = k }
                                                    }
                                                    Image {
                                                        anchors.fill: parent; visible: !app.hasGame
                                                        source: app.templateUrl; fillMode: Image.PreserveAspectFit; opacity: 0.32; smooth: true
                                                    }
                                                }
                                            }
                                            RowLayout {
                                                Layout.alignment: Qt.AlignHCenter; spacing: 6
                                                SoftButton { label: app.tr.btn_change; implicitHeight: 30; enabledBtn: app.hasGame; onClicked: app.chooseArt() }
                                                SoftButton { visible: app.hasArt; label: app.tr.btn_remove; implicitHeight: 30; enabledBtn: app.hasGame; onClicked: app.removeArt() }
                                            }
                                        }
                                    }

                                    // 2. Pantalla GamePad (Clean sub-card with header + 16:9 VC preview + action row)
                                    Rectangle {
                                        Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 1
                                        radius: 12; color: win.cardInner; border.width: 1; border.color: win.borderColor
                                        ColumnLayout {
                                            anchors.fill: parent; anchors.margins: 12; spacing: 10
                                            RowLayout {
                                                Layout.fillWidth: true
                                                Text { text: app.tr.preview_gamepad; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 13; font.weight: Font.DemiBold; Layout.fillWidth: true }
                                                Text { text: "16:9"; color: win.textMuted; font.family: win.fontMono; font.pixelSize: 10; font.weight: Font.Bold }
                                            }
                                            Item {
                                                Layout.fillWidth: true; Layout.fillHeight: true
                                                Rectangle {
                                                    id: padBox
                                                    readonly property real wFit: Math.min(parent.width, parent.height * 16 / 9)
                                                    width: Math.max(120, wFit)
                                                    height: width * 9 / 16
                                                    anchors.centerIn: parent
                                                    radius: 9
                                                    color: win.bgColor
                                                    border.width: 1; border.color: win.borderLight
                                                    clip: true
                                                    StartupPreview_qt5 {
                                                        anchors.fill: parent
                                                        kind: "pad"
                                                        visible: app.hasGame
                                                        onActivated: function(k) { win.zoomKind = k }
                                                    }
                                                    Image {
                                                        anchors.fill: parent; visible: !app.hasGame
                                                        source: app.templateUrl; fillMode: Image.PreserveAspectFit; opacity: 0.32; smooth: true
                                                    }
                                                }
                                            }
                                            RowLayout {
                                                Layout.alignment: Qt.AlignHCenter; spacing: 6
                                                SoftButton { label: app.tr.btn_change; implicitHeight: 30; enabledBtn: app.hasGame; onClicked: app.choosePadArt() }
                                                SoftButton { visible: app.hasPadArt; label: app.tr.btn_remove; implicitHeight: 30; enabledBtn: app.hasGame; onClicked: app.removePadArt() }
                                            }
                                        }
                                    }

                                    // 3. Icono Wii U (Clean sub-card with header + 1:1 VC frame + ROM/Portada slider)
                                    Rectangle {
                                        Layout.fillWidth: false; Layout.fillHeight: true
                                        Layout.preferredWidth: 214; Layout.minimumWidth: 204; Layout.maximumWidth: 224
                                        radius: 12; color: win.cardInner; border.width: 1; border.color: win.borderColor
                                        ColumnLayout {
                                            anchors.fill: parent; anchors.margins: 12; spacing: 10
                                            RowLayout {
                                                Layout.fillWidth: true
                                                Text { text: app.tr.preview_icon; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 13; font.weight: Font.DemiBold; Layout.fillWidth: true }
                                                Text { text: "1:1"; color: win.textMuted; font.family: win.fontMono; font.pixelSize: 10; font.weight: Font.Bold }
                                            }
                                            Item {
                                                Layout.fillWidth: true; Layout.fillHeight: true
                                                Rectangle {
                                                    id: vcFrame
                                                    width: Math.min(parent.width - 12, parent.height - 6, 146)
                                                    height: width
                                                    anchors.centerIn: parent
                                                    radius: width * 0.16
                                                    gradient: Gradient {
                                                        GradientStop { position: 0.0; color: "#D6ECFA" }
                                                        GradientStop { position: 0.5; color: "#A9CBE2" }
                                                        GradientStop { position: 1.0; color: "#88B0CE" }
                                                    }
                                                    Rectangle {
                                                        anchors.fill: parent; anchors.margins: 6
                                                        radius: parent.radius - 5; color: win.bgColor; clip: true
                                                        Image {
                                                            anchors.fill: parent
                                                            source: app.hasGame ? (app.iconFromRom ? app.icon : (app.iconArtUrl || app.artUrl || app.icon)) : app.newLogoUrl
                                                            fillMode: app.hasGame ? Image.PreserveAspectCrop : Image.PreserveAspectFit
                                                            smooth: true; mipmap: true
                                                            opacity: app.hasGame ? 1.0 : 0.40
                                                        }
                                                        MouseArea {
                                                            anchors.fill: parent; enabled: app.hasGame; cursorShape: Qt.PointingHandCursor
                                                            onClicked: win.zoomKind = "icon"
                                                        }
                                                    }
                                                }
                                            }
                                            RowLayout {
                                                Layout.alignment: Qt.AlignHCenter; spacing: 6
                                                Rectangle {
                                                    implicitHeight: 30; implicitWidth: 106; radius: 15
                                                    opacity: app.hasGame ? 1.0 : 0.45
                                                    color: win.inputBg; border.width: 1; border.color: win.borderLight
                                                    Rectangle {
                                                        y: 3
                                                        x: app.iconFromRom ? 3 : parent.width / 2
                                                        width: parent.width / 2 - 3
                                                        height: parent.height - 6
                                                        radius: 12
                                                        color: win.cyan
                                                        Behavior on x { NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }
                                                    }
                                                    RowLayout {
                                                        anchors.fill: parent; anchors.margins: 3; spacing: 0
                                                        Item {
                                                            Layout.fillWidth: true; Layout.fillHeight: true
                                                            Text {
                                                                anchors.centerIn: parent; text: app.tr.icon_mode_rom
                                                                color: app.iconFromRom ? "#07131A" : win.textMuted
                                                                font.family: win.fontBody; font.pixelSize: 11; font.weight: Font.Bold
                                                            }
                                                            MouseArea { anchors.fill: parent; enabled: app.hasGame; cursorShape: Qt.PointingHandCursor; onClicked: app.setIconFromRom(true) }
                                                        }
                                                        Item {
                                                            Layout.fillWidth: true; Layout.fillHeight: true
                                                            Text {
                                                                anchors.centerIn: parent; text: app.tr.icon_mode_art
                                                                color: !app.iconFromRom ? "#07131A" : win.textMuted
                                                                font.family: win.fontBody; font.pixelSize: 11; font.weight: Font.Bold
                                                            }
                                                            MouseArea { anchors.fill: parent; enabled: app.hasGame; cursorShape: Qt.PointingHandCursor; onClicked: app.setIconFromRom(false) }
                                                        }
                                                    }
                                                }
                                                SoftButton { label: app.tr.btn_change; implicitHeight: 30; enabledBtn: app.hasGame; onClicked: app.chooseIcon() }
                                            }
                                        }
                                    }
                                }
                            }
                        }

                        // ---- CARD 3: BOTTOM ACTION BAR (EXACT MOCKUP 1) ----
                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: bottomActionCol.implicitHeight + 20
                            Layout.preferredHeight: implicitHeight
                            radius: 14
                            color: win.cardColor
                            border.width: 1
                            border.color: win.borderColor

                            ColumnLayout {
                                id: bottomActionCol
                                anchors.left: parent.left; anchors.right: parent.right
                                anchors.top: parent.top
                                anchors.leftMargin: 16; anchors.rightMargin: 16
                                anchors.topMargin: 10
                                spacing: 8

                                // CTGP-7 Wii U Edition strip (paused — visible but disabled until full support is ready)
                                Rectangle {
                                    visible: app.isMarioKart7
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 40
                                    radius: 9
                                    color: win.inputBg
                                    border.width: 1
                                    border.color: win.borderLight
                                    opacity: 0.62
                                    enabled: false

                                    RowLayout {
                                        anchors.fill: parent
                                        anchors.leftMargin: 12; anchors.rightMargin: 10
                                        spacing: 10

                                        RedSwitch {
                                            checked: false
                                            enabled: false
                                        }

                                        ColumnLayout {
                                            Layout.fillWidth: true
                                            spacing: 0
                                            Text {
                                                text: app.tr.ctgp7_title || "Integrar CTGP-7 (Edición Wii U)"
                                                color: win.textMuted
                                                font.pixelSize: 12
                                                font.weight: Font.DemiBold
                                            }
                                            Text {
                                                text: app.tr.ctgp7_disabled_msg || "Modo Experimental - Desactivado temporalmente"
                                                color: win.textMuted
                                                font.pixelSize: 10
                                                elide: Text.ElideRight
                                                Layout.fillWidth: true
                                            }
                                        }
                                    }
                                }

                                // Compact side-by-side row for HD Texture Pack + Experimental LAN Local Multiplayer
                                RowLayout {
                                    visible: app.outputFormat !== "wup-update" && (app.hdPackAvailable || app.hasGame)
                                    Layout.fillWidth: true
                                    spacing: 10

                                    // HD Texture Pack toggle (visible when a local TXP1 HD pack exists for this title)
                                    Rectangle {
                                        visible: app.hdPackAvailable
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 40
                                        radius: 9
                                        color: win.inputBg
                                        border.width: 1
                                        border.color: app.hdPackEnabled ? win.cyan : win.borderLight

                                        RowLayout {
                                            anchors.fill: parent
                                            anchors.leftMargin: 10; anchors.rightMargin: 10
                                            spacing: 8

                                            RedSwitch {
                                                checked: app.hdPackEnabled
                                                switchEnabled: !app.building
                                                onToggled: function(v) { app.setHdPackEnabled(v) }
                                            }

                                            ColumnLayout {
                                                Layout.fillWidth: true
                                                spacing: 0
                                                Text {
                                                    text: app.tr.hd_pack_title || "Integrar Texturas HD"
                                                    color: app.hdPackEnabled ? win.cyanBright : win.textPrimary
                                                    font.pixelSize: 11
                                                    font.weight: Font.DemiBold
                                                    elide: Text.ElideRight
                                                    Layout.fillWidth: true
                                                }
                                                Text {
                                                    text: (app.hdPackEnabled
                                                        ? (app.tr.hd_pack_sub_on || "Activado · {info}")
                                                        : (app.tr.hd_pack_sub_off || "Pack HD local detectado ({info}) · Activar a voluntad")
                                                    ).replace("{info}", app.hdPackInfo || "")
                                                    color: app.hdPackEnabled ? win.textPrimary : win.textMuted
                                                    font.pixelSize: 10
                                                    elide: Text.ElideRight
                                                    Layout.fillWidth: true
                                                }
                                            }
                                        }
                                    }

                                    // Experimental Direct LAN Local Multiplayer toggle (available for all games; coexists with Citra Rooms)
                                    Rectangle {
                                        visible: app.hasGame
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 40
                                        radius: 9
                                        color: win.inputBg
                                        border.width: 1
                                        border.color: app.lanMultiplayer ? win.cyan : win.borderLight

                                        RowLayout {
                                            anchors.fill: parent
                                            anchors.leftMargin: 10; anchors.rightMargin: 10
                                            spacing: 8

                                            RedSwitch {
                                                checked: app.lanMultiplayer
                                                switchEnabled: !app.building
                                                onToggled: function(v) { app.setLanMultiplayer(v) }
                                            }

                                            ColumnLayout {
                                                Layout.fillWidth: true
                                                spacing: 0
                                                Text {
                                                    text: app.tr.lan_mp_title || "Multijugador Local en Red (Wii U ↔ Wii U / 3DS)"
                                                    color: app.lanMultiplayer ? win.cyanBright : win.textPrimary
                                                    font.pixelSize: 11
                                                    font.weight: Font.DemiBold
                                                    elide: Text.ElideRight
                                                    Layout.fillWidth: true
                                                }
                                                Text {
                                                    text: app.lanMultiplayer
                                                        ? (app.tr.lan_mp_sub_on || "Función Experimental · Activado (alterna con Salas Citra en L3 → Red)")
                                                        : (app.tr.lan_mp_sub_off || "Función Experimental · Juega en red local entre consolas Wii U y 3DS sin PC")
                                                    color: app.lanMultiplayer ? win.textPrimary : win.textMuted
                                                    font.pixelSize: 10
                                                    elide: Text.ElideRight
                                                    Layout.fillWidth: true
                                                }
                                            }

                                            // Download latest Luma3DS companion plugin (only visible when Local LAN Multiplayer is ON)
                                            ActionPill {
                                                visible: app.lanMultiplayer
                                                implicitHeight: 28
                                                primary: true
                                                enabledBtn: !app.lanPluginBusy
                                                label: app.lanPluginBusy
                                                    ? (app.tr.lan_plugin_busy || "Descargando...")
                                                    : (app.tr.lan_plugin_btn || "Descargar Plugin 3DS")
                                                onClicked: app.downloadLanPlugin3ds()
                                            }
                                        }
                                    }
                                }

                                // Live build progress strip when compiling directly
                                ColumnLayout {
                                    visible: app.building || app.view === "done" || app.view === "failed"
                                    Layout.fillWidth: true; spacing: 4
                                    RowLayout {
                                        Layout.fillWidth: true
                                        Text {
                                            text: app.building
                                                ? ((app.stage >= 0 && app.stage < app.stages.length ? app.stages[app.stage] : app.tr.build_in_progress) + " · " + Math.round(app.progress * 100) + "%")
                                                : (app.view === "done" ? app.tr.build_done_title : app.tr.build_failed_title)
                                            color: app.view === "failed" ? win.redBright : (app.view === "done" ? win.emerald : win.cyanBright)
                                            font.pixelSize: 12; font.weight: Font.Bold; Layout.fillWidth: true
                                        }
                                        Text { text: app.detail; color: win.textMuted; font.pixelSize: 11; elide: Text.ElideRight; Layout.maximumWidth: 280 }
                                    }
                                    Rectangle {
                                        Layout.fillWidth: true; height: 8; radius: 4; color: win.inputBg; clip: true
                                        Rectangle {
                                            height: parent.height; radius: 4
                                            width: parent.width * Math.max(0.03, Math.min(1, app.progress))
                                            gradient: Gradient {
                                                orientation: Gradient.Horizontal
                                                GradientStop { position: 0.0; color: win.cyanBright }
                                                GradientStop { position: 0.65; color: win.cyan }
                                                GradientStop { position: 1.0; color: win.redBright }
                                            }
                                        }
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 12

                                    // Destino dropdown pill (expanded for longer paths)
                                    Rectangle {
                                        Layout.fillWidth: true
                                        Layout.minimumWidth: 235
                                        Layout.maximumWidth: 365
                                        implicitHeight: 38; radius: 9
                                        color: win.inputBg; border.width: 1; border.color: win.borderLight
                                        RowLayout {
                                            anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 10
                                            Text {
                                                text: app.tr.dest_label + " " + (app.target === "card" ? app.tr.dest_sd : (app.destText || app.tr.dest_folder))
                                                color: win.textPrimary; font.pixelSize: 12; elide: Text.ElideMiddle; Layout.fillWidth: true
                                            }
                                            Text { text: "▾"; color: win.textMuted; font.pixelSize: 12 }
                                        }
                                        MouseArea {
                                            anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                            onClicked: { app.setTarget("folder"); app.chooseFolder() }
                                        }
                                    }

                                    // Compact Output Format Slider: WUP (Installable) | Homebrew (.wuhb, no otp.bin)
                                    Rectangle {
                                        id: fmtSlider
                                        implicitHeight: 36; implicitWidth: 164; radius: 18
                                        color: win.inputBg; border.width: 1; border.color: win.borderLight
                                        Rectangle {
                                            y: 3
                                            x: app.outputFormat === "homebrew" ? parent.width / 2 : 3
                                            width: parent.width / 2 - 3
                                            height: parent.height - 6
                                            radius: 15
                                            color: win.cyan
                                            Behavior on x { NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }
                                        }
                                        RowLayout {
                                            anchors.fill: parent; anchors.margins: 3; spacing: 0
                                            Item {
                                                Layout.fillWidth: true; Layout.fillHeight: true
                                                Text {
                                                    anchors.centerIn: parent; text: app.tr.fmt_wup
                                                    color: app.outputFormat !== "homebrew" ? "#07131A" : win.textMuted
                                                    font.family: win.fontBody; font.pixelSize: 11; font.weight: Font.Bold
                                                }
                                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: app.setOutputFormat("wup") }
                                            }
                                            Item {
                                                Layout.fillWidth: true; Layout.fillHeight: true
                                                Text {
                                                    anchors.centerIn: parent; text: app.tr.fmt_homebrew
                                                    color: app.outputFormat === "homebrew" ? "#07131A" : win.textMuted
                                                    font.family: win.fontBody; font.pixelSize: 11; font.weight: Font.Bold
                                                }
                                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: app.setOutputFormat("homebrew") }
                                            }
                                        }
                                        MouseArea { id: fmtTipMa; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton }
                                        ToolTip {
                                            visible: fmtTipMa.containsMouse
                                            delay: 280; timeout: 6000
                                            y: -height - 8
                                            contentItem: Text {
                                                text: app.tr.fmt_tip
                                                color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 12
                                                wrapMode: Text.WordWrap; width: Math.min(implicitWidth, 290)
                                            }
                                            background: Rectangle { radius: 8; color: win.cardColor; border.width: 1; border.color: win.cyan }
                                        }
                                    }

                                    // Online Play Switch (MK7, Tri Force Heroes, Smash 3DS, Mario Maker 3DS)
                                    RowLayout {
                                        visible: app.isMk7
                                        spacing: 8
                                        RedSwitch {
                                            checked: app.onlinePlayAvailable && app.mk7Online
                                            switchEnabled: app.onlinePlayAvailable
                                            onToggled: function(v) { app.setMk7Online(v) }
                                        }
                                        ColumnLayout {
                                            spacing: 0
                                            Text {
                                                text: app.tr.online_play_title || "Juego en Línea"
                                                color: app.onlinePlayAvailable ? win.textPrimary : win.textMuted
                                                font.pixelSize: 12
                                                font.weight: Font.DemiBold
                                            }
                                            Text {
                                                text: !app.onlinePlayAvailable
                                                    ? (app.tr.online_play_experimental || "Modo Experimental · Desactivado temporalmente")
                                                    : ((app.mk7Online && app.mk7NeedUpdate)
                                                        ? ("⚠ " + (app.tr.mk7_need_update || "Requiere Actualización v1.2"))
                                                        : (app.mk7Online ? (app.tr.mk7_ready_hint || "(FC único en menú 3Dii U)") : "Modo Experimental"))
                                                color: !app.onlinePlayAvailable
                                                    ? win.textMuted
                                                    : ((app.mk7Online && app.mk7NeedUpdate) ? "#F59E0B" : (app.mk7Online ? "#34D399" : win.textMuted))
                                                font.pixelSize: 10
                                                font.weight: (app.onlinePlayAvailable && app.mk7Online && app.mk7NeedUpdate) ? Font.DemiBold : Font.Normal
                                            }
                                        }
                                    }

                                    Item { Layout.fillWidth: true }

                                    SoftButton {
                                        visible: app.view === "done" && !app.building
                                        label: app.tr.btn_open_folder; implicitHeight: 38
                                        onClicked: app.openFolder()
                                    }
                                    ActionPill {
                                        visible: app.building
                                        label: app.tr.btn_cancel; dangerOutline: true; implicitHeight: 38
                                        onClicked: app.cancel()
                                    }
                                    SoftButton {
                                        visible: !app.building && app.editingQueueIndex >= 0
                                        label: app.tr.btn_cancel_edit
                                        implicitHeight: 38
                                        onClicked: app.cancelQueueEdit()
                                    }
                                    ActionPill {
                                        visible: !app.building && app.editingQueueIndex >= 0
                                        label: app.tr.btn_save_queue_edit
                                        primary: true
                                        implicitHeight: 38
                                        enabledBtn: app.hasGame && !app.mk7NeedUpdate
                                        onClicked: app.saveQueueEdit()
                                    }
                                    SoftButton {
                                        visible: !app.building && app.editingQueueIndex < 0
                                        label: app.tr.btn_add_queue
                                        implicitHeight: 38
                                        enabledBtn: app.hasGame && !app.mk7NeedUpdate
                                        onClicked: app.addToQueue()
                                    }
                                    ActionPill {
                                        visible: !app.building && app.editingQueueIndex < 0
                                        label: app.tr.btn_build_now
                                        primary: true
                                        implicitHeight: 40
                                        implicitWidth: Math.max(152, implicitWidth)
                                        enabledBtn: app.hasWaitingQueue || (app.hasGame && !app.mk7NeedUpdate)
                                        onClicked: app.build()
                                    }
                                }
                            }
                        }
                    }

                    // ==================== RIGHT DOCKED QUEUE PANEL (305 px, EXACT MOCKUP 1) ====================
                    Rectangle {
                        Layout.preferredWidth: 305
                        Layout.minimumWidth: 285
                        Layout.maximumWidth: 315
                        Layout.fillHeight: true
                        radius: 14
                        color: win.cardColor
                        border.width: 1
                        border.color: win.borderColor
                        clip: true

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 16
                            spacing: 12

                            RowLayout {
                                Layout.fillWidth: true
                                Text {
                                    text: app.tr.queue_title + (app.queueCount > 0 ? " (" + app.queueCount + ")" : "")
                                    color: win.textPrimary
                                    font.family: win.fontDisplay
                                    font.pixelSize: 18
                                    font.weight: Font.DemiBold
                                    Layout.fillWidth: true
                                }
                                Text {
                                    visible: app.queueCount > 0 && !app.building
                                    text: app.tr.btn_clear_queue
                                    color: win.textMuted; font.family: win.fontBody; font.pixelSize: 11; font.weight: Font.Medium
                                    MouseArea { anchors.fill: parent; anchors.margins: -4; cursorShape: Qt.PointingHandCursor; onClicked: app.clearQueue() }
                                }
                            }

                            Item {
                                visible: app.queueCount === 0
                                Layout.fillWidth: true; Layout.fillHeight: true
                                Text {
                                    anchors.centerIn: parent; width: parent.width - 16
                                    text: app.tr.queue_empty
                                    color: win.textMuted; font.family: win.fontBody; font.pixelSize: 13
                                    horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                                }
                            }

                            ListView {
                                id: queueList
                                visible: app.queueCount > 0
                                Layout.fillWidth: true; Layout.fillHeight: true
                                clip: true; spacing: 10
                                boundsBehavior: Flickable.StopAtBounds
                                flickDeceleration: 2400
                                property real savedY: 0
                                property bool restoringY: false
                                onContentYChanged: {
                                    if (!restoringY && contentHeight > height) {
                                        savedY = contentY
                                    }
                                }
                                onModelChanged: {
                                    if (savedY > 0) {
                                        restoringY = true
                                        Qt.callLater(function() {
                                            if (queueList.contentHeight > queueList.height) {
                                                var maxY = Math.max(0, queueList.contentHeight - queueList.height)
                                                queueList.contentY = Math.min(queueList.savedY, maxY)
                                            }
                                            queueList.restoringY = false
                                        })
                                    }
                                }
                                ScrollBar.vertical: ScrollBar {
                                    policy: ScrollBar.AsNeeded
                                    width: 7
                                    contentItem: Rectangle {
                                        implicitWidth: 6; radius: 3
                                        color: parent.pressed ? win.cyan : (parent.hovered ? win.borderLight : win.borderColor)
                                    }
                                }
                                model: app.queueItems
                                delegate: Rectangle {
                                    id: qCard
                                    width: ListView.view.width - (queueList.contentHeight > queueList.height ? 10 : 0)
                                    implicitHeight: qc.implicitHeight + 22
                                    radius: 12
                                    property bool isEditable: modelData.status === "waiting" && !app.building
                                    property bool isEditing: !!modelData.editing
                                    color: isEditing ? win.editingCardBg : (qCardMa.containsMouse && isEditable ? win.cardHoverBg : win.cardInner)
                                    border.width: isEditing ? 1.5 : 1
                                    border.color: isEditing ? win.cyan : (modelData.status === "running" ? win.cyanPillBorder : (qCardMa.containsMouse && isEditable ? win.borderLight : win.borderColor))

                                    MouseArea {
                                        id: qCardMa
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        enabled: qCard.isEditable
                                        cursorShape: qCard.isEditable ? Qt.PointingHandCursor : Qt.ArrowCursor
                                        onClicked: app.editQueueItem(index)
                                    }

                                    RowLayout {
                                        id: qc
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                                        anchors.margins: 10; spacing: 10

                                        // Game thumbnail (48x48 rounded square)
                                        Rectangle {
                                            Layout.preferredWidth: 48
                                            Layout.preferredHeight: 48
                                            Layout.alignment: Qt.AlignTop
                                            radius: 9
                                            color: win.bgColor
                                            border.width: 1; border.color: qCard.isEditing ? win.cyan : win.borderLight
                                            clip: true
                                            Image {
                                                anchors.fill: parent
                                                source: modelData.thumb || modelData.icon || app.newLogoUrl
                                                fillMode: Image.PreserveAspectCrop
                                                smooth: true; mipmap: true
                                            }
                                        }

                                        ColumnLayout {
                                            Layout.fillWidth: true; spacing: 5

                                            RowLayout {
                                                Layout.fillWidth: true
                                                spacing: 6
                                                Text { text: "#" + (index + 1); color: qCard.isEditing ? win.cyanBright : win.textMuted; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold }
                                                Rectangle {
                                                    visible: qCard.isEditing
                                                    implicitHeight: 18; implicitWidth: qEdTxt.implicitWidth + 12; radius: 9
                                                    color: win.cyanPillBg; border.width: 1; border.color: win.cyan
                                                    Text { id: qEdTxt; anchors.centerIn: parent; text: app.tr.queue_editing_badge; color: win.cyanBright; font.pixelSize: 10; font.weight: Font.Bold }
                                                }
                                                Item { Layout.fillWidth: true }
                                                RowLayout {
                                                    visible: modelData.status === "waiting"
                                                    spacing: 7
                                                    NavIcon {
                                                        kind: "edit"; width: 15; height: 15
                                                        strokeColor: qCard.isEditing ? win.cyanBright : win.textMuted
                                                        MouseArea { anchors.fill: parent; anchors.margins: -3; cursorShape: Qt.PointingHandCursor; onClicked: app.editQueueItem(index) }
                                                    }
                                                    Text {
                                                        text: "↑"; color: win.textMuted; font.pixelSize: 14
                                                        MouseArea { anchors.fill: parent; anchors.margins: -3; cursorShape: Qt.PointingHandCursor; onClicked: app.moveQueueItem(index, -1) }
                                                    }
                                                    Text {
                                                        text: "↓"; color: win.textMuted; font.pixelSize: 14
                                                        MouseArea { anchors.fill: parent; anchors.margins: -3; cursorShape: Qt.PointingHandCursor; onClicked: app.moveQueueItem(index, 1) }
                                                    }
                                                    Text {
                                                        text: "✕"; color: win.redBright; font.pixelSize: 13
                                                        MouseArea { anchors.fill: parent; anchors.margins: -3; cursorShape: Qt.PointingHandCursor; onClicked: app.removeFromQueue(index) }
                                                    }
                                                }
                                            }

                                            Text {
                                                text: modelData.name
                                                color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 14; font.weight: Font.DemiBold
                                                elide: Text.ElideRight; Layout.fillWidth: true
                                            }

                                            // Small pills for attached extras (Upd, DLC, Mod, Save, Online)
                                            Flow {
                                                visible: modelData.extras && modelData.extras.length > 0
                                                Layout.fillWidth: true; spacing: 5
                                                Repeater {
                                                    model: modelData.extras || []
                                                    delegate: Rectangle {
                                                        implicitHeight: 18; implicitWidth: exTxt.implicitWidth + 10; radius: 9
                                                        color: win.chipBg; border.width: 1; border.color: win.borderLight
                                                        Text { id: exTxt; anchors.centerIn: parent; text: modelData; color: win.cyanBright; font.family: win.fontBody; font.pixelSize: 10; font.weight: Font.Medium }
                                                    }
                                                }
                                            }

                                            // Thick Cyan -> Red gradient progress bar for running item
                                            Rectangle {
                                                visible: modelData.status === "running"
                                                Layout.fillWidth: true; height: 9; radius: 5; color: win.trackBg; clip: true
                                                Rectangle {
                                                    height: parent.height; radius: 5
                                                    width: parent.width * Math.max(0.05, Math.min(1, modelData.progress))
                                                    gradient: Gradient {
                                                        orientation: Gradient.Horizontal
                                                        GradientStop { position: 0.0; color: win.cyanBright }
                                                        GradientStop { position: 0.65; color: win.cyan }
                                                        GradientStop { position: 1.0; color: win.redBright }
                                                    }
                                                }
                                            }

                                            RowLayout {
                                                Layout.fillWidth: true
                                                Text {
                                                    text: modelData.status === "running"
                                                        ? ((modelData.stageText || app.tr.queue_running) + " · " + Math.round(modelData.progress * 100) + "%")
                                                        : (modelData.status === "done" ? "✓ " + app.tr.queue_done
                                                           : (modelData.status === "failed" ? "✕ " + app.tr.queue_failed : app.tr.queue_waiting))
                                                    color: modelData.status === "done" ? win.emerald : (modelData.status === "failed" ? win.redBright : (qCard.isEditing ? win.cyanBright : win.textMuted))
                                                    font.family: win.fontBody; font.pixelSize: 11; Layout.fillWidth: true; elide: Text.ElideRight
                                                }
                                                Rectangle {
                                                    visible: modelData.status === "running"
                                                    width: 22; height: 22; radius: 11; color: win.softBtnBg; border.width: 1; border.color: win.borderLight
                                                    Text { anchors.centerIn: parent; text: "✕"; color: win.textPrimary; font.pixelSize: 10 }
                                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: app.cancel() }
                                                }
                                            }
                                        }
                                    }
                                }
                            }

                            // Always-expanded Build Log panel cleanly docked below the queue
                            Rectangle { Layout.fillWidth: true; height: 1; color: win.borderColor }

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 3
                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 6
                                    Rectangle {
                                        width: 7; height: 7; radius: 4
                                        color: app.building ? win.cyanBright : (app.view === "failed" ? win.redBright : win.emerald)
                                    }
                                    Text {
                                        text: app.tr.btn_show_log
                                        color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 13; font.weight: Font.DemiBold
                                        Layout.fillWidth: true; elide: Text.ElideRight
                                    }
                                }
                                Text {
                                    visible: !logFlick.autoFollow && app.log !== ""
                                    Layout.fillWidth: true
                                    text: "⏸ " + app.tr.log_paused_hint
                                    color: win.cyanBright; font.family: win.fontBody; font.pixelSize: 10; font.weight: Font.Medium
                                    elide: Text.ElideRight
                                    MouseArea {
                                        anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                        onClicked: { logResumeTimer.stop(); logFlick.autoFollow = true; logFlick.scrollToBottom() }
                                    }
                                }
                            }

                            Rectangle {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 168
                                Layout.minimumHeight: 120
                                radius: 10
                                color: win.railColor
                                border.width: 1; border.color: win.borderColor

                                Timer {
                                    id: logResumeTimer
                                    interval: 4000
                                    repeat: false
                                    onTriggered: {
                                        logFlick.autoFollow = true
                                        logFlick.scrollToBottom()
                                    }
                                }

                                Flickable {
                                    id: logFlick
                                    anchors.fill: parent; anchors.margins: 8
                                    clip: true
                                    contentWidth: width - 10
                                    contentHeight: logEdit.implicitHeight
                                    boundsBehavior: Flickable.StopAtBounds
                                    property bool autoFollow: true
                                    property bool programmaticScroll: false

                                    function scrollToBottom() {
                                        var maxY = Math.max(0, contentHeight - height)
                                        programmaticScroll = true
                                        contentY = maxY
                                        programmaticScroll = false
                                    }

                                    onContentHeightChanged: {
                                        if (autoFollow) Qt.callLater(scrollToBottom)
                                    }
                                    onHeightChanged: {
                                        if (autoFollow) Qt.callLater(scrollToBottom)
                                    }
                                    onContentYChanged: {
                                        if (programmaticScroll) return
                                        var maxY = Math.max(0, contentHeight - height)
                                        if (maxY - contentY > 18) {
                                            autoFollow = false
                                            logResumeTimer.restart()
                                        } else {
                                            autoFollow = true
                                            logResumeTimer.stop()
                                        }
                                    }
                                    onMovementStarted: {
                                        var maxY = Math.max(0, contentHeight - height)
                                        if (maxY - contentY > 18) {
                                            autoFollow = false
                                            logResumeTimer.restart()
                                        }
                                    }

                                    ScrollBar.vertical: ScrollBar {
                                        id: logVBar
                                        policy: ScrollBar.AsNeeded
                                        width: 7
                                        contentItem: Rectangle {
                                            implicitWidth: 6; radius: 3
                                            color: parent.pressed ? win.cyan : (parent.hovered ? win.borderLight : win.borderColor)
                                        }
                                        onPressedChanged: {
                                            if (pressed) {
                                                logFlick.autoFollow = false
                                                logResumeTimer.stop()
                                            } else {
                                                var maxY = Math.max(0, logFlick.contentHeight - logFlick.height)
                                                if (maxY - logFlick.contentY > 18) logResumeTimer.restart()
                                                else logFlick.autoFollow = true
                                            }
                                        }
                                    }

                                    TextEdit {
                                        id: logEdit
                                        width: logFlick.width - 10
                                        readOnly: true
                                        selectByMouse: true
                                        text: app.log || app.tr.log_empty
                                        color: app.log ? win.textPrimary : win.textMuted
                                        font.family: win.fontMono; font.pixelSize: 11
                                        wrapMode: TextEdit.Wrap
                                        onTextChanged: {
                                            if (logFlick.autoFollow) Qt.callLater(logFlick.scrollToBottom)
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                // ==================== PAGE 2: RECIENTES (ORIGINAL app.library LOGIC) ====================
                Loader {
                    active: win.page === "recent"
                    visible: active
                    anchors.fill: parent
                    sourceComponent: ColumnLayout {
                        anchors.fill: parent; anchors.margins: 24; spacing: 14

                        RowLayout {
                            Layout.fillWidth: true; spacing: 12
                            Text {
                                text: app.tr.recent_games
                                color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 26; font.weight: Font.Bold
                                Layout.fillWidth: true
                            }
                            Text {
                                visible: app.library.length > 0
                                text: app.library.length + " " + app.tr.saved_games_count
                                color: win.textMuted; font.family: win.fontBody; font.pixelSize: 13
                            }
                            ActionPill {
                                label: app.tr.btn_choose_game; primary: true; implicitHeight: 34
                                onClicked: { app.chooseGame(); win.page = "build" }
                            }
                        }

                        // Empty state
                        Rectangle {
                            visible: app.library.length === 0
                            Layout.fillWidth: true; Layout.fillHeight: true
                            radius: 14; color: win.cardColor; border.width: 1; border.color: win.borderColor
                            ColumnLayout {
                                anchors.centerIn: parent; spacing: 10
                                NavIcon { Layout.alignment: Qt.AlignHCenter; width: 42; height: 42; kind: "recent"; strokeColor: win.textMuted }
                                Text {
                                    Layout.alignment: Qt.AlignHCenter
                                    text: app.tr.recent_empty_title
                                    color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 17; font.weight: Font.DemiBold
                                }
                                Text {
                                    Layout.alignment: Qt.AlignHCenter
                                    text: app.tr.recent_empty_sub
                                    color: win.textMuted; font.family: win.fontBody; font.pixelSize: 13
                                }
                            }
                        }

                        // Responsive GridView of recent games (newest first)
                        GridView {
                            visible: app.library.length > 0
                            Layout.fillWidth: true; Layout.fillHeight: true
                            clip: true
                            cellWidth: 196
                            cellHeight: 226
                            model: app.library.slice().reverse()
                            delegate: Item {
                                width: GridView.view.cellWidth
                                height: GridView.view.cellHeight
                                Rectangle {
                                    anchors.fill: parent; anchors.margins: 7
                                    radius: 13
                                    color: recMa.containsMouse ? win.cardHoverBg : win.cardColor
                                    border.width: modelData.current ? 1.6 : 1
                                    border.color: modelData.current ? win.cyan : (recMa.containsMouse ? win.borderLight : win.borderColor)

                                    MouseArea {
                                        id: recMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: { app.openRecent(modelData.path); win.page = "build" }
                                    }

                                    ColumnLayout {
                                        anchors.fill: parent; anchors.margins: 10; spacing: 8
                                        Rectangle {
                                            Layout.fillWidth: true; Layout.fillHeight: true
                                            radius: 10; color: win.cardInner; border.width: 1; border.color: win.borderColor; clip: true
                                            Image {
                                                anchors.fill: parent
                                                source: modelData.cover || modelData.icon || app.newLogoUrl
                                                fillMode: Image.PreserveAspectCrop; smooth: true; mipmap: true
                                            }
                                            // Current active game pill
                                            Rectangle {
                                                visible: !!modelData.current
                                                anchors.left: parent.left; anchors.top: parent.top; anchors.margins: 6
                                                implicitHeight: 20; implicitWidth: curTxt.implicitWidth + 12; radius: 10
                                                color: win.cyan
                                                Text {
                                                    id: curTxt; anchors.centerIn: parent
                                                    text: app.tr.recent_open
                                                    color: "#07131A"; font.family: win.fontBody; font.pixelSize: 10; font.weight: Font.Bold
                                                }
                                            }
                                            // Forget button on hover
                                            Rectangle {
                                                visible: recMa.containsMouse || fgMa.containsMouse
                                                anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 6
                                                width: 24; height: 24; radius: 12
                                                color: Qt.rgba(0, 0, 0, 0.72); border.width: 1; border.color: win.borderLight
                                                Text { anchors.centerIn: parent; text: "✕"; color: "#FFFFFF"; font.pixelSize: 11; font.weight: Font.Bold }
                                                MouseArea {
                                                    id: fgMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                    onClicked: app.forgetGame(modelData.path)
                                                }
                                            }
                                        }
                                        Text {
                                            text: modelData.name || ""
                                            color: modelData.current ? win.cyanBright : win.textPrimary
                                            font.family: win.fontDisplay; font.pixelSize: 13; font.weight: Font.DemiBold
                                            elide: Text.ElideRight; maximumLineCount: 2; wrapMode: Text.WordWrap
                                            Layout.fillWidth: true
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                // ==================== PAGE 3: AJUSTES (EXACT MOCKUP 2) ====================
                Loader {
                    active: win.page === "settings"
                    visible: active
                    anchors.fill: parent
                    sourceComponent: ScrollView {
                        clip: true; contentWidth: availableWidth
                        ColumnLayout {
                            width: parent.width; spacing: 16
                            Text {
                                Layout.leftMargin: 28; Layout.topMargin: 20
                                text: app.tr.settings_title
                                color: win.textPrimary; font.pixelSize: 28; font.weight: Font.Bold
                            }
                            RowLayout {
                                Layout.fillWidth: true; Layout.leftMargin: 28; Layout.rightMargin: 28
                                spacing: 18

                                // LEFT COLUMN (3 CARDS)
                                ColumnLayout {
                                    Layout.fillWidth: true; Layout.preferredWidth: 50; Layout.alignment: Qt.AlignTop
                                    spacing: 16

                                    // Card 1: Idioma y Tema
                                    Rectangle {
                                        Layout.fillWidth: true; implicitHeight: st1.implicitHeight + 32
                                        radius: 14; color: win.cardColor; border.width: 1; border.color: win.borderColor
                                        ColumnLayout {
                                            id: st1; anchors.fill: parent; anchors.margins: 16; spacing: 12
                                            Text { text: app.tr.card_lang_theme; color: win.textPrimary; font.pixelSize: 16; font.weight: Font.Bold }
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 12
                                                Text { text: app.tr.lbl_language; color: win.textMuted; font.family: win.fontBody; font.pixelSize: 13; Layout.preferredWidth: 110 }
                                                ColumnLayout {
                                                    Layout.fillWidth: true; spacing: 4
                                                    Rectangle {
                                                        id: langCombo
                                                        Layout.fillWidth: true; implicitHeight: 36; radius: 8
                                                        color: langMa.containsMouse || langPopup.opened ? win.pillHoverBg : win.inputBg
                                                        border.width: 1; border.color: langPopup.opened ? win.cyan : win.borderLight
                                                        RowLayout {
                                                            anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12
                                                            Text {
                                                                text: app.uiLangPref === "auto"
                                                                    ? (app.tr.lang_auto + " — " + win.langNative(app.uiLang))
                                                                    : win.langNative(app.uiLangPref)
                                                                color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 13; Layout.fillWidth: true; elide: Text.ElideRight
                                                            }
                                                            Text { text: langPopup.opened ? "▴" : "▾"; color: win.textMuted; font.pixelSize: 13 }
                                                        }
                                                        MouseArea {
                                                            id: langMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                            onClicked: langPopup.opened ? langPopup.close() : langPopup.open()
                                                        }
                                                        Popup {
                                                            id: langPopup
                                                            y: langCombo.height + 4
                                                            width: langCombo.width
                                                            padding: 5
                                                            closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
                                                            background: Rectangle {
                                                                radius: 10
                                                                color: win.cardColor
                                                                border.width: 1; border.color: win.borderLight
                                                            }
                                                            contentItem: ColumnLayout {
                                                                spacing: 3
                                                                // Auto (System)
                                                                Rectangle {
                                                                    id: setAutoOpt
                                                                    Layout.fillWidth: true; implicitHeight: 32; radius: 7
                                                                    property bool sel: app.uiLangPref === "auto"
                                                                    color: setAutoOpt.sel ? win.pillActiveBg : (optAutoMa.containsMouse ? win.pillHoverBg : "transparent")
                                                                    RowLayout {
                                                                        anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; spacing: 8
                                                                        Text {
                                                                            text: "OS"
                                                                            color: setAutoOpt.sel ? win.cyanBright : win.textMuted
                                                                            font.family: win.fontMono; font.pixelSize: 11; font.weight: Font.Bold
                                                                            Layout.preferredWidth: 26
                                                                        }
                                                                        Text {
                                                                            text: app.tr.lang_auto + " (" + win.langNative(app.uiLang) + ")"
                                                                            color: setAutoOpt.sel ? win.cyanBright : win.textPrimary
                                                                            font.family: win.fontBody; font.pixelSize: 13
                                                                            font.weight: setAutoOpt.sel ? Font.DemiBold : Font.Normal
                                                                            Layout.fillWidth: true; elide: Text.ElideRight
                                                                        }
                                                                        Text { visible: setAutoOpt.sel; text: "✓"; color: win.cyanBright; font.pixelSize: 13; font.weight: Font.Bold }
                                                                    }
                                                                    MouseArea {
                                                                        id: optAutoMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                                        onClicked: { app.setUiLanguage("auto"); langPopup.close() }
                                                                    }
                                                                }
                                                                Rectangle { Layout.fillWidth: true; height: 1; color: win.borderColor }
                                                                Repeater {
                                                                    model: app.languages
                                                                    delegate: Rectangle {
                                                                        id: setLangOpt
                                                                        Layout.fillWidth: true; implicitHeight: 30; radius: 7
                                                                        property bool sel: app.uiLangPref === modelData.code
                                                                        color: setLangOpt.sel ? win.pillActiveBg : (optMa.containsMouse ? win.pillHoverBg : "transparent")
                                                                        RowLayout {
                                                                            anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; spacing: 8
                                                                            Text {
                                                                                text: modelData.short
                                                                                color: setLangOpt.sel ? win.cyanBright : win.textMuted
                                                                                font.family: win.fontMono; font.pixelSize: 11; font.weight: Font.Bold
                                                                                Layout.preferredWidth: 26
                                                                            }
                                                                            Text {
                                                                                text: modelData.native
                                                                                color: setLangOpt.sel ? win.cyanBright : win.textPrimary
                                                                                font.family: win.fontBody; font.pixelSize: 13
                                                                                font.weight: setLangOpt.sel ? Font.DemiBold : Font.Normal
                                                                                Layout.fillWidth: true
                                                                            }
                                                                            Text {
                                                                                visible: setLangOpt.sel; text: "✓"
                                                                                color: win.cyanBright; font.pixelSize: 13; font.weight: Font.Bold
                                                                            }
                                                                        }
                                                                        MouseArea {
                                                                            id: optMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                                            onClicked: { app.setUiLanguage(modelData.code); langPopup.close() }
                                                                        }
                                                                    }
                                                                }
                                                            }
                                                        }
                                                    }
                                                }
                                            }
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 12
                                                Text { text: app.tr.lbl_theme; color: win.textMuted; font.pixelSize: 13; Layout.preferredWidth: 110 }
                                                Rectangle {
                                                    Layout.fillWidth: true; implicitHeight: 34; radius: 8
                                                    color: win.inputBg; border.width: 1; border.color: win.borderLight
                                                    RowLayout {
                                                        anchors.fill: parent; anchors.margins: 3; spacing: 3
                                                        Repeater {
                                                            model: [
                                                                { k: "dark",   l: app.tr.theme_dark },
                                                                { k: "light",  l: app.tr.theme_light },
                                                                { k: "system", l: app.tr.theme_system }
                                                            ]
                                                            delegate: Rectangle {
                                                                Layout.fillWidth: true; Layout.fillHeight: true; radius: 6
                                                                color: app.themeMode === modelData.k ? win.cyan : "transparent"
                                                                Text {
                                                                    anchors.centerIn: parent; text: modelData.l
                                                                    color: app.themeMode === modelData.k ? "#07131A" : win.textPrimary
                                                                    font.pixelSize: 12; font.weight: app.themeMode === modelData.k ? Font.Bold : Font.Medium
                                                                }
                                                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: app.setThemeMode(modelData.k) }
                                                            }
                                                        }
                                                    }
                                                }
                                            }
                                        }
                                    }

                                    // Card 2: Salida y Consola Wii U
                                    Rectangle {
                                        Layout.fillWidth: true; implicitHeight: st2.implicitHeight + 32
                                        radius: 14; color: win.cardColor; border.width: 1; border.color: win.borderColor
                                        ColumnLayout {
                                            id: st2; anchors.fill: parent; anchors.margins: 16; spacing: 12
                                            Text { text: app.tr.card_output; color: win.textPrimary; font.pixelSize: 16; font.weight: Font.Bold }
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 10
                                                Text { text: app.tr.lbl_output_folder; color: win.textMuted; font.pixelSize: 12; Layout.preferredWidth: 145 }
                                                Rectangle {
                                                    Layout.fillWidth: true; implicitHeight: 32; radius: 7
                                                    color: win.inputBg; border.width: 1; border.color: win.borderColor
                                                    Text { anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; verticalAlignment: Text.AlignVCenter; text: app.destText || "-"; color: win.textPrimary; font.pixelSize: 12; elide: Text.ElideMiddle }
                                                }
                                                SoftButton { label: app.tr.btn_change; onClicked: { app.setTarget("folder"); app.chooseFolder() } }
                                            }
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 10
                                                Text { text: app.tr.lbl_games_dir; color: win.textMuted; font.pixelSize: 12; Layout.preferredWidth: 145; wrapMode: Text.WordWrap }
                                                Rectangle {
                                                    Layout.fillWidth: true; implicitHeight: 32; radius: 7
                                                    color: win.inputBg; border.width: 1; border.color: win.borderColor
                                                    Text {
                                                        anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10
                                                        verticalAlignment: Text.AlignVCenter
                                                        text: app.gamesDir || app.tr.games_dir_unset
                                                        color: app.gamesDir ? win.textPrimary : win.textMuted
                                                        font.pixelSize: 12; elide: Text.ElideMiddle
                                                    }
                                                }
                                                SoftButton { label: app.tr.btn_change; onClicked: app.chooseGamesDirectoryFromSettings() }
                                                SoftButton { visible: app.gamesDir !== ""; label: app.tr.btn_remove; onClicked: app.clearGamesDirectory() }
                                            }
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 10
                                                Text { text: app.tr.lbl_work_dir || "Carpeta de trabajo"; color: win.textMuted; font.pixelSize: 12; Layout.preferredWidth: 145; wrapMode: Text.WordWrap }
                                                Rectangle {
                                                    Layout.fillWidth: true; implicitHeight: 32; radius: 7
                                                    color: win.inputBg; border.width: 1; border.color: win.borderColor
                                                    Text {
                                                        anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10
                                                        verticalAlignment: Text.AlignVCenter
                                                        text: app.workDirPath || "-"
                                                        color: win.textPrimary
                                                        font.pixelSize: 12; elide: Text.ElideMiddle
                                                    }
                                                }
                                                SoftButton { label: app.tr.btn_change; onClicked: app.pickWorkDir() }
                                            }
                                            Text {
                                                text: app.workDirStats || ""
                                                color: win.textMuted
                                                font.family: win.fontBody; font.pixelSize: 11
                                                Layout.fillWidth: true
                                            }
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 10
                                                Rectangle {
                                                    Layout.fillWidth: true; implicitHeight: 36; radius: 9
                                                    opacity: !app.building ? 1.0 : 0.45
                                                    color: clrMa.containsMouse ? win.dangerBtnHover : win.dangerBtnBg
                                                    border.width: 1; border.color: win.dangerBorder
                                                    RowLayout {
                                                        anchors.centerIn: parent; spacing: 8
                                                        NavIcon { kind: "trash"; width: 16; height: 16; strokeColor: win.dangerText }
                                                        Text {
                                                            text: app.tr.btn_clear_cache + " (" + app.cacheSizeText + ")"
                                                            color: win.dangerText; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.Medium
                                                        }
                                                    }
                                                    MouseArea {
                                                        id: clrMa; anchors.fill: parent; hoverEnabled: true; enabled: !app.building
                                                        cursorShape: Qt.PointingHandCursor; onClicked: app.clearCache()
                                                    }
                                                }
                                                Rectangle {
                                                    Layout.fillWidth: true; implicitHeight: 36; radius: 9
                                                    opacity: !app.building ? 1.0 : 0.45
                                                    color: tmpMa.containsMouse ? win.pillHoverBg : win.inputBg
                                                    border.width: 1; border.color: win.borderLight
                                                    RowLayout {
                                                        anchors.centerIn: parent; spacing: 8
                                                        NavIcon { kind: "trash"; width: 16; height: 16; strokeColor: win.cyanBright }
                                                        Text {
                                                            text: app.tr.work_btn_clean || "Limpiar temporales"
                                                            color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.Medium
                                                        }
                                                    }
                                                    MouseArea {
                                                        id: tmpMa; anchors.fill: parent; hoverEnabled: true; enabled: !app.building
                                                        cursorShape: Qt.PointingHandCursor; onClicked: app.cleanTempWork()
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }

                                // RIGHT COLUMN (3 CARDS)
                                ColumnLayout {
                                    Layout.fillWidth: true; Layout.preferredWidth: 50; Layout.alignment: Qt.AlignTop
                                    spacing: 16

                                    // Card 4: Archivos y Llaves (3DS / Wii U)
                                    Rectangle {
                                        Layout.fillWidth: true; implicitHeight: st4.implicitHeight + 32
                                        radius: 14; color: win.cardColor; border.width: 1; border.color: win.borderColor
                                        ColumnLayout {
                                            id: st4; anchors.fill: parent; anchors.margins: 16; spacing: 10
                                            Text { text: app.tr.card_files; color: win.textPrimary; font.pixelSize: 16; font.weight: Font.Bold }

                                            Repeater {
                                                model: [
                                                    { label: "boot9.bin",           ok: app.boot9Ok,  kind: "keys",   fn: "keys" },
                                                    { label: "seeddb.bin",          ok: app.seeddbOk, kind: "keys",   fn: "keys" },
                                                    { label: app.tr.file_otp,       ok: app.otpOk,    kind: "otp",    fn: "otp" },
                                                    { label: app.tr.file_sys,       ok: app.sysOk,    kind: "system", fn: "sys" }
                                                ]
                                                delegate: ColumnLayout {
                                                    Layout.fillWidth: true; spacing: 10
                                                    Rectangle { visible: index > 0; Layout.fillWidth: true; height: 1; color: win.borderColor }
                                                    RowLayout {
                                                        Layout.fillWidth: true; spacing: 10
                                                        Text { text: modelData.label; color: win.textPrimary; font.pixelSize: 13; Layout.fillWidth: true }
                                                        Rectangle {
                                                            implicitHeight: 26; implicitWidth: fRow.implicitWidth + 18; radius: 13
                                                            color: modelData.ok ? win.emeraldFill : win.dangerBg
                                                            border.width: 1; border.color: modelData.ok ? win.emeraldBorder : win.dangerBorder
                                                            RowLayout {
                                                                id: fRow; anchors.centerIn: parent; spacing: 6
                                                                Rectangle { width: 7; height: 7; radius: 4; color: modelData.ok ? win.emerald : win.redBright }
                                                                Text {
                                                                    text: modelData.ok ? app.tr.file_found : app.tr.file_missing
                                                                    color: modelData.ok ? win.emeraldBadgeTxt : win.redBright; font.family: win.fontBody; font.pixelSize: 11; font.weight: Font.Medium
                                                                }
                                                            }
                                                        }
                                                        SoftButton {
                                                            label: app.tr.btn_change; implicitHeight: 28
                                                            onClicked: modelData.fn === "keys" ? app.chooseKeys() : (modelData.fn === "otp" ? app.chooseOtp() : app.chooseSystem())
                                                        }
                                                        Text {
                                                            text: app.tr.btn_info; color: win.cyanBright; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold
                                                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: app.explain(modelData.kind) }
                                                        }
                                                    }
                                                }
                                            }
                                        }
                                    }

                                    // Card 5: Rendimiento del Compilador (Dedicated CPU card)
                                    Rectangle {
                                        Layout.fillWidth: true; implicitHeight: stPerf.implicitHeight + 32
                                        radius: 14; color: win.cardColor; border.width: 1; border.color: win.borderColor
                                        ColumnLayout {
                                            id: stPerf; anchors.fill: parent; anchors.margins: 16; spacing: 12
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 10
                                                Text {
                                                    text: app.tr.card_perf
                                                    color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 16; font.weight: Font.Bold
                                                    Layout.fillWidth: true
                                                }
                                                Rectangle {
                                                    implicitHeight: 26; implicitWidth: perfBadgeRow.implicitWidth + 18; radius: 13
                                                    color: win.cyanPillBg; border.width: 1; border.color: win.cyanPillBorder
                                                    RowLayout {
                                                        id: perfBadgeRow; anchors.centerIn: parent; spacing: 6
                                                        Rectangle { width: 7; height: 7; radius: 4; color: win.cyan }
                                                        Text {
                                                            text: app.perfJobs + " / " + app.perfMaxJobs + " " + app.tr.perf_threads_unit
                                                            color: win.cyanBright; font.family: win.fontBody; font.pixelSize: 11; font.weight: Font.DemiBold
                                                        }
                                                    }
                                                }
                                            }
                                            Rectangle {
                                                Layout.fillWidth: true; implicitHeight: 36; radius: 8
                                                color: win.inputBg; border.width: 1; border.color: win.borderLight
                                                RowLayout {
                                                    anchors.fill: parent; anchors.margins: 3; spacing: 3
                                                    Rectangle {
                                                        Layout.fillWidth: true; Layout.fillHeight: true; radius: 6
                                                        color: app.perfMode === "conservative" ? win.cyan : "transparent"
                                                        Text { anchors.centerIn: parent; text: app.tr.perf_conservative; color: app.perfMode === "conservative" ? "#07131A" : win.textPrimary; font.pixelSize: 12; font.weight: Font.Bold }
                                                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: app.setPerfMode("conservative") }
                                                    }
                                                    Rectangle {
                                                        Layout.fillWidth: true; Layout.fillHeight: true; radius: 6
                                                        color: app.perfMode === "balanced" ? win.cyan : "transparent"
                                                        Text { anchors.centerIn: parent; text: app.tr.perf_balanced; color: app.perfMode === "balanced" ? "#07131A" : win.textPrimary; font.pixelSize: 12; font.weight: Font.Bold }
                                                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: app.setPerfMode("balanced") }
                                                    }
                                                    Rectangle {
                                                        Layout.fillWidth: true; Layout.fillHeight: true; radius: 6
                                                        color: app.perfMode === "max" ? win.cyan : "transparent"
                                                        Text { anchors.centerIn: parent; text: app.tr.perf_max; color: app.perfMode === "max" ? "#07131A" : win.textPrimary; font.pixelSize: 12; font.weight: Font.Bold }
                                                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: app.setPerfMode("max") }
                                                    }
                                                }
                                            }
                                            Text {
                                                text: app.tr.perf_desc
                                                color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                            }
                                        }
                                    }

                                    // Card 6: Actualizaciones (Styled with top gradient accent, icon badge & status pill)
                                    Rectangle {
                                        Layout.fillWidth: true; implicitHeight: st5.implicitHeight + 34
                                        radius: 14; color: win.cardColor; border.width: 1; border.color: win.borderColor
                                        clip: true
                                        Rectangle {
                                            anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right
                                            height: 3
                                            gradient: Gradient {
                                                orientation: Gradient.Horizontal
                                                GradientStop { position: 0.0; color: win.cyan }
                                                GradientStop { position: 1.0; color: win.redBright }
                                            }
                                        }
                                        ColumnLayout {
                                            id: st5; anchors.fill: parent; anchors.margins: 18; spacing: 14
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 12
                                                Rectangle {
                                                    width: 42; height: 42; radius: 11
                                                    color: win.cyanPillBg; border.width: 1; border.color: win.cyanPillBorder
                                                    NavIcon { anchors.centerIn: parent; width: 22; height: 22; kind: "refresh"; strokeColor: win.cyanBright }
                                                }
                                                ColumnLayout {
                                                    Layout.fillWidth: true; spacing: 2
                                                    Text {
                                                        text: app.tr.card_updates
                                                        color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 16; font.weight: Font.Bold
                                                    }
                                                    Text {
                                                        text: "3Dii-U Builder " + (app.version.indexOf("MOD") >= 0 ? "v" + app.version : "MOD v" + app.version)
                                                        color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12
                                                    }
                                                }
                                                Rectangle {
                                                    implicitHeight: 26; implicitWidth: upRow.implicitWidth + 18; radius: 13
                                                    color: app.updateState === "available" ? win.cyanPillBg : win.emeraldFill
                                                    border.width: 1; border.color: app.updateState === "available" ? win.cyan : win.emeraldBorder
                                                    RowLayout {
                                                        id: upRow; anchors.centerIn: parent; spacing: 6
                                                        Rectangle { width: 7; height: 7; radius: 4; color: app.updateState === "available" ? win.cyan : win.emerald }
                                                        Text {
                                                            text: app.updateState === "available" ? app.tr.upd_new
                                                                : (app.updateState === "checking" ? app.tr.upd_checking : app.tr.upd_latest)
                                                            color: app.updateState === "available" ? win.cyanBright : win.emeraldBadgeTxt
                                                            font.family: win.fontBody; font.pixelSize: 11; font.weight: Font.DemiBold
                                                        }
                                                    }
                                                }
                                            }
                                            Text {
                                                text: app.updateMessage !== "" ? app.updateMessage : app.tr.upd_desc
                                                color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                            }
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 10
                                                ActionPill {
                                                    label: app.updateState === "available" ? app.tr.btn_install_update : app.tr.btn_check_updates
                                                    primary: true; implicitHeight: 36
                                                    onClicked: app.updateState === "available" ? app.startUpdate() : app.checkUpdate()
                                                }
                                                Item { Layout.fillWidth: true }
                                            }
                                        }
                                    }
                                }
                            }
                            Item { height: 20 }
                        }
                    }
                }

                // ==================== PAGE 4: COMPATIBILIDAD ====================
                Loader {
                    active: win.page === "compat"
                    visible: active
                    anchors.fill: parent
                    sourceComponent: ColumnLayout {
                        id: compatRoot
                        anchors.fill: parent; anchors.margins: 24; spacing: 14

                        Component.onCompleted: app.setCompatFilter(win.compatTab, win.compatSearch)

                        Timer {
                            id: compatSearchTimer
                            interval: 150
                            repeat: false
                            onTriggered: {
                                app.setCompatFilter(win.compatTab, win.compatSearch)
                                compatList.contentY = 0
                            }
                        }

                        function selectTab(t) {
                            win.compatTab = t
                            compatSearchTimer.stop()
                            app.setCompatFilter(t, win.compatSearch)
                            compatList.contentY = 0
                        }

                        function statusLabel(st) {
                            if (st === "Complete") return app.tr.compat_status_complete
                            if (st === "Limited") return app.tr.compat_status_limited
                            return app.tr.compat_status_plays
                        }

                        // Header + Live OTA Refresh button
                        RowLayout {
                            Layout.fillWidth: true; spacing: 12
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 2
                                Text {
                                    text: app.tr.compat_title
                                    color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 26; font.weight: Font.Bold
                                }
                                Text {
                                    text: app.tr.compat_sub
                                    color: win.textMuted; font.family: win.fontBody; font.pixelSize: 13
                                }
                            }
                            Text {
                                visible: app.compatSyncStatus.length > 0
                                text: app.compatSyncStatus
                                color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12
                                Layout.alignment: Qt.AlignVCenter
                            }
                            ActionPill {
                                implicitHeight: 34
                                label: app.compatSyncing ? app.tr.compat_syncing : app.tr.compat_sync_btn
                                enabledBtn: !app.compatSyncing
                                active: app.compatSyncing
                                onClicked: app.refreshCompatList()
                                Layout.alignment: Qt.AlignVCenter
                            }
                        }

                        // 3 Summary Stat Cards (interactive quick filters)
                        RowLayout {
                            Layout.fillWidth: true; spacing: 12
                            // Stat 1: Wii U Verified
                            Rectangle {
                                Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 68; radius: 12
                                color: win.compatTab === "wiiu" ? win.pillActiveBg : win.cardColor
                                border.width: win.compatTab === "wiiu" ? 1.5 : 1
                                border.color: win.compatTab === "wiiu" ? win.cyan : win.borderColor
                                RowLayout {
                                    anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16; spacing: 12
                                    Rectangle { width: 10; height: 10; radius: 5; color: win.cyan }
                                    ColumnLayout {
                                        Layout.fillWidth: true; spacing: 1
                                        Text { text: app.compatWiiuCount; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 22; font.weight: Font.Bold }
                                        Text { text: app.tr.compat_stat_wiiu; color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true }
                                    }
                                }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: compatRoot.selectTab("wiiu") }
                            }
                            // Stat 2: Cemu Tested
                            Rectangle {
                                Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 68; radius: 12
                                color: win.compatTab === "cemu" ? win.pillActiveBg : win.cardColor
                                border.width: win.compatTab === "cemu" ? 1.5 : 1
                                border.color: win.compatTab === "cemu" ? win.cyan : win.borderColor
                                RowLayout {
                                    anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16; spacing: 12
                                    Rectangle { width: 10; height: 10; radius: 5; color: win.emerald }
                                    ColumnLayout {
                                        Layout.fillWidth: true; spacing: 1
                                        Text { text: app.compatCemuCount; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 22; font.weight: Font.Bold }
                                        Text { text: app.tr.compat_stat_cemu; color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true }
                                    }
                                }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: compatRoot.selectTab("cemu") }
                            }
                            // Stat 3: Limited / 3DS Catalog
                            Rectangle {
                                Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 68; radius: 12
                                color: win.compatTab === "limited" ? win.pillActiveBg : win.cardColor
                                border.width: win.compatTab === "limited" ? 1.5 : 1
                                border.color: win.compatTab === "limited" ? "#F59E0B" : win.borderColor
                                RowLayout {
                                    anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16; spacing: 12
                                    Rectangle { width: 10; height: 10; radius: 5; color: "#F59E0B" }
                                    ColumnLayout {
                                        Layout.fillWidth: true; spacing: 1
                                        Text { text: app.compatLimitedCount; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 22; font.weight: Font.Bold }
                                        Text { text: app.tr.compat_stat_limited; color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true }
                                    }
                                }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: compatRoot.selectTab("limited") }
                            }
                        }

                        // Filter & Search bar
                        RowLayout {
                            Layout.fillWidth: true; spacing: 8
                            TextField {
                                Layout.fillWidth: true; implicitHeight: 36
                                placeholderText: app.tr.compat_search
                                text: win.compatSearch
                                onTextChanged: {
                                    win.compatSearch = text
                                    compatSearchTimer.restart()
                                }
                                color: win.textPrimary; placeholderTextColor: win.textMuted
                                font.family: win.fontBody; font.pixelSize: 13
                                background: Rectangle { radius: 9; color: win.cardColor; border.width: 1; border.color: parent.activeFocus ? win.cyan : win.borderLight }
                            }
                            ActionPill { implicitHeight: 34; label: app.tr.compat_wiiu + " (" + app.compatWiiuCount + ")"; active: win.compatTab === "wiiu"; onClicked: compatRoot.selectTab("wiiu") }
                            ActionPill { implicitHeight: 34; label: app.tr.compat_cemu + " (" + app.compatCemuCount + ")"; active: win.compatTab === "cemu"; onClicked: compatRoot.selectTab("cemu") }
                            ActionPill { implicitHeight: 34; label: app.tr.compat_status_limited + " (" + app.compatLimitedCount + ")"; active: win.compatTab === "limited"; onClicked: compatRoot.selectTab("limited") }
                            ActionPill { implicitHeight: 34; label: app.tr.compat_all + " (" + app.compatTotalCount + ")"; active: win.compatTab === "all"; onClicked: compatRoot.selectTab("all") }
                        }

                        // Results list (paginated & virtualized in Python for zero lag)
                        Rectangle {
                            Layout.fillWidth: true; Layout.fillHeight: true
                            radius: 14; color: win.railColor; border.width: 1; border.color: win.borderColor
                            clip: true

                            Text {
                                visible: app.compatMatchCount === 0
                                anchors.centerIn: parent; width: parent.width - 48
                                text: app.tr.compat_no_results
                                color: win.textMuted; font.family: win.fontBody; font.pixelSize: 13
                                horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                            }

                            ListView {
                                id: compatList
                                anchors.fill: parent; anchors.margins: 10
                                spacing: 8; clip: true
                                cacheBuffer: 200
                                boundsBehavior: Flickable.StopAtBounds
                                model: app.compatItems
                                ScrollBar.vertical: ScrollBar {
                                    policy: ScrollBar.AsNeeded; width: 7
                                    contentItem: Rectangle {
                                        implicitWidth: 6; radius: 3
                                        color: parent.pressed ? win.cyan : (parent.hovered ? win.borderLight : win.borderColor)
                                    }
                                }
                                footer: Item {
                                    width: compatList.width
                                    height: app.compatHasMore ? 52 : 0
                                    visible: app.compatHasMore
                                    ActionPill {
                                        anchors.centerIn: parent
                                        implicitHeight: 34
                                        label: app.tr.btn_load_more + " (" + app.compatItems.length + " / " + app.compatMatchCount + ")"
                                        onClicked: {
                                            var keepY = compatList.contentY
                                            app.loadMoreCompat()
                                            Qt.callLater(function() { compatList.contentY = keepY })
                                        }
                                    }
                                }
                                delegate: Rectangle {
                                    id: cCard
                                    width: compatList.width - (compatList.contentHeight > compatList.height ? 12 : 0)
                                    implicitHeight: cg.implicitHeight + 22
                                    radius: 11
                                    color: win.cardColor; border.width: 1; border.color: win.borderColor
                                    clip: true
                                    property bool isLimited: modelData.status === "Limited"
                                    property bool isWiiU: modelData.platform === "wiiu"

                                    // Left accent bar
                                    Rectangle {
                                        anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom
                                        width: 4
                                        color: cCard.isLimited ? "#F59E0B" : (cCard.isWiiU ? win.emerald : win.cyan)
                                    }

                                    RowLayout {
                                        id: cg
                                        anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; anchors.topMargin: 10; anchors.bottomMargin: 10
                                        spacing: 12

                                        // Game Cover Thumbnail (48x48 rounded square, async GameTDB / local cache with region fallback)
                                        Rectangle {
                                            Layout.preferredWidth: 48; Layout.preferredHeight: 48
                                            Layout.alignment: Qt.AlignTop
                                            radius: 8; color: win.bgColor; border.width: 1; border.color: win.borderLight; clip: true
                                            Image {
                                                id: cThumb
                                                x: 0; y: 0
                                                height: parent.height
                                                width: (source !== app.newLogoUrl && implicitWidth > implicitHeight * 1.05 && implicitWidth < implicitHeight * 1.32)
                                                    ? Math.round(parent.width * 1.135) : parent.width
                                                property bool triedFallback: false
                                                source: modelData.thumb || app.newLogoUrl
                                                asynchronous: true; cache: true
                                                sourceSize.width: 96; sourceSize.height: 96
                                                fillMode: Image.PreserveAspectCrop
                                                horizontalAlignment: Image.AlignLeft
                                                smooth: true
                                                onStatusChanged: {
                                                    if (status === Image.Error) {
                                                        if (!triedFallback && modelData.thumbFallback && source !== modelData.thumbFallback) {
                                                            triedFallback = true
                                                            source = modelData.thumbFallback
                                                        } else if (source !== app.newLogoUrl) {
                                                            source = app.newLogoUrl
                                                        }
                                                    }
                                                }
                                            }
                                        }

                                        ColumnLayout {
                                            Layout.fillWidth: true; spacing: 5
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 8
                                                Text {
                                                    text: modelData.name || ""
                                                    color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 14; font.weight: Font.Bold
                                                    elide: Text.ElideRight; Layout.fillWidth: true
                                                }
                                                // Optional edition pill
                                                Rectangle {
                                                    visible: (modelData.edition || "") !== ""
                                                    implicitHeight: 20; implicitWidth: edLabel.implicitWidth + 12; radius: 10
                                                    color: win.inputBg; border.width: 1; border.color: win.borderLight
                                                    Text { id: edLabel; anchors.centerIn: parent; text: modelData.edition || ""; color: win.textMuted; font.family: win.fontBody; font.pixelSize: 10; font.weight: Font.Medium }
                                                }
                                                // 3DS Program ID or GameTDB code
                                                Rectangle {
                                                    visible: (modelData.id || "") !== ""
                                                    implicitHeight: 20; implicitWidth: pidLabel.implicitWidth + 12; radius: 10
                                                    color: win.cardInner; border.width: 1; border.color: win.borderColor
                                                    Text { id: pidLabel; anchors.centerIn: parent; text: modelData.id || ""; color: win.textMuted; font.family: win.fontMono; font.pixelSize: 10 }
                                                }
                                                // Platform pill
                                                Rectangle {
                                                    implicitHeight: 22; implicitWidth: platLabel.implicitWidth + 14; radius: 11
                                                    color: cCard.isWiiU ? win.cyanPillBg : win.inputBg
                                                    border.width: 1; border.color: cCard.isWiiU ? win.cyanPillBorder : win.borderLight
                                                    Text {
                                                        id: platLabel; anchors.centerIn: parent
                                                        text: cCard.isWiiU ? "Wii U" : (modelData.platform === "cemu" ? "Cemu" : app.tr.compat_catalog_badge)
                                                        color: cCard.isWiiU ? win.cyanBright : win.textPrimary
                                                        font.family: win.fontBody; font.pixelSize: 10; font.weight: Font.Bold
                                                    }
                                                }
                                                // Status pill
                                                Rectangle {
                                                    implicitHeight: 22; implicitWidth: stLabel.implicitWidth + 14; radius: 11
                                                    color: cCard.isLimited ? Qt.rgba(0.96, 0.62, 0.04, 0.16) : win.emeraldFill
                                                    border.width: 1; border.color: cCard.isLimited ? "#F59E0B" : win.emeraldBorder
                                                    Text {
                                                        id: stLabel; anchors.centerIn: parent
                                                        text: compatRoot.statusLabel(modelData.status)
                                                        color: cCard.isLimited ? "#F59E0B" : win.emeraldBadgeTxt
                                                        font.family: win.fontBody; font.pixelSize: 10; font.weight: Font.Bold
                                                    }
                                                }
                                            }
                                            Text {
                                                visible: (modelData.note || "") !== ""
                                                text: modelData.note || ""
                                                color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12
                                                wrapMode: Text.WordWrap; Layout.fillWidth: true
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                // ==================== PAGE 5: AYUDA (CLEAN 3-STEP GUIDE + QUICK CARDS + ACCORDION FAQ) ====================
                Loader {
                    active: win.page === "help"
                    visible: active
                    anchors.fill: parent
                    sourceComponent: ColumnLayout {
                        id: helpRoot
                        anchors.fill: parent; anchors.margins: 24; spacing: 14
                        property string helpQuery: ""
                        property int openFaq: 0

                        // Header + Search + About
                        RowLayout {
                            Layout.fillWidth: true; spacing: 12
                            Text {
                                text: app.tr.help_title
                                color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 26; font.weight: Font.Bold
                                Layout.fillWidth: true
                            }
                            TextField {
                                Layout.preferredWidth: 280; implicitHeight: 34
                                placeholderText: app.tr.help_search
                                text: helpRoot.helpQuery; onTextChanged: helpRoot.helpQuery = text
                                color: win.textPrimary; placeholderTextColor: win.textMuted; font.family: win.fontBody; font.pixelSize: 13
                                background: Rectangle { radius: 9; color: win.cardColor; border.width: 1; border.color: win.borderLight }
                            }
                        }

                        // 3-Step Visual Quick Start Strip
                        RowLayout {
                            Layout.fillWidth: true; spacing: 12
                            Repeater {
                                model: [
                                    { n: "1", t: app.tr.help_step1_t, d: app.tr.help_step1_d },
                                    { n: "2", t: app.tr.help_step2_t, d: app.tr.help_step2_d },
                                    { n: "3", t: app.tr.help_step3_t, d: app.tr.help_step3_d }
                                ]
                                delegate: Rectangle {
                                    Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: stepCol.implicitHeight + 24
                                    radius: 12; color: win.cardColor; border.width: 1; border.color: win.borderColor
                                    RowLayout {
                                        id: stepCol; anchors.fill: parent; anchors.margins: 12; spacing: 10
                                        Rectangle {
                                            Layout.alignment: Qt.AlignTop
                                            width: 28; height: 28; radius: 14; color: win.cyanPillBg; border.width: 1.2; border.color: win.cyan
                                            Text { anchors.centerIn: parent; text: modelData.n; color: win.cyanBright; font.family: win.fontDisplay; font.pixelSize: 13; font.weight: Font.Bold }
                                        }
                                        ColumnLayout {
                                            Layout.fillWidth: true; spacing: 3
                                            Text { text: modelData.t; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 14; font.weight: Font.DemiBold; Layout.fillWidth: true }
                                            Text { text: modelData.d; color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                        }
                                    }
                                }
                            }
                        }

                        // Quick Guides for Required Console Files (1-click concise dialogs)
                        RowLayout {
                            Layout.fillWidth: true; spacing: 10
                            Text {
                                text: app.tr.help_quick_guides
                                color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold
                            }
                            ActionPill {
                                implicitHeight: 32
                                label: app.tr.help_guide_keys
                                onClicked: app.explain("keys")
                            }
                            ActionPill {
                                implicitHeight: 32
                                label: app.tr.help_guide_otp
                                onClicked: app.explain("otp")
                            }
                            ActionPill {
                                implicitHeight: 32
                                label: app.tr.help_guide_sys
                                onClicked: app.explain("system")
                            }
                            Item { Layout.fillWidth: true }
                            Rectangle {
                                implicitHeight: 32; implicitWidth: helpIssueRow.implicitWidth + 24; radius: 16
                                color: helpIssueMa.containsMouse ? win.pillActiveBg : win.inputBg
                                border.width: 1; border.color: helpIssueMa.containsMouse ? win.cyan : win.borderLight
                                Behavior on color { ColorAnimation { duration: 120 } }
                                Behavior on border.color { ColorAnimation { duration: 120 } }
                                RowLayout {
                                    id: helpIssueRow; anchors.centerIn: parent; spacing: 7
                                    NavIcon { width: 16; height: 16; kind: "issue"; strokeColor: helpIssueMa.containsMouse ? win.cyanBright : win.cyan }
                                    Text {
                                        text: app.tr.btn_report_issue
                                        color: helpIssueMa.containsMouse ? win.cyanBright : (win.isDark ? "#FFFFFF" : win.textPrimary)
                                        font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold
                                    }
                                    Text { text: "↗"; color: helpIssueMa.containsMouse ? win.cyanBright : win.textMuted; font.pixelSize: 12; font.weight: Font.Bold }
                                }
                                MouseArea {
                                    id: helpIssueMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: app.openReportModal()
                                }
                            }
                        }

                        // Collapsible Accordion FAQ (scannable, clean, zero wall of text)
                        ListView {
                            Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 8
                            model: app.faq.filter(function(item) {
                                var q = helpRoot.helpQuery.trim().toLowerCase();
                                if (!q) return true;
                                return (item.q || "").toLowerCase().indexOf(q) >= 0 || (item.a || "").toLowerCase().indexOf(q) >= 0;
                            })
                            delegate: Rectangle {
                                id: faqCard
                                width: ListView.view.width
                                property bool expanded: helpRoot.openFaq === index || helpRoot.helpQuery.trim() !== ""
                                implicitHeight: fc.implicitHeight + 24
                                radius: 12
                                color: expanded ? win.faqOpenBg : win.cardColor
                                border.width: 1
                                border.color: expanded ? win.cyan : win.borderColor
                                ColumnLayout {
                                    id: fc; anchors.fill: parent; anchors.margins: 12; spacing: 8
                                    RowLayout {
                                        Layout.fillWidth: true; spacing: 10
                                        Text {
                                            text: faqCard.expanded ? "▾" : "▸"
                                            color: faqCard.expanded ? win.cyanBright : win.textMuted
                                            font.pixelSize: 14; font.weight: Font.Bold
                                        }
                                        Text {
                                            text: modelData.q
                                            color: faqCard.expanded ? win.cyanBright : win.textPrimary
                                            font.family: win.fontDisplay; font.pixelSize: 14; font.weight: Font.DemiBold
                                            wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                    }
                                    Text {
                                        visible: faqCard.expanded
                                        Layout.leftMargin: 20
                                        text: modelData.a
                                        color: win.textMuted; font.family: win.fontBody; font.pixelSize: 13
                                        lineHeight: 1.35
                                        wrapMode: Text.WordWrap; Layout.fillWidth: true
                                    }
                                }
                                MouseArea {
                                    anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                    onClicked: helpRoot.openFaq = (helpRoot.openFaq === index ? -1 : index)
                                }
                            }
                        }
                    }
                }

                // ==================== PAGE 6: ACERCA DE (POLISHED ABOUT + GITHUB CARDS) ====================
                Loader {
                    active: win.page === "about"
                    visible: active
                    anchors.fill: parent
                    sourceComponent: ScrollView {
                        clip: true; contentWidth: availableWidth
                        ColumnLayout {
                            width: parent.width
                            spacing: 16

                            // Hero Header Card
                            Rectangle {
                                Layout.fillWidth: true
                                Layout.leftMargin: 28; Layout.rightMargin: 28; Layout.topMargin: 24
                                implicitHeight: heroRow.implicitHeight + 44
                                radius: 16
                                color: win.cardColor
                                border.width: 1; border.color: win.borderColor
                                clip: true

                                // Top cyan -> red gradient accent line
                                Rectangle {
                                    anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right
                                    height: 3
                                    gradient: Gradient {
                                        orientation: Gradient.Horizontal
                                        GradientStop { position: 0.0; color: win.cyanBright }
                                        GradientStop { position: 0.55; color: win.cyan }
                                        GradientStop { position: 1.0; color: win.redBright }
                                    }
                                }

                                RowLayout {
                                    id: heroRow
                                    anchors.fill: parent; anchors.margins: 22; spacing: 20

                                    Rectangle {
                                        Layout.preferredWidth: 80; Layout.preferredHeight: 80; radius: 18
                                        color: win.cardInner; border.width: 1; border.color: win.borderLight
                                        Image {
                                            anchors.centerIn: parent; width: 62; height: 62
                                            source: app.newLogoUrl || appIcon
                                            fillMode: Image.PreserveAspectFit; smooth: true; mipmap: true
                                        }
                                    }

                                    ColumnLayout {
                                        Layout.fillWidth: true; spacing: 6
                                        RowLayout {
                                            spacing: 10
                                            Text {
                                                text: "3Dii-U Builder"
                                                color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 28; font.weight: Font.Bold
                                            }
                                            Rectangle {
                                                implicitHeight: 24; implicitWidth: abMod.implicitWidth + 18; radius: 12; color: win.red
                                                Text { id: abMod; anchors.centerIn: parent; text: "MOD"; color: "#FFFFFF"; font.family: win.fontDisplay; font.pixelSize: 12; font.weight: Font.Bold }
                                            }
                                            Rectangle {
                                                implicitHeight: 24; implicitWidth: abVer.implicitWidth + 18; radius: 12
                                                color: win.cyanPillBg; border.width: 1; border.color: win.cyan
                                                Text { id: abVer; anchors.centerIn: parent; text: "v" + app.version; color: win.cyanBright; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold }
                                            }
                                            Rectangle {
                                                implicitHeight: 24; implicitWidth: abLic.implicitWidth + 16; radius: 12
                                                color: win.emeraldFill; border.width: 1; border.color: win.emeraldBorder
                                                Text { id: abLic; anchors.centerIn: parent; text: "EUPL-1.2"; color: win.emerald; font.family: win.fontMono; font.pixelSize: 11; font.weight: Font.Bold }
                                            }
                                        }
                                        Text {
                                            text: app.tr.about_desc
                                            color: win.textMuted; font.family: win.fontBody; font.pixelSize: 14
                                            wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                    }

                                    // Subtle stylized "Buy me a coffee" button
                                    Rectangle {
                                        Layout.alignment: Qt.AlignVCenter
                                        implicitHeight: 36; implicitWidth: coffeeRow.implicitWidth + 24; radius: 18
                                        color: coffeeMa.containsMouse ? Qt.rgba(0.96, 0.62, 0.04, 0.20) : Qt.rgba(0.96, 0.62, 0.04, 0.09)
                                        border.width: 1; border.color: coffeeMa.containsMouse ? "#F59E0B" : Qt.rgba(0.96, 0.62, 0.04, 0.36)
                                        RowLayout {
                                            id: coffeeRow; anchors.centerIn: parent; spacing: 8
                                            NavIcon {
                                                width: 17; height: 17; kind: "coffee"
                                                strokeColor: win.isDark ? "#FCD34D" : "#B45309"
                                            }
                                            Text {
                                                text: app.tr.btn_buy_coffee
                                                color: win.isDark ? "#FCD34D" : "#B45309"
                                                font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold
                                            }
                                        }
                                        MouseArea {
                                            id: coffeeMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                            onClicked: Qt.openUrlExternally("https://www.paypal.com/ncp/payment/UVUJNYCRBZU3E")
                                        }
                                    }
                                }
                            }

                            // 2 Clickable GitHub Repository Cards
                            RowLayout {
                                Layout.fillWidth: true
                                Layout.leftMargin: 28; Layout.rightMargin: 28
                                spacing: 16

                                Repeater {
                                    model: [
                                        {
                                            title: "3Dii-U Builder MOD",
                                            sub: app.tr.about_repo_mod,
                                            url: app.sourceUrl || "https://github.com/supermafari007/3Dii-U-Builder-MOD",
                                            accent: win.cyan
                                        },
                                        {
                                            title: "3Dii-U (Original)",
                                            sub: app.tr.about_repo_orig,
                                            url: app.originalUrl || "https://github.com/J-Glitch2502/3dii-u",
                                            accent: win.redBright
                                        }
                                    ]
                                    delegate: Rectangle {
                                        Layout.fillWidth: true; Layout.preferredWidth: 1
                                        implicitHeight: ghRow.implicitHeight + 28
                                        radius: 14
                                        color: ghMa.containsMouse ? win.cardHoverBg : win.cardColor
                                        border.width: 1
                                        border.color: ghMa.containsMouse ? modelData.accent : win.borderColor
                                        RowLayout {
                                            id: ghRow; anchors.fill: parent; anchors.margins: 14; spacing: 14
                                            Rectangle {
                                                width: 46; height: 46; radius: 12
                                                color: win.cardInner; border.width: 1; border.color: win.borderLight
                                                NavIcon { anchors.centerIn: parent; width: 26; height: 26; kind: "github"; strokeColor: win.textPrimary }
                                            }
                                            ColumnLayout {
                                                Layout.fillWidth: true; spacing: 2
                                                Text { text: modelData.title; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 15; font.weight: Font.Bold }
                                                Text { text: modelData.sub; color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true }
                                                Text { text: modelData.url.replace("https://", ""); color: modelData.accent; font.family: win.fontMono; font.pixelSize: 11; elide: Text.ElideRight; Layout.fillWidth: true }
                                            }
                                            Text { text: "↗"; color: modelData.accent; font.pixelSize: 18; font.weight: Font.Bold }
                                        }
                                        MouseArea {
                                            id: ghMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                            onClicked: Qt.openUrlExternally(modelData.url)
                                        }
                                    }
                                }
                            }

                            // 2-Column Credits & Base Technologies (with clickable GitHub profiles & repos)
                            RowLayout {
                                Layout.fillWidth: true
                                Layout.leftMargin: 28; Layout.rightMargin: 28
                                spacing: 16

                                // Left: Updated Credits & License (supermafari007 highlighted, only verified GitHub links show icon)
                                Rectangle {
                                    Layout.fillWidth: true; Layout.preferredWidth: 42; Layout.alignment: Qt.AlignTop
                                    implicitHeight: crCol.implicitHeight + 32
                                    radius: 14; color: win.cardColor; border.width: 1; border.color: win.borderColor
                                    ColumnLayout {
                                        id: crCol; anchors.fill: parent; anchors.margins: 16; spacing: 9
                                        Text {
                                            text: app.tr.about_credits_title
                                            color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 16; font.weight: Font.Bold
                                        }

                                        // Equal-standing author cards: Original Author (J-Glitch2502) & MOD Maintainer (supermafari007)
                                        Repeater {
                                            model: [
                                                {
                                                    name: "J-Glitch2502",
                                                    tag: app.tr.about_tag_upstream,
                                                    tagColor: win.red,
                                                    bg: win.dangerBtnBg,
                                                    border: win.dangerBorder,
                                                    accent: win.redBright,
                                                    desc: app.tr.about_jglitch_desc,
                                                    url: "https://github.com/J-Glitch2502"
                                                },
                                                {
                                                    name: "supermafari007",
                                                    tag: "MOD",
                                                    tagColor: win.cyan,
                                                    bg: win.cyanPillBg,
                                                    border: win.cyanPillBorder,
                                                    accent: win.cyanBright,
                                                    desc: app.tr.about_mod_desc,
                                                    url: "https://github.com/supermafari007"
                                                }
                                            ]
                                            delegate: Rectangle {
                                                Layout.fillWidth: true; implicitHeight: auRow.implicitHeight + 16; radius: 10
                                                color: auMa.containsMouse ? win.cardHoverBg : modelData.bg
                                                border.width: 1; border.color: auMa.containsMouse ? modelData.accent : modelData.border
                                                RowLayout {
                                                    id: auRow; anchors.fill: parent; anchors.margins: 9; spacing: 10
                                                    Rectangle {
                                                        width: 32; height: 32; radius: 8; color: win.cardColor; border.width: 1; border.color: modelData.border
                                                        NavIcon { anchors.centerIn: parent; width: 18; height: 18; kind: "github"; strokeColor: modelData.accent }
                                                    }
                                                    ColumnLayout {
                                                        Layout.fillWidth: true; spacing: 1
                                                        RowLayout {
                                                            spacing: 6
                                                            Text { text: modelData.name; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 13; font.weight: Font.Bold }
                                                            Rectangle {
                                                                implicitHeight: 16; implicitWidth: aTag.implicitWidth + 10; radius: 8; color: modelData.tagColor
                                                                Text { id: aTag; anchors.centerIn: parent; text: modelData.tag; color: modelData.tag === "MOD" ? "#07131A" : "#FFFFFF"; font.pixelSize: 9; font.weight: Font.Bold }
                                                            }
                                                        }
                                                        Text {
                                                            text: modelData.desc
                                                            color: win.textMuted; font.family: win.fontBody; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                                        }
                                                    }
                                                    Text { text: "↗"; color: modelData.accent; font.pixelSize: 13; font.weight: Font.Bold }
                                                }
                                                MouseArea {
                                                    id: auMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                    onClicked: Qt.openUrlExternally(modelData.url)
                                                }
                                            }
                                        }

                                        Repeater {
                                            model: [
                                                {
                                                    role: app.tr.about_role_recomp,
                                                    name: "Nathan Soufflet (nathsou)",
                                                    url: "https://github.com/nathsou"
                                                },
                                                {
                                                    role: app.tr.about_role_code,
                                                    name: "sennecaelen",
                                                    url: "https://github.com/sennecaelen"
                                                },
                                                {
                                                    role: app.tr.about_role_code,
                                                    name: "Clone-34242342",
                                                    url: "https://github.com/Clone-34242342"
                                                },
                                                {
                                                    role: app.tr.about_role_ui,
                                                    name: "syntcity",
                                                    url: ""
                                                }
                                            ]
                                            delegate: Rectangle {
                                                property bool hasGh: modelData.url !== ""
                                                Layout.fillWidth: true; implicitHeight: 34; radius: 9
                                                color: (hasGh && crMa.containsMouse) ? win.cardHoverBg : win.cardInner
                                                border.width: 1; border.color: (hasGh && crMa.containsMouse) ? win.cyan : win.borderColor
                                                RowLayout {
                                                    anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; spacing: 8
                                                    NavIcon { visible: hasGh; width: 16; height: 16; kind: "github"; strokeColor: crMa.containsMouse ? win.cyanBright : win.textMuted }
                                                    Text { text: modelData.name; color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold }
                                                    Text { text: "· " + modelData.role; color: win.textMuted; font.family: win.fontBody; font.pixelSize: 11; elide: Text.ElideRight; Layout.fillWidth: true }
                                                    Text { visible: hasGh; text: "↗"; color: crMa.containsMouse ? win.cyanBright : win.textMuted; font.pixelSize: 12; font.weight: Font.Bold }
                                                }
                                                MouseArea {
                                                    id: crMa; anchors.fill: parent; hoverEnabled: hasGh; enabled: hasGh
                                                    cursorShape: hasGh ? Qt.PointingHandCursor : Qt.ArrowCursor
                                                    onClicked: if (hasGh) Qt.openUrlExternally(modelData.url)
                                                }
                                            }
                                        }
                                        Rectangle { Layout.fillWidth: true; height: 1; color: win.borderColor }
                                        Text {
                                            text: app.tr.about_license
                                            color: win.textMuted; font.family: win.fontBody; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                        }
                                    }
                                }

                                // Right: Organized 2-Column Base Technologies Grid with GitHub Icons & Links
                                Rectangle {
                                    Layout.fillWidth: true; Layout.preferredWidth: 58; Layout.alignment: Qt.AlignTop
                                    implicitHeight: techCol.implicitHeight + 32
                                    radius: 14; color: win.cardColor; border.width: 1; border.color: win.borderColor
                                    ColumnLayout {
                                        id: techCol; anchors.fill: parent; anchors.margins: 16; spacing: 12
                                        Text {
                                            text: app.tr.about_powered_by
                                            color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 16; font.weight: Font.Bold
                                        }
                                        GridLayout {
                                            Layout.fillWidth: true
                                            columns: 2
                                            columnSpacing: 8
                                            rowSpacing: 8
                                            Repeater {
                                                model: [
                                                    { name: "3dsrecomp",       sub: "nathsou · Recompiler",   url: "https://github.com/nathsou/3dsrecomp" },
                                                    { name: "devkitPPC & wut", sub: "devkitPro · Wii U SDK",  url: "https://github.com/devkitPro/wut" },
                                                    { name: "wut-tools",       sub: "devkitPro · elf2rpl",    url: "https://github.com/devkitPro/wut-tools" },
                                                    { name: "CafeGLSL",        sub: "Exzap · Wii U Shaders",  url: "https://github.com/Exzap/CafeGLSL" },
                                                    { name: "makerom",         sub: "3DSGuy · Project_CTR",   url: "https://github.com/3DSGuy/Project_CTR" },
                                                    { name: "pyctr",           sub: "ihaveamac · 3DS I/O",    url: "https://github.com/ihaveamac/pyctr" },
                                                    { name: "woomïnstaller",   sub: "shinyquagsire23",        url: "https://github.com/shinyquagsire23/woominstaller" },
                                                    { name: "FFmpeg",          sub: "AAC Audio Decoder",      url: "https://github.com/FFmpeg/FFmpeg" },
                                                    { name: "Qt & PySide6",    sub: "UI Framework",           url: "https://github.com/qt/qtbase" },
                                                    { name: "PyInstaller",     sub: "App Packaging",          url: "https://github.com/pyinstaller/pyinstaller" },
                                                    { name: "PyCryptodome",    sub: "Legrandin · Crypto",     url: "https://github.com/Legrandin/pycryptodome" },
                                                    { name: "cryptography",    sub: "PyCA · Crypto",          url: "https://github.com/pyca/cryptography" }
                                                ]
                                                delegate: Rectangle {
                                                    Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 42; radius: 9
                                                    color: tpMa.containsMouse ? win.cardHoverBg : win.cardInner
                                                    border.width: 1; border.color: tpMa.containsMouse ? win.cyan : win.borderColor
                                                    RowLayout {
                                                        anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; spacing: 8
                                                        NavIcon { width: 17; height: 17; kind: "github"; strokeColor: tpMa.containsMouse ? win.cyanBright : win.textMuted }
                                                        ColumnLayout {
                                                            Layout.fillWidth: true; spacing: 0
                                                            Text { text: modelData.name; color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold; elide: Text.ElideRight; Layout.fillWidth: true }
                                                            Text { text: modelData.sub; color: win.textMuted; font.family: win.fontBody; font.pixelSize: 10; elide: Text.ElideRight; Layout.fillWidth: true }
                                                        }
                                                        Text { text: "↗"; color: tpMa.containsMouse ? win.cyanBright : win.textMuted; font.pixelSize: 12; font.weight: Font.Bold }
                                                    }
                                                    MouseArea {
                                                        id: tpMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                        onClicked: Qt.openUrlExternally(modelData.url)
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }

                            // Disclaimer Footer
                            Rectangle {
                                Layout.fillWidth: true
                                Layout.leftMargin: 28; Layout.rightMargin: 28
                                implicitHeight: discTxt.implicitHeight + 24
                                radius: 12; color: win.cardInner; border.width: 1; border.color: win.borderColor
                                Text {
                                    id: discTxt; anchors.fill: parent; anchors.margins: 12
                                    text: app.tr.about_disclaimer
                                    color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12; wrapMode: Text.WordWrap
                                }
                            }
                            Item { height: 20 }
                        }
                    }
                }

                // ==================== PAGE 7: WII U TRANSFER TOOLS ====================
                Loader {
                    active: win.page === "transfer"
                    visible: active
                    anchors.fill: parent
                    sourceComponent: ColumnLayout {
                        id: ttRoot
                        anchors.fill: parent; anchors.margins: 24; spacing: 14
                        opacity: 0
                        Component.onCompleted: {
                            app.refreshTransferTools()
                            ttFadeIn.start()
                        }
                        NumberAnimation { id: ttFadeIn; target: ttRoot; property: "opacity"; from: 0.0; to: 1.0; duration: 260; easing.type: Easing.OutCubic }

                        // Guided arrival banner right after a completed build
                        Rectangle {
                            visible: win.ttJustBuilt && win.ttMode === ""
                            Layout.fillWidth: true; implicitHeight: 42; radius: 11
                            color: win.emeraldFill; border.width: 1; border.color: win.emeraldBorder
                            RowLayout {
                                anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 12; spacing: 10
                                Rectangle {
                                    width: 22; height: 22; radius: 11; color: win.emerald
                                    Text { anchors.centerIn: parent; text: "✓"; color: "#07131A"; font.pixelSize: 12; font.weight: Font.Bold }
                                }
                                Text {
                                    text: app.tr.tt_ready_banner
                                    color: win.emeraldBadgeTxt; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold
                                    Layout.fillWidth: true; elide: Text.ElideRight
                                }
                                Text {
                                    text: "✕"; color: win.emeraldBadgeTxt; font.pixelSize: 12; font.weight: Font.Bold
                                    MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: win.ttJustBuilt = false }
                                }
                            }
                        }

                        // Header + Install to SD button + Switch Mode button
                        RowLayout {
                            Layout.fillWidth: true; spacing: 10
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 2
                                Text {
                                    text: app.tr.tt_title
                                    color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 26; font.weight: Font.Bold
                                }
                                Text {
                                    text: app.tr.tt_sub
                                    color: win.textMuted; font.family: win.fontBody; font.pixelSize: 13
                                    elide: Text.ElideRight; Layout.fillWidth: true
                                }
                            }
                            SoftButton {
                                visible: win.ttMode !== ""
                                label: "← " + app.tr.tt_change_mode
                                implicitHeight: 34
                                onClicked: { win.ttMode = ""; app.refreshTransferTools() }
                            }
                            ActionPill {
                                implicitHeight: 34
                                enabled: !app.ttSdInstalling
                                opacity: enabled ? 1.0 : 0.65
                                active: true
                                label: app.ttSdInstalling ? app.tr.tt_installing_sd : app.tr.tt_btn_install_sd
                                onClicked: app.installTransferToolsToSd()
                            }
                        }

                        // Background SD Installer status banner
                        Rectangle {
                            visible: app.ttSdInstallMsg !== ""
                            Layout.fillWidth: true; implicitHeight: 38; radius: 10
                            color: app.ttSdInstalling ? win.cyanPillBg : win.emeraldFill
                            border.width: 1; border.color: app.ttSdInstalling ? win.cyan : win.emeraldBorder
                            RowLayout {
                                anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; spacing: 10
                                Rectangle { width: 8; height: 8; radius: 4; color: app.ttSdInstalling ? win.cyanBright : win.emerald }
                                Text {
                                    text: app.ttSdInstallMsg
                                    color: app.ttSdInstalling ? win.cyanBright : win.emeraldBadgeTxt
                                    font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold
                                    Layout.fillWidth: true; elide: Text.ElideRight
                                }
                            }
                        }

                        // ==================== STEP 1: MODE CHOOSER (4 CARDS) ====================
                        GridLayout {
                            visible: win.ttMode === ""
                            Layout.fillWidth: true; Layout.fillHeight: true
                            columns: 2; columnSpacing: 16; rowSpacing: 16

                            Repeater {
                                model: app.isMac ? [
                                    { id: "net",     icon: "wifi",    title: app.tr.tt_mode_net,     desc: app.tr.tt_mode_net_desc,     accent: win.cyan },
                                    { id: "usb",     icon: "usb",     title: app.tr.tt_mode_usb,     desc: app.tr.tt_mode_usb_desc,     accent: win.emerald },
                                    { id: "sd",      icon: "sd",      title: app.tr.tt_mode_sd,      desc: app.tr.tt_mode_sd_desc,      accent: "#38BDF8" }
                                ] : [
                                    { id: "net",     icon: "wifi",    title: app.tr.tt_mode_net,     desc: app.tr.tt_mode_net_desc,     accent: win.cyan },
                                    { id: "usb",     icon: "usb",     title: app.tr.tt_mode_usb,     desc: app.tr.tt_mode_usb_desc,     accent: win.emerald },
                                    { id: "sd",      icon: "sd",      title: app.tr.tt_mode_sd,      desc: app.tr.tt_mode_sd_desc,      accent: "#38BDF8" },
                                    { id: "android", icon: "android", title: app.tr.tt_mode_android, desc: app.tr.tt_mode_android_desc, accent: "#22C55E" }
                                ]
                                delegate: Rectangle {
                                    property bool modeLocked: app.ttWuhbOnly && modelData.id !== "sd"
                                    Layout.fillWidth: true; Layout.fillHeight: true
                                    Layout.preferredWidth: 1; Layout.preferredHeight: 1
                                    radius: 16
                                    opacity: modeLocked ? 0.38 : 1.0
                                    color: (!modeLocked && modeMa.containsMouse) ? win.cardHoverBg : win.cardColor
                                    border.width: (!modeLocked && modeMa.containsMouse) ? 1.5 : 1
                                    border.color: (!modeLocked && modeMa.containsMouse) ? modelData.accent : win.borderColor
                                    clip: true

                                    Rectangle {
                                        anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right
                                        height: 3; color: modeLocked ? win.borderColor : modelData.accent
                                    }

                                    ColumnLayout {
                                        anchors.centerIn: parent; width: parent.width - 44; spacing: 12
                                        Rectangle {
                                            Layout.alignment: Qt.AlignHCenter
                                            width: 58; height: 58; radius: 16
                                            color: win.cardInner; border.width: 1; border.color: win.borderLight
                                            NavIcon { anchors.centerIn: parent; width: 30; height: 30; kind: modelData.icon; strokeColor: modeLocked ? win.textMuted : modelData.accent }
                                        }
                                        Text {
                                            Layout.alignment: Qt.AlignHCenter
                                            text: modelData.title
                                            color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 19; font.weight: Font.Bold
                                        }
                                        Text {
                                            Layout.fillWidth: true
                                            text: modeLocked ? "Solo disponible para formato WUP" : (app.ttWuhbOnly && modelData.id === "sd" ? "Copia tus archivos Homebrew (.wuhb) directo a /wiiu/apps/ en tu tarjeta SD." : modelData.desc)
                                            color: win.textMuted; font.family: win.fontBody; font.pixelSize: 13
                                            horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                                        }
                                    }

                                    MouseArea {
                                        id: modeMa; anchors.fill: parent; hoverEnabled: !parent.modeLocked; enabled: !parent.modeLocked
                                        cursorShape: parent.modeLocked ? Qt.ForbiddenCursor : Qt.PointingHandCursor
                                        onClicked: {
                                            win.ttMode = modelData.id
                                            win.ttClearSel()
                                            app.refreshTransferTools()
                                        }
                                    }
                                }
                            }
                        }

                        // ==================== STEP 2: ACTIVE MODE WORKSPACE ====================
                        ColumnLayout {
                            visible: win.ttMode !== ""
                            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 12

                            // Compiled WUP source folder bar
                            Rectangle {
                                Layout.fillWidth: true; implicitHeight: 48; radius: 12
                                color: win.cardColor; border.width: 1; border.color: win.borderColor
                                RowLayout {
                                    anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 12; spacing: 10
                                    Text { text: app.tr.tt_source_dir + ":"; color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold }
                                    Text {
                                        text: app.ttSourceDir || "-"
                                        color: win.textPrimary; font.family: win.fontMono; font.pixelSize: 12
                                        elide: Text.ElideMiddle; Layout.fillWidth: true
                                    }
                                    SoftButton { label: app.tr.btn_change; implicitHeight: 30; onClicked: app.chooseTransferSourceDir() }
                                    SoftButton { visible: app.ttUsingTempDir; label: "↺"; implicitHeight: 30; onClicked: app.resetTransferSourceDir() }
                                    SoftButton { label: app.tr.gdir_refresh; implicitHeight: 30; onClicked: app.refreshTransferTools() }
                                }
                            }

                            // Main 2-column split: Left = Compiled WUP list, Right = Mode Controls
                            RowLayout {
                                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 14

                                // LEFT: Selectable list of compiled WUP games
                                Rectangle {
                                    Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 56
                                    radius: 14; color: win.cardColor; border.width: 1; border.color: win.borderColor
                                    ColumnLayout {
                                        anchors.fill: parent; anchors.margins: 14; spacing: 10
                                        RowLayout {
                                            Layout.fillWidth: true; spacing: 8
                                            Text {
                                                text: (app.ttPackages || []).length + " " + app.tr.tt_pkgs_found
                                                color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 15; font.weight: Font.Bold
                                                Layout.fillWidth: true
                                            }
                                            SoftButton { label: app.tr.tt_select_all; implicitHeight: 28; onClicked: win.ttSelectAll() }
                                            SoftButton { visible: win.ttSelectedCount > 0; label: app.tr.tt_clear_sel; implicitHeight: 28; onClicked: win.ttClearSel() }
                                        }

                                        Rectangle {
                                            Layout.fillWidth: true; Layout.fillHeight: true
                                            radius: 10; color: win.railColor; border.width: 1; border.color: win.borderColor; clip: true

                                            Text {
                                                visible: (app.ttPackages || []).length === 0
                                                anchors.centerIn: parent; width: parent.width - 36
                                                text: app.tr.tt_no_pkgs
                                                color: win.textMuted; font.family: win.fontBody; font.pixelSize: 13
                                                horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                                            }

                                            ListView {
                                                id: ttPkgList
                                                anchors.fill: parent; anchors.margins: 8; spacing: 6; clip: true
                                                boundsBehavior: Flickable.StopAtBounds
                                                model: app.ttPackages
                                                ScrollBar.vertical: ScrollBar {
                                                    policy: ScrollBar.AsNeeded; width: 7
                                                    contentItem: Rectangle { implicitWidth: 6; radius: 3; color: parent.pressed ? win.cyan : win.borderLight }
                                                }
                                                delegate: Rectangle {
                                                    id: ttRow
                                                    width: ttPkgList.width - (ttPkgList.contentHeight > ttPkgList.height ? 12 : 0)
                                                    implicitHeight: 58; radius: 10
                                                    property bool checked: !!win.ttSelected[modelData.path]
                                                    color: ttRow.checked ? win.pillActiveBg : (ttRowMa.containsMouse ? win.cardHoverBg : win.cardInner)
                                                    border.width: ttRow.checked ? 1.5 : 1
                                                    border.color: ttRow.checked ? win.cyan : win.borderColor

                                                    MouseArea {
                                                        id: ttRowMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                        onClicked: win.ttToggle(modelData.path)
                                                    }

                                                    RowLayout {
                                                        anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12; spacing: 10
                                                        Rectangle {
                                                            Layout.preferredWidth: 18; Layout.preferredHeight: 18; radius: 5
                                                            color: ttRow.checked ? win.cyan : win.inputBg
                                                            border.width: 1.5; border.color: ttRow.checked ? win.cyan : win.borderLight
                                                            Text { visible: ttRow.checked; anchors.centerIn: parent; text: "✓"; color: "#07131A"; font.pixelSize: 11; font.weight: Font.Bold }
                                                        }
                                                        Rectangle {
                                                            Layout.preferredWidth: 42; Layout.preferredHeight: 42; radius: 8
                                                            color: win.bgColor; border.width: 1; border.color: win.borderLight; clip: true
                                                            Image {
                                                                anchors.fill: parent
                                                                source: modelData.thumb || app.newLogoUrl
                                                                asynchronous: true; cache: true
                                                                sourceSize.width: 64; sourceSize.height: 64
                                                                fillMode: Image.PreserveAspectCrop; smooth: true
                                                                onStatusChanged: if (status === Image.Error && source !== app.newLogoUrl) source = app.newLogoUrl
                                                            }
                                                        }
                                                        ColumnLayout {
                                                            Layout.fillWidth: true; spacing: 1
                                                            Text { text: modelData.name; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 13; font.weight: Font.DemiBold; elide: Text.ElideRight; Layout.fillWidth: true }
                                                            Text { text: modelData.size_text + " · " + modelData.file_count + " files"; color: win.textMuted; font.family: win.fontMono; font.pixelSize: 10 }
                                                        }
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }

                                // RIGHT: Mode-specific controls panel
                                Rectangle {
                                    Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 44
                                    radius: 14; color: win.cardColor; border.width: 1; border.color: win.borderColor
                                    ColumnLayout {
                                        anchors.fill: parent; anchors.margins: 16; spacing: 12

                                        // ---- MODE: NETWORK (NFSA SERVER) ----
                                        ColumnLayout {
                                            visible: win.ttMode === "net"
                                            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 12
                                            RowLayout {
                                                spacing: 8
                                                NavIcon { width: 20; height: 20; kind: "wifi"; strokeColor: win.cyanBright }
                                                Text { text: app.tr.tt_mode_net; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 17; font.weight: Font.Bold; Layout.fillWidth: true }
                                            }
                                            Rectangle {
                                                Layout.fillWidth: true; implicitHeight: 62; radius: 10
                                                color: app.ttServerRunning ? win.emeraldFill : win.cardInner
                                                border.width: 1; border.color: app.ttServerRunning ? win.emeraldBorder : win.borderColor
                                                ColumnLayout {
                                                    anchors.fill: parent; anchors.margins: 10; spacing: 3
                                                    RowLayout {
                                                        spacing: 6
                                                        Rectangle { width: 8; height: 8; radius: 4; color: app.ttServerRunning ? win.emerald : win.textMuted }
                                                        Text {
                                                            text: app.ttServerRunning ? app.tr.tt_server_on : app.tr.tt_server_off
                                                            color: app.ttServerRunning ? win.emeraldBadgeTxt : win.textMuted
                                                            font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.Bold
                                                        }
                                                    }
                                                    Text {
                                                        text: "IP: " + app.ttLocalIp + ":" + app.ttServerPort + "  ·  UDP 7332"
                                                        color: win.textPrimary; font.family: win.fontMono; font.pixelSize: 12
                                                    }
                                                }
                                            }
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 10
                                                Text { text: app.tr.tt_clients_lbl + " " + app.ttClients; color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 12; Layout.fillWidth: true }
                                                Text { text: app.ttSpeedText; color: win.cyanBright; font.family: win.fontMono; font.pixelSize: 12; font.weight: Font.Bold }
                                            }
                                            Text {
                                                visible: app.ttCurrentPkg !== ""
                                                text: "→ " + app.ttCurrentPkg
                                                color: win.cyanBright; font.family: win.fontBody; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true
                                            }
                                            Text {
                                                text: app.tr.tt_server_hint
                                                color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                            }
                                            Item { Layout.fillHeight: true }
                                            ActionPill {
                                                Layout.fillWidth: true; implicitHeight: 40; primary: !app.ttServerRunning
                                                label: app.ttServerRunning ? app.tr.tt_stop_server : app.tr.tt_start_server
                                                onClicked: app.toggleTransferServer(win.ttSelectedNames())
                                            }
                                        }

                                        // ---- MODE: USB ----
                                        ColumnLayout {
                                            visible: win.ttMode === "usb"
                                            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 10
                                            RowLayout {
                                                spacing: 8
                                                NavIcon { width: 20; height: 20; kind: "usb"; strokeColor: win.emerald }
                                                Text { text: app.tr.tt_mode_usb; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 17; font.weight: Font.Bold; Layout.fillWidth: true }
                                            }
                                            Text { text: app.tr.tt_dest_usb; color: win.textMuted; font.pixelSize: 12; font.weight: Font.DemiBold }
                                            Flow {
                                                Layout.fillWidth: true; spacing: 6
                                                Repeater {
                                                    model: app.ttDrives
                                                    delegate: ActionPill {
                                                        implicitHeight: 30; label: modelData.label
                                                        active: app.ttSelectedUsb === modelData.path
                                                        onClicked: app.selectUsbDrive(modelData.path)
                                                    }
                                                }
                                            }
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 8
                                                Rectangle {
                                                    Layout.fillWidth: true; implicitHeight: 34; radius: 8
                                                    color: win.inputBg; border.width: 1; border.color: win.borderColor
                                                    Text {
                                                        anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; verticalAlignment: Text.AlignVCenter
                                                        text: app.ttSelectedUsb ? (app.ttSelectedUsb.replace(/[\\\/]+$/, "") + "\\install") : app.tr.tt_no_drive
                                                        color: app.ttSelectedUsb ? win.textPrimary : win.textMuted; font.family: win.fontMono; font.pixelSize: 11; elide: Text.ElideMiddle
                                                    }
                                                }
                                                SoftButton { label: app.tr.btn_change; implicitHeight: 34; onClicked: app.chooseUsbDest() }
                                            }
                                            Item { Layout.fillHeight: true }
                                            ActionPill {
                                                Layout.fillWidth: true; implicitHeight: 40; primary: true
                                                enabled: !app.ttBusy && (app.ttPackages || []).length > 0
                                                opacity: enabled ? 1.0 : 0.45
                                                label: app.tr.tt_btn_send_usb + (win.ttSelectedCount > 0 ? (" (" + win.ttSelectedCount + ")") : "")
                                                onClicked: app.sendToUsb(win.ttSelectedPaths())
                                            }
                                        }

                                        // ---- MODE: SD ----
                                        ColumnLayout {
                                            visible: win.ttMode === "sd"
                                            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 10
                                            RowLayout {
                                                spacing: 8
                                                NavIcon { width: 20; height: 20; kind: "sd"; strokeColor: "#38BDF8" }
                                                Text { text: app.tr.tt_mode_sd; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 17; font.weight: Font.Bold; Layout.fillWidth: true }
                                            }
                                            Text { text: app.tr.tt_dest_sd; color: win.textMuted; font.pixelSize: 12; font.weight: Font.DemiBold }
                                            Flow {
                                                Layout.fillWidth: true; spacing: 6
                                                Repeater {
                                                    model: app.ttDrives
                                                    delegate: ActionPill {
                                                        implicitHeight: 30; label: modelData.label + (modelData.is_wiiu_sd ? " · Wii U" : "")
                                                        active: app.ttSelectedSd === modelData.path
                                                        onClicked: app.selectSdDrive(modelData.path)
                                                    }
                                                }
                                            }
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 8
                                                Rectangle {
                                                    Layout.fillWidth: true; implicitHeight: 34; radius: 8
                                                    color: win.inputBg; border.width: 1; border.color: win.borderColor
                                                    Text {
                                                        anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; verticalAlignment: Text.AlignVCenter
                                                        text: app.ttSelectedSd ? (app.ttSelectedSd.replace(/[\\\/]+$/, "").toLowerCase().endsWith("\\install") || app.ttSelectedSd.replace(/[\\\/]+$/, "").toLowerCase().endsWith("/install") ? app.ttSelectedSd.replace(/[\\\/]+$/, "") : (app.ttSelectedSd.replace(/[\\\/]+$/, "") + "\\install")) : app.tr.tt_no_drive
                                                        color: app.ttSelectedSd ? win.textPrimary : win.textMuted; font.family: win.fontMono; font.pixelSize: 11; elide: Text.ElideMiddle
                                                    }
                                                }
                                                SoftButton { label: app.tr.btn_change; implicitHeight: 34; onClicked: app.chooseSdDest() }
                                            }
                                            Item { Layout.fillHeight: true }
                                            ActionPill {
                                                Layout.fillWidth: true; implicitHeight: 40; primary: true
                                                enabled: !app.ttBusy && app.ttSelectedSd !== "" && (app.ttPackages || []).length > 0
                                                opacity: enabled ? 1.0 : 0.45
                                                label: app.tr.tt_btn_send_sd + (win.ttSelectedCount > 0 ? (" (" + win.ttSelectedCount + ")") : "")
                                                onClicked: app.sendToSd(win.ttSelectedPaths())
                                            }
                                        }

                                        // ---- MODE: ANDROID (DIRECT USB TO /WiiU_Transfer) ----
                                        ColumnLayout {
                                            visible: win.ttMode === "android"
                                            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 12
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 8
                                                NavIcon { width: 20; height: 20; kind: "android"; strokeColor: "#22C55E" }
                                                Text { text: app.tr.tt_mode_android; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 17; font.weight: Font.Bold; Layout.fillWidth: true }
                                                SoftButton { implicitHeight: 28; label: app.tr.gdir_refresh; onClicked: app.refreshTransferTools() }
                                            }

                                            // Detected Android device + destination path card
                                            Rectangle {
                                                Layout.fillWidth: true; implicitHeight: andDevCol.implicitHeight + 22; radius: 12
                                                color: win.cardInner; border.width: 1; border.color: app.ttAndroidDevices.length > 0 ? win.emeraldBorder : win.borderColor
                                                ColumnLayout {
                                                    id: andDevCol; anchors.fill: parent; anchors.margins: 11; spacing: 8
                                                    RowLayout {
                                                        Layout.fillWidth: true; spacing: 6
                                                        Rectangle { width: 8; height: 8; radius: 4; color: (app.ttAndroidDevices.length > 0 || app.ttManualAndroidDir !== "") ? win.emerald : win.textMuted }
                                                        Text { text: app.tr.tt_dest_android; color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold; Layout.fillWidth: true }
                                                    }
                                                    Flow {
                                                        visible: app.ttAndroidDevices.length > 0
                                                        Layout.fillWidth: true; spacing: 6
                                                        Repeater {
                                                            model: app.ttAndroidDevices
                                                            delegate: ActionPill {
                                                                implicitHeight: 30; label: modelData.label
                                                                active: app.ttSelectedAndroidId === modelData.id && app.ttManualAndroidDir === ""
                                                                onClicked: app.selectAndroidDevice(modelData.id)
                                                            }
                                                        }
                                                    }
                                                    RowLayout {
                                                        Layout.fillWidth: true; spacing: 8
                                                        Rectangle {
                                                            Layout.fillWidth: true; implicitHeight: 34; radius: 8
                                                            color: win.inputBg; border.width: 1; border.color: win.borderColor
                                                            Text {
                                                                anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; verticalAlignment: Text.AlignVCenter
                                                                text: app.ttManualAndroidDir
                                                                      ? (app.ttManualAndroidDir.replace(/[\\\/]+$/, "") + "\\WiiU_Transfer")
                                                                      : (app.ttAndroidDevices.length > 0 ? "/WiiU_Transfer (Android USB)" : app.tr.tt_no_android)
                                                                color: (app.ttManualAndroidDir || app.ttAndroidDevices.length > 0) ? win.textPrimary : win.textMuted
                                                                font.family: win.fontMono; font.pixelSize: 11; elide: Text.ElideMiddle
                                                            }
                                                        }
                                                        SoftButton { label: app.tr.btn_change; implicitHeight: 34; onClicked: app.chooseAndroidManualDir() }
                                                    }
                                                }
                                            }

                                            // Primary Action Button: Send directly to Android over USB
                                            ActionPill {
                                                Layout.fillWidth: true; implicitHeight: 42; primary: true
                                                enabled: !app.ttBusy && (app.ttPackages || []).length > 0
                                                opacity: enabled ? 1.0 : 0.45
                                                label: app.tr.tt_btn_send_android + (win.ttSelectedCount > 0 ? (" (" + win.ttSelectedCount + ")") : "")
                                                onClicked: app.sendToAndroid(win.ttSelectedPaths())
                                            }

                                            Item { Layout.fillHeight: true }

                                            // QR Card for Android APK (crisp HD QR + click to enlarge)
                                            Rectangle {
                                                Layout.fillWidth: true; implicitHeight: 132; radius: 12
                                                color: win.cardInner; border.width: 1; border.color: win.borderColor
                                                RowLayout {
                                                    anchors.fill: parent; anchors.margins: 10; spacing: 12
                                                    Rectangle {
                                                        Layout.preferredWidth: 110; Layout.preferredHeight: 110; radius: 9
                                                        color: "#FFFFFF"
                                                        border.width: qrCardMa.containsMouse ? 2 : 1
                                                        border.color: qrCardMa.containsMouse ? win.cyan : win.borderLight
                                                        clip: true
                                                        Image {
                                                            anchors.fill: parent; anchors.margins: 4
                                                            source: app.qrAndroidUrl
                                                            fillMode: Image.PreserveAspectFit
                                                            smooth: false; mipmap: false
                                                        }
                                                        MouseArea {
                                                            id: qrCardMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                            onClicked: { win.qrZoomKind = "apk"; win.qrZoomOpen = true }
                                                        }
                                                    }
                                                    ColumnLayout {
                                                        Layout.fillWidth: true; spacing: 4
                                                        Text { text: app.tr.tt_qr_title; color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 12; font.weight: Font.Bold; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                        Text { text: app.tr.tt_qr_sub; color: win.textMuted; font.family: win.fontBody; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                                        SoftButton {
                                                            implicitHeight: 26; label: app.tr.tt_btn_download_apk + " (v" + app.ttLatestVersion + ") ↗"
                                                            onClicked: Qt.openUrlExternally(app.androidApkUrl)
                                                        }
                                                    }
                                                }
                                            }
                                        }

                                        // Shared Copy Progress / Completion / Error feedback
                                        ColumnLayout {
                                            visible: app.ttBusy || app.ttDoneText !== "" || app.ttErrorText !== ""
                                            Layout.fillWidth: true; spacing: 6
                                            RowLayout {
                                                visible: app.ttBusy; Layout.fillWidth: true
                                                Text { text: app.ttStatusText || "..."; color: win.textPrimary; font.pixelSize: 11; elide: Text.ElideRight; Layout.fillWidth: true }
                                                Text { text: Math.round(app.ttProgress * 100) + "%"; color: win.cyanBright; font.family: win.fontMono; font.pixelSize: 11; font.weight: Font.Bold }
                                                SoftButton { implicitHeight: 24; label: app.tr.btn_cancel; onClicked: app.cancelTransferCopy() }
                                            }
                                            Rectangle {
                                                visible: app.ttBusy; Layout.fillWidth: true; height: 8; radius: 4; color: win.trackBg; clip: true
                                                Rectangle { height: parent.height; radius: 4; width: parent.width * Math.max(0.04, Math.min(1, app.ttProgress)); color: win.cyan }
                                            }
                                            Rectangle {
                                                visible: app.ttDoneText !== ""
                                                Layout.fillWidth: true; implicitHeight: ttDoneLbl.implicitHeight + 16; radius: 9
                                                color: win.emeraldFill; border.width: 1; border.color: win.emeraldBorder
                                                Text {
                                                    id: ttDoneLbl; anchors.fill: parent; anchors.margins: 8
                                                    text: "✓ " + app.ttDoneText
                                                    color: win.emeraldBadgeTxt; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.Bold; wrapMode: Text.WordWrap
                                                }
                                            }
                                            Rectangle {
                                                visible: app.ttErrorText !== ""
                                                Layout.fillWidth: true; implicitHeight: ttErrLbl.implicitHeight + 16; radius: 9
                                                color: win.dangerBg; border.width: 1; border.color: win.dangerBorder
                                                Text {
                                                    id: ttErrLbl; anchors.fill: parent; anchors.margins: 8
                                                    text: app.ttErrorText
                                                    color: win.dangerText; font.family: win.fontBody; font.pixelSize: 11; wrapMode: Text.WordWrap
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
    }

    // ==================== GAMES DIRECTORY MODAL OVERLAY ====================
    Rectangle {
        id: gdirOverlay
        visible: app.gamesDirOpen
        anchors.fill: parent
        color: Qt.rgba(0, 0, 0, 0.72)
        z: 96
        onVisibleChanged: {
            if (visible) {
                win.gdirClearSelection()
                win.gdirSearch = ""
            }
        }
        MouseArea { anchors.fill: parent; onClicked: app.closeGamesDirectory() }

        Rectangle {
            anchors.centerIn: parent
            width: Math.min(win.width - 80, 820)
            height: Math.min(win.height - 70, 620)
            radius: 16
            color: win.cardColor
            border.width: 1.5; border.color: win.cyanPillBorder
            MouseArea { anchors.fill: parent } // absorb clicks inside modal

            ColumnLayout {
                anchors.fill: parent; anchors.margins: 18; spacing: 12

                // Header
                RowLayout {
                    Layout.fillWidth: true; spacing: 10
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 3
                        RowLayout {
                            spacing: 8
                            Text {
                                text: app.tr.gdir_title
                                color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 19; font.weight: Font.Bold
                            }
                            Rectangle {
                                implicitHeight: 22; implicitWidth: gdirLiveRow.implicitWidth + 14; radius: 11
                                color: app.gamesDirScanning ? win.cyanPillBg : win.emeraldFill
                                border.width: 1; border.color: app.gamesDirScanning ? win.cyan : win.emeraldBorder
                                RowLayout {
                                    id: gdirLiveRow; anchors.centerIn: parent; spacing: 5
                                    Rectangle { width: 6; height: 6; radius: 3; color: app.gamesDirScanning ? win.cyanBright : win.emerald }
                                    Text {
                                        text: app.gamesDirScanning ? app.tr.gdir_scanning : app.tr.gdir_live
                                        color: app.gamesDirScanning ? win.cyanBright : win.emeraldBadgeTxt
                                        font.family: win.fontBody; font.pixelSize: 10; font.weight: Font.DemiBold
                                    }
                                }
                            }
                        }
                        Text {
                            text: app.gamesDir || app.tr.games_dir_unset
                            color: win.textMuted; font.family: win.fontMono; font.pixelSize: 11
                            elide: Text.ElideMiddle; Layout.fillWidth: true
                        }
                    }
                    SoftButton { label: app.tr.gdir_change_folder; implicitHeight: 30; onClicked: app.changeGamesDirectory() }
                    SoftButton { label: app.tr.gdir_refresh; implicitHeight: 30; onClicked: app.refreshGamesDirectory() }
                    Rectangle {
                        width: 30; height: 30; radius: 15
                        color: gdirCloseMa.containsMouse ? win.softBtnHover : win.softBtnBg
                        border.width: 1; border.color: win.borderLight
                        Text { anchors.centerIn: parent; text: "✕"; color: win.textPrimary; font.pixelSize: 12; font.weight: Font.Bold }
                        MouseArea { id: gdirCloseMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: app.closeGamesDirectory() }
                    }
                }

                // Search & Selection toolbar
                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    Rectangle {
                        Layout.fillWidth: true; implicitHeight: 34; radius: 9
                        color: win.inputBg; border.width: 1; border.color: gdirSearchInput.activeFocus ? win.cyan : win.borderLight
                        TextInput {
                            id: gdirSearchInput
                            anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12
                            verticalAlignment: TextInput.AlignVCenter
                            color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 13
                            selectByMouse: true; clip: true
                            text: win.gdirSearch
                            onTextChanged: win.gdirSearch = text
                            Text {
                                visible: !parent.text
                                anchors.fill: parent; verticalAlignment: Text.AlignVCenter
                                text: app.tr.gdir_search
                                color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12
                            }
                        }
                    }
                    SoftButton { label: app.tr.gdir_select_all; implicitHeight: 32; onClicked: win.gdirSelectAllVisible() }
                    SoftButton { visible: win.gdirSelectedCount > 0; label: app.tr.gdir_clear_sel; implicitHeight: 32; onClicked: win.gdirClearSelection() }
                    Text {
                        property int totalVis: win.gdirFiltered().length
                        text: totalVis + " " + app.tr.gdir_games_found + (win.gdirSelectedCount > 0 ? (" · " + win.gdirSelectedCount + " " + app.tr.gdir_selected_count) : "")
                        color: win.gdirSelectedCount > 0 ? win.cyanBright : win.textMuted
                        font.family: win.fontBody; font.pixelSize: 12; font.weight: win.gdirSelectedCount > 0 ? Font.DemiBold : Font.Normal
                    }
                }

                // Games list
                Rectangle {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    radius: 12; color: win.railColor; border.width: 1; border.color: win.borderColor
                    clip: true

                    Text {
                        visible: !app.gamesDirScanning && win.gdirFiltered().length === 0
                        anchors.centerIn: parent; width: parent.width - 40
                        text: app.tr.gdir_empty
                        color: win.textMuted; font.family: win.fontBody; font.pixelSize: 13
                        horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                    }

                    ListView {
                        id: gdirList
                        anchors.fill: parent; anchors.margins: 8
                        spacing: 6; clip: true
                        boundsBehavior: Flickable.StopAtBounds
                        model: win.gdirFiltered()
                        ScrollBar.vertical: ScrollBar {
                            policy: ScrollBar.AsNeeded; width: 7
                            contentItem: Rectangle {
                                implicitWidth: 6; radius: 3
                                color: parent.pressed ? win.cyan : (parent.hovered ? win.borderLight : win.borderColor)
                            }
                        }
                        delegate: Rectangle {
                            id: gdirRow
                            width: gdirList.width - (gdirList.contentHeight > gdirList.height ? 12 : 0)
                            implicitHeight: 60; radius: 10
                            property bool checked: !!win.gdirSelected[modelData.path]
                            color: checked ? win.pillActiveBg : (gdirRowMa.containsMouse ? win.cardHoverBg : win.cardInner)
                            border.width: checked ? 1.5 : 1
                            border.color: checked ? win.cyan : (gdirRowMa.containsMouse ? win.borderLight : win.borderColor)

                            MouseArea {
                                id: gdirRowMa
                                anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: win.gdirToggle(modelData.path)
                                onDoubleClicked: app.openFromDirectory(modelData.path)
                            }

                            RowLayout {
                                anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12; spacing: 12

                                // Checkbox
                                Rectangle {
                                    Layout.preferredWidth: 20; Layout.preferredHeight: 20; radius: 6
                                    color: gdirRow.checked ? win.cyan : win.inputBg
                                    border.width: 1.5; border.color: gdirRow.checked ? win.cyan : win.borderLight
                                    Text {
                                        visible: gdirRow.checked; anchors.centerIn: parent
                                        text: "✓"; color: "#07131A"; font.pixelSize: 12; font.weight: Font.Bold
                                    }
                                }

                                // Thumbnail
                                Rectangle {
                                    Layout.preferredWidth: 44; Layout.preferredHeight: 44; radius: 8
                                    color: win.bgColor; border.width: 1; border.color: win.borderLight; clip: true
                                    Image {
                                        anchors.fill: parent
                                        source: modelData.cover || modelData.icon || app.newLogoUrl
                                        fillMode: Image.PreserveAspectCrop; smooth: true; mipmap: true
                                    }
                                }

                                // Name & metadata
                                ColumnLayout {
                                    Layout.fillWidth: true; spacing: 2
                                    Text {
                                        text: modelData.name
                                        color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 14; font.weight: Font.DemiBold
                                        elide: Text.ElideRight; Layout.fillWidth: true
                                    }
                                    RowLayout {
                                        spacing: 8
                                        Text {
                                            text: (modelData.product ? modelData.product + " · " : "") + (modelData.titleId ? modelData.titleId + " · " : "") + modelData.ext + " · " + modelData.sizeText
                                            color: win.textMuted; font.family: win.fontMono; font.pixelSize: 11
                                            elide: Text.ElideRight; Layout.fillWidth: true
                                        }
                                    }
                                }

                                // Quick open single game button
                                SoftButton {
                                    label: app.tr.gdir_open_one
                                    implicitHeight: 28
                                    onClicked: app.openFromDirectory(modelData.path)
                                }
                            }
                        }
                    }
                }

                // Footer actions
                RowLayout {
                    Layout.fillWidth: true; spacing: 10
                    Text {
                        text: app.tr.gdir_double_click
                        color: win.textMuted; font.family: win.fontBody; font.pixelSize: 11
                        Layout.fillWidth: true; elide: Text.ElideRight
                    }
                    SoftButton {
                        visible: win.gdirSelectedCount === 1
                        label: app.tr.gdir_open_one
                        implicitHeight: 36
                        onClicked: {
                            var sel = win.gdirSelectedPaths()
                            if (sel.length === 1) app.openFromDirectory(sel[0])
                        }
                    }
                    ActionPill {
                        enabled: win.gdirSelectedCount > 0
                        opacity: enabled ? 1.0 : 0.45
                        primary: true
                        implicitHeight: 36
                        label: app.tr.gdir_add_queue + (win.gdirSelectedCount > 0 ? (" (" + win.gdirSelectedCount + ")") : "")
                        onClicked: {
                            var sel = win.gdirSelectedPaths()
                            if (sel.length > 0) {
                                app.addMultipleToQueue(sel)
                                win.gdirClearSelection()
                            }
                        }
                    }
                }
            }
        }
    }

    // ==================== SMOOTH BUILD-COMPLETE -> TRANSFER TRANSITION OVERLAY ====================
    Rectangle {
        id: buildDoneBackdrop
        visible: opacity > 0.01
        opacity: win.buildDoneOverlay ? 1.0 : 0.0
        anchors.fill: parent
        color: Qt.rgba(0, 0, 0, 0.72)
        z: 94
        Behavior on opacity { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
        MouseArea { anchors.fill: parent }

        Rectangle {
            anchors.centerIn: parent
            width: Math.min(win.width - 80, 460)
            implicitHeight: bdoCol.implicitHeight + 44
            radius: 18
            color: win.cardColor
            border.width: 1.5; border.color: win.emeraldBorder
            scale: win.buildDoneOverlay ? 1.0 : 0.94
            Behavior on scale { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }

            ColumnLayout {
                id: bdoCol
                anchors.fill: parent; anchors.margins: 22; spacing: 14

                Rectangle {
                    Layout.alignment: Qt.AlignHCenter
                    width: 58; height: 58; radius: 29
                    color: win.emeraldFill; border.width: 2; border.color: win.emerald
                    Text { anchors.centerIn: parent; text: "✓"; color: win.emerald; font.pixelSize: 28; font.weight: Font.Bold }
                }

                Text {
                    Layout.alignment: Qt.AlignHCenter; Layout.fillWidth: true
                    text: app.tr.build_done_title
                    color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 21; font.weight: Font.Bold
                    horizontalAlignment: Text.AlignHCenter
                }

                Text {
                    Layout.fillWidth: true
                    text: app.tr.tt_next_step_desc
                    color: win.textMuted; font.family: win.fontBody; font.pixelSize: 13
                    horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                }

                // Smooth animated countdown bar
                ColumnLayout {
                    Layout.fillWidth: true; spacing: 5
                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        text: app.tr.tt_opening_transfer
                        color: win.cyanBright; font.family: win.fontBody; font.pixelSize: 11; font.weight: Font.DemiBold
                    }
                    Rectangle {
                        id: bdoTrack
                        Layout.fillWidth: true; height: 6; radius: 3; color: win.trackBg; clip: true
                        Rectangle {
                            id: bdoFill
                            height: parent.height; radius: 3
                            width: 0
                            gradient: Gradient {
                                orientation: Gradient.Horizontal
                                GradientStop { position: 0.0; color: win.emerald }
                                GradientStop { position: 1.0; color: win.cyanBright }
                            }
                            NumberAnimation {
                                id: bdoBarAnim
                                target: bdoFill; property: "width"
                                from: 0; to: bdoTrack.width; duration: 2550
                                running: win.buildDoneOverlay
                                easing.type: Easing.InOutQuad
                            }
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true; spacing: 10
                    Item { Layout.fillWidth: true }
                    SoftButton {
                        label: app.tr.tt_stay_here
                        implicitHeight: 34
                        onClicked: {
                            ttTransitionTimer.stop()
                            win.buildDoneOverlay = false
                        }
                    }
                    ActionPill {
                        primary: true; implicitHeight: 34
                        label: app.tr.tt_go_now + " →"
                        onClicked: {
                            ttTransitionTimer.stop()
                            win.buildDoneOverlay = false
                            win.ttMode = ""
                            win.ttJustBuilt = true
                            win.page = "transfer"
                            app.refreshTransferTools()
                        }
                    }
                }
            }
        }
    }

    // ==================== ANDROID APK QR ZOOM LIGHTBOX ====================
    Rectangle {
        visible: win.qrZoomOpen
        anchors.fill: parent; color: Qt.rgba(0, 0, 0, 0.80); z: 97
        MouseArea { anchors.fill: parent; onClicked: win.qrZoomOpen = false }
        Rectangle {
            anchors.centerIn: parent
            width: 390; implicitHeight: qrZoomCol.implicitHeight + 36
            radius: 18; color: win.cardColor; border.width: 1.5; border.color: win.cyan
            MouseArea { anchors.fill: parent }
            ColumnLayout {
                id: qrZoomCol; anchors.fill: parent; anchors.margins: 18; spacing: 12
                RowLayout {
                    Layout.fillWidth: true
                    Text {
                        text: win.qrZoomKind === "wifi" ? app.ttAndroidWifiUrl : app.tr.tt_qr_title
                        color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 15; font.weight: Font.Bold
                        Layout.fillWidth: true; elide: Text.ElideRight
                    }
                    Rectangle {
                        width: 28; height: 28; radius: 14; color: win.softBtnBg; border.width: 1; border.color: win.borderLight
                        Text { anchors.centerIn: parent; text: "✕"; color: win.textPrimary; font.pixelSize: 11; font.weight: Font.Bold }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.qrZoomOpen = false }
                    }
                }
                Rectangle {
                    Layout.alignment: Qt.AlignHCenter
                    width: 330; height: 330; radius: 14; color: "#FFFFFF"
                    Image {
                        anchors.fill: parent; anchors.margins: 12
                        source: win.qrZoomKind === "wifi" ? app.ttAndroidWifiQrUrl : app.qrAndroidUrl
                        fillMode: Image.PreserveAspectFit
                        smooth: false; mipmap: false
                    }
                }
                Text {
                    Layout.fillWidth: true
                    text: win.qrZoomKind === "wifi" ? app.tr.tt_android_wifi_hint : app.tr.tt_qr_sub
                    color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12
                    horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                }
                ActionPill {
                    visible: win.qrZoomKind !== "wifi"
                    Layout.alignment: Qt.AlignHCenter; primary: true; implicitHeight: 34
                    label: app.tr.tt_btn_download_apk + " (v" + app.ttLatestVersion + ") ↗"
                    onClicked: Qt.openUrlExternally(app.androidApkUrl)
                }
            }
        }
    }

    // ==================== LIGHTBOX ZOOM FOR WII U PREVIEW ====================
    Rectangle {
        visible: win.zoomKind !== ""
        anchors.fill: parent; color: Qt.rgba(0, 0, 0, 0.80); z: 95
        MouseArea { anchors.fill: parent; onClicked: win.zoomKind = "" }
        Rectangle {
            readonly property bool isIcon: win.zoomKind === "icon"
            readonly property real maxW: Math.min(win.width - 120, isIcon ? 360 : 960)
            width: isIcon ? maxW : Math.min(maxW, (win.height - 140) * 16 / 9)
            height: isIcon ? width : width * 9 / 16
            anchors.centerIn: parent
            radius: isIcon ? 28 : 12
            color: win.cardColor; border.width: 2; border.color: win.cyan; clip: true
            StartupPreview_qt5 {
                anchors.fill: parent
                kind: win.zoomKind || "tv"
                enlarged: true
            }
        }
    }

    // ==================== REPORT MODAL (GOOGLE SHEETS) ====================
    Rectangle {
        id: reportModal
        visible: app.reportOpen
        anchors.fill: parent; color: Qt.rgba(0, 0, 0, 0.72); z: 98
        property int selectedCatIdx: 1
        readonly property var catList: [
            app.tr.rep_cat_build || "Build failed",
            app.tr.rep_cat_crash || "Wii U Crash",
            app.tr.rep_cat_gfx   || "Graphics bug",
            app.tr.rep_cat_ok    || "Works great",
            app.tr.rep_cat_sug   || "Suggestion"
        ]
        property bool includeLog: true
        onVisibleChanged: {
            if (visible) {
                repGameField.text = ""
                repRegionField.text = ""
                repDescField.text = ""
                repContactField.text = ""
                reportModal.includeLog = true
                reportModal.selectedCatIdx = 1
            }
        }
        MouseArea { anchors.fill: parent; onClicked: app.closeReportModal() }
        Rectangle {
            anchors.centerIn: parent
            width: Math.min(win.width - 60, 560)
            implicitHeight: repCol.implicitHeight + 40
            radius: 16; color: win.cardColor; border.width: 1.5; border.color: win.cyan
            MouseArea { anchors.fill: parent } // swallow backdrop clicks
            ColumnLayout {
                id: repCol
                anchors.fill: parent; anchors.margins: 20; spacing: 11

                RowLayout {
                    Layout.fillWidth: true
                    Text {
                        text: app.tr.rep_title || "Submit Game / Bug Report"
                        color: win.textPrimary; font.family: win.fontHeading; font.pixelSize: 17; font.weight: Font.Bold
                    }
                    Item { Layout.fillWidth: true }
                    SoftButton { label: "✕"; onClicked: app.closeReportModal() }
                }

                Text {
                    Layout.fillWidth: true; wrapMode: Text.WordWrap
                    text: app.tr.rep_subtitle || ""
                    color: win.textMuted; font.family: win.fontBody; font.pixelSize: 12
                }

                // Game Title (manual entry ONLY, never auto-filled)
                Text {
                    text: app.tr.rep_game_lbl || "Game title *"
                    color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold
                }
                TextField {
                    id: repGameField
                    Layout.fillWidth: true; implicitHeight: 36
                    placeholderText: app.tr.rep_game_ph || "e.g. Asphalt 3D, Star Fox 64 3D, Mario Kart 7..."
                    color: win.textPrimary; placeholderTextColor: win.textDim
                    font.family: win.fontBody; font.pixelSize: 13
                    background: Rectangle { radius: 8; color: win.inputBg; border.width: 1; border.color: repGameField.activeFocus ? win.cyan : win.borderLight }
                }

                // Region / Format + Contact row
                RowLayout {
                    Layout.fillWidth: true; spacing: 10
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 4
                        Text { text: app.tr.rep_region_lbl || "Region / Format (optional)"; color: win.textMuted; font.pixelSize: 11 }
                        TextField {
                            id: repRegionField
                            Layout.fillWidth: true; implicitHeight: 34
                            placeholderText: "USA · .3ds / .cia"
                            color: win.textPrimary; placeholderTextColor: win.textDim; font.pixelSize: 12
                            background: Rectangle { radius: 8; color: win.inputBg; border.width: 1; border.color: repRegionField.activeFocus ? win.cyan : win.borderLight }
                        }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 4
                        Text { text: app.tr.rep_contact_lbl || "Contact / Handle (optional)"; color: win.textMuted; font.pixelSize: 11 }
                        TextField {
                            id: repContactField
                            Layout.fillWidth: true; implicitHeight: 34
                            placeholderText: app.tr.rep_contact_ph || "Discord / Email"
                            color: win.textPrimary; placeholderTextColor: win.textDim; font.pixelSize: 12
                            background: Rectangle { radius: 8; color: win.inputBg; border.width: 1; border.color: repContactField.activeFocus ? win.cyan : win.borderLight }
                        }
                    }
                }

                // Category selector pills
                Text {
                    text: app.tr.rep_type_lbl || "Report type"
                    color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold
                }
                Flow {
                    Layout.fillWidth: true; spacing: 6
                    Repeater {
                        model: reportModal.catList
                        delegate: Rectangle {
                            readonly property bool active: reportModal.selectedCatIdx === index
                            implicitHeight: 28; implicitWidth: catLbl.implicitWidth + 20; radius: 14
                            color: active ? (win.isDark ? "#0088B0" : win.cyan) : win.inputBg
                            border.width: 1; border.color: active ? win.cyanBright : win.borderLight
                            Text {
                                id: catLbl; anchors.centerIn: parent; text: modelData
                                color: active ? (win.isDark ? "#FFFFFF" : "#061220") : (win.isDark ? "#FFFFFF" : win.textPrimary)
                                font.family: win.fontBody; font.pixelSize: 11; font.weight: active ? Font.Bold : Font.Medium
                            }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: reportModal.selectedCatIdx = index }
                        }
                    }
                }

                // Description
                Text {
                    text: app.tr.rep_desc_lbl || "Description *"
                    color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold
                }
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: 92; radius: 8
                    color: win.inputBg; border.width: 1; border.color: repDescField.activeFocus ? win.cyan : win.borderLight
                    ScrollView {
                        anchors.fill: parent; anchors.margins: 6; clip: true
                        TextArea {
                            id: repDescField
                            wrapMode: TextArea.Wrap
                            placeholderText: app.tr.rep_desc_ph || ""
                            color: win.textPrimary; placeholderTextColor: win.textDim
                            font.family: win.fontBody; font.pixelSize: 12
                            background: null
                        }
                    }
                }

                // Include sanitized build log toggle
                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    Rectangle {
                        width: 18; height: 18; radius: 5
                        color: reportModal.includeLog ? win.cyan : win.inputBg
                        border.width: 1.5; border.color: reportModal.includeLog ? win.cyanBright : win.borderLight
                        Text { anchors.centerIn: parent; text: reportModal.includeLog ? "✓" : ""; color: win.isDark ? "#FFFFFF" : "#061220"; font.pixelSize: 12; font.weight: Font.Bold }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: reportModal.includeLog = !reportModal.includeLog }
                    }
                    Text {
                        Layout.fillWidth: true; wrapMode: Text.WordWrap
                        text: app.tr.rep_attach_log || ""
                        color: win.textMuted; font.pixelSize: 11
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: reportModal.includeLog = !reportModal.includeLog }
                    }
                }

                // Live status message
                Text {
                    visible: app.reportStatus !== ""
                    Layout.fillWidth: true; wrapMode: Text.WordWrap
                    text: app.reportStatus
                    color: app.reportOk ? "#34D399" : win.redBright
                    font.family: win.fontBody; font.pixelSize: 12; font.weight: Font.DemiBold
                }

                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    Item { Layout.fillWidth: true }
                    SoftButton { label: app.tr.rep_cancel || "Cancel"; enabledBtn: !app.reportBusy; onClicked: app.closeReportModal() }
                    Rectangle {
                        id: sendRepBtn
                        implicitHeight: 36; implicitWidth: sendRepTxt.implicitWidth + 28; radius: 10
                        opacity: !app.reportBusy ? 1.0 : 0.45
                        color: win.isDark ? (sendRepMa.containsMouse ? "#00A3D4" : "#0088B0") : (sendRepMa.containsMouse ? "#22D3FF" : win.cyan)
                        Text {
                            id: sendRepTxt; anchors.centerIn: parent
                            text: app.reportBusy ? (app.tr.rep_sending || "Sending...") : (app.tr.rep_send || "Send report")
                            color: win.isDark ? "#FFFFFF" : "#07131A"
                            font.family: win.fontBody; font.pixelSize: 14; font.weight: Font.Bold
                        }
                        MouseArea {
                            id: sendRepMa; anchors.fill: parent; hoverEnabled: true; enabled: !app.reportBusy; cursorShape: Qt.PointingHandCursor
                            onClicked: app.submitReport(repGameField.text, repRegionField.text, reportModal.catList[reportModal.selectedCatIdx] || "", repDescField.text, repContactField.text, reportModal.includeLog)
                        }
                    }
                }
            }
        }
    }

    // ==================== GAMEBANANA MOD BROWSER MODAL ====================
    Rectangle {
        id: gbModal
        visible: app.gbOpen
        anchors.fill: parent; color: Qt.rgba(0, 0, 0, 0.72); z: 97
        MouseArea { anchors.fill: parent; onClicked: app.closeGameBanana() }
        Rectangle {
            anchors.centerIn: parent
            width: Math.min(win.width - 60, 680)
            height: Math.min(win.height - 60, 560)
            radius: 16; color: win.cardColor; border.width: 1.5; border.color: win.cyan
            MouseArea { anchors.fill: parent }
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 18; spacing: 12
                RowLayout {
                    Layout.fillWidth: true
                    Text {
                        text: (app.tr.gb_title || "GameBanana Mods") + (app.gameName ? "  ·  " + app.gameName : "")
                        color: win.textPrimary; font.family: win.fontDisplay; font.pixelSize: 17; font.weight: Font.Bold
                        elide: Text.ElideRight; Layout.fillWidth: true
                    }
                    SoftButton { label: app.tr.btn_close || "Cerrar"; implicitHeight: 30; enabledBtn: !app.gbBusy; onClicked: app.closeGameBanana() }
                }
                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    TextField {
                        id: gbSearchField
                        Layout.fillWidth: true; implicitHeight: 36
                        placeholderText: app.tr.gb_search_ph || "Buscar mods o texture packs..."
                        color: win.textPrimary; placeholderTextColor: win.textMuted
                        font.family: win.fontBody; font.pixelSize: 13
                        background: Rectangle { radius: 8; color: win.inputBg; border.width: 1; border.color: win.borderLight }
                        onAccepted: app.searchGameBanana(gbSearchField.text, false)
                    }
                    ActionPill {
                        implicitHeight: 36; primary: true
                        label: app.tr.gb_search_btn || "Buscar"
                        onClicked: app.searchGameBanana(gbSearchField.text, false)
                    }
                }
                Text {
                    visible: app.gbStatus !== ""
                    text: app.gbStatus
                    color: app.gbBusy ? win.cyanBright : win.textMuted
                    font.family: win.fontBody; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true
                }
                ListView {
                    Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 8
                    model: app.gbItems
                    delegate: Rectangle {
                        width: ListView.view.width; height: 74; radius: 10
                        color: win.inputBg; border.width: 1; border.color: win.borderLight
                        RowLayout {
                            anchors.fill: parent; anchors.margins: 8; spacing: 10
                            Rectangle {
                                width: 84; height: 56; radius: 6; color: win.cardColor; clip: true
                                Image {
                                    anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true
                                    source: modelData.pictureUrl || ""
                                }
                            }
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 2
                                Text {
                                    text: modelData.name || ""
                                    color: win.textPrimary; font.family: win.fontBody; font.pixelSize: 13; font.weight: Font.Bold
                                    elide: Text.ElideRight; Layout.fillWidth: true
                                }
                                Text {
                                    text: (modelData.by ? modelData.by : "") + (modelData.kind ? "  ·  " + modelData.kind : "")
                                    color: win.textMuted; font.family: win.fontBody; font.pixelSize: 11
                                    elide: Text.ElideRight; Layout.fillWidth: true
                                }
                            }
                            ActionPill {
                                implicitHeight: 32; primary: true
                                label: app.tr.gb_download || "Descargar"
                                onClicked: app.downloadGameBananaMod(modelData.id)
                            }
                        }
                    }
                }
                RowLayout {
                    visible: app.gbMore && !app.gbBusy
                    Layout.fillWidth: true
                    Item { Layout.fillWidth: true }
                    SoftButton { label: app.tr.gb_load_more || "Cargar más"; implicitHeight: 32; onClicked: app.searchGameBanana(gbSearchField.text, true) }
                    Item { Layout.fillWidth: true }
                }
            }
        }
    }

    // ==================== IN-APP MODAL DIALOG ====================
    Rectangle {
        visible: app.dialog !== null && app.dialog !== undefined
        anchors.fill: parent; color: Qt.rgba(0, 0, 0, 0.7); z: 99
        Rectangle {
            anchors.centerIn: parent
            width: Math.min(win.width - 60, 480)
            implicitHeight: dc.implicitHeight + 36; radius: 14
            color: win.cardColor; border.width: 1.5
            border.color: (app.dialog && app.dialog.tone === "error") ? win.redBright : win.cyan
            ColumnLayout {
                id: dc; anchors.fill: parent; anchors.margins: 18; spacing: 12
                Text { text: app.dialog ? (app.dialog.title || "") : ""; color: win.textPrimary; font.pixelSize: 16; font.weight: Font.Bold; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { text: app.dialog ? (app.dialog.message || "") : ""; color: win.textMuted; font.pixelSize: 13; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    Item { Layout.fillWidth: true }
                    SoftButton { visible: app.dialog && app.dialog.no && app.dialog.no !== ""; label: app.dialog ? (app.dialog.no || "No") : "No"; onClicked: app.answer(false) }
                    ActionPill { label: app.dialog ? (app.dialog.yes || "OK") : "OK"; primary: true; onClicked: app.answer(true) }
                }
            }
        }
    }
}
