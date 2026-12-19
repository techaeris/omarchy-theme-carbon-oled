// CarbonOLED — Asymmetric Low-Luminance Corner HUD Lockscreen
// Built for Omarchy Lockscreen Explorer (io.github.sirjul1337.lock-explorer).
// Engineered specifically to minimize static lit OLED pixels: pure #000000
// pixel-off canvas with a compact, low-luminance bottom-left corner readout,
// hairline amber/teal spine, and quiet passcode field.
// Edit here or with:
//   omarchy-shell lock editDesign my-carbonminimal
import QtQuick
import Quickshell
import qs.Commons
import "../plugins/io.github.sirjul1337.lock-explorer/designs"

DesignBase {
  id: lock
  inputItem: field.input
  chromeRadius: 6

  readonly property int marginX: Math.round(Math.max(52, width * 0.055))
  readonly property int marginY: Math.round(Math.max(48, height * 0.062))
  readonly property int hudWidth: Math.min(392, Math.round(width * 0.28))

  // CarbonOLED Ultra-Low-Luminance Palette
  readonly property color oledBlack: "#000000"
  readonly property color obsidianVoid: "#050507"
  readonly property color matteCarbon: "#16181d"
  readonly property color borderGraphite: "#2a2d34"
  readonly property color carbonAsh: "#646b78"
  readonly property color softOffWhite: "#c8cdd6"
  readonly property color starlight: "#d8dce4"
  readonly property color warmAmber: "#d49a4a"
  readonly property color oledTeal: "#5fa3a8"
  readonly property color mutedRust: "#c46d60"
  readonly property color brightRust: "#d9867a"

  readonly property string displayFont: {
    var fams = Qt.fontFamilies()
    var preferred = ["Commissioner", "Adwaita Sans", "Noto Sans", "Liberation Sans"]
    for (var i = 0; i < preferred.length; i++) {
      if (fams.indexOf(preferred[i]) !== -1) return preferred[i]
    }
    return "sans-serif"
  }

  readonly property string monoFont: {
    var fams = Qt.fontFamilies()
    var preferred = ["JetBrainsMono Nerd Font", "Adwaita Mono", "Liberation Mono", "DejaVu Sans Mono"]
    for (var i = 0; i < preferred.length; i++) {
      if (fams.indexOf(preferred[i]) !== -1) return preferred[i]
    }
    return "monospace"
  }

  property bool useImperial: true

  function parseWeatherUnit(jsonText) {
    try {
      var cfg = JSON.parse(jsonText)
      if (cfg && Array.isArray(cfg.plugins)) {
        for (var i = 0; i < cfg.plugins.length; i++) {
          var p = cfg.plugins[i]
          if (p && p.id === "io.github.sirjul1337.lock-explorer" && typeof p.weatherUnit === "string") {
            var pu = p.weatherUnit.toLowerCase()
            if (pu === "metric" || pu === "c") return false
            if (pu === "imperial" || pu === "f") return true
          }
        }
      }
      var layout = cfg && cfg.bar && cfg.bar.layout
      if (layout && typeof layout === "object") {
        var zones = Object.keys(layout)
        for (var z = 0; z < zones.length; z++) {
          var list = layout[zones[z]]
          if (!Array.isArray(list)) continue
          for (var j = 0; j < list.length; j++) {
            var entry = list[j]
            if (entry && entry.id === "omarchy.weather" && typeof entry.unit === "string") {
              var u = entry.unit.toLowerCase()
              if (u === "metric") return false
              if (u === "imperial") return true
            }
          }
        }
      }
    } catch (e) {}
    return true
  }

  CappedFile {
    path: Quickshell.env("HOME") + "/.config/omarchy/shell.json"
    maxBytes: 65536
    onLoaded: lock.useImperial = lock.parseWeatherUnit(text())
  }

  LiveWeather {
    id: weather
    lock: lock
  }

  readonly property string weatherTemp: weather.current
    ? (lock.useImperial ? weather.current.temp_F + "°F" : weather.current.temp_C + "°C")
    : ""
  readonly property string weatherDisplay: weatherTemp.length > 0
    ? (weather.condition.length > 0 ? weatherTemp + "  •  " + weather.condition.toUpperCase() : weatherTemp)
    : ""

  readonly property bool activeInput: lock.authenticatingPassword || lock.passwordText.length > 0

  // 1. Pure True-Black (#000000) OLED Canvas (>95% pixel-off)
  Rectangle {
    anchors.fill: parent
    color: lock.oledBlack
  }

  MouseArea {
    anchors.fill: parent
    hoverEnabled: true
    onClicked: { lock.wakeRequested(); lock.forcePasswordFocus() }
    onPositionChanged: lock.wakeRequested()
  }

  // 2. Whisper-Thin Bottom-Left Corner HUD (Zero Heavy Card Fills)
  Item {
    id: cornerHud
    anchors.left: parent.left
    anchors.bottom: parent.bottom
    anchors.leftMargin: lock.marginX
    anchors.bottomMargin: lock.marginY
    width: lock.hudWidth
    height: hudCol.implicitHeight + 24

    // Vertical 2px Amber -> Graphite -> Teal hairline spine
    Column {
      anchors.left: parent.left
      anchors.top: parent.top
      anchors.bottom: parent.bottom
      width: 2
      spacing: 4

      Rectangle { width: 2; height: parent.height * 0.42; color: lock.warmAmber; opacity: 0.74 }
      Rectangle { width: 2; height: parent.height * 0.16; color: lock.borderGraphite }
      Rectangle { width: 2; height: parent.height * 0.36; color: lock.oledTeal; opacity: 0.68 }
    }

    Column {
      id: hudCol
      anchors.left: parent.left
      anchors.right: parent.right
      anchors.verticalCenter: parent.verticalCenter
      anchors.leftMargin: 22
      spacing: 10

      // Minimal OLED status tag
      Row {
        visible: !lock.hideTime
        spacing: 8

        Rectangle {
          width: 6; height: 6; radius: 3
          anchors.verticalCenter: parent.verticalCenter
          color: lock.failedAttempts > 0 ? lock.mutedRust : lock.oledTeal
          opacity: 0.80
        }

        Text {
          text: lock.fingerprintConfigured
            ? lock.fingerprintHint(lock.tr("BIOMETRIC READY")).toUpperCase()
            : "CARBONOLED  //  LOW-LUMINANCE HUD"
          textFormat: Text.PlainText
          color: lock.carbonAsh
          font.family: lock.monoFont
          font.pixelSize: Math.round(Style.font.baseSize * 0.72)
          font.weight: Font.Medium
          font.letterSpacing: 2.2
        }
      }

      // Restrained soft off-white corner clock
      Text {
        visible: !lock.hideTime
        width: parent.width
        text: lock.clock("HH:mm")
        textFormat: Text.PlainText
        color: lock.softOffWhite
        font.family: lock.displayFont
        font.pixelSize: Math.round(Style.font.baseSize * 5.0)
        font.weight: Font.Light
        font.letterSpacing: 3
        minimumPixelSize: 28
        fontSizeMode: Text.HorizontalFit
        lineHeight: 0.94
      }

      // Compact date + weather metadata
      Column {
        visible: !lock.hideTime
        spacing: 2

        Text {
          text: (lock.date("ddd") + "  •  " + lock.date("d MMM yyyy")).toUpperCase()
          textFormat: Text.PlainText
          color: lock.carbonAsh
          font.family: lock.monoFont
          font.pixelSize: Math.round(Style.font.baseSize * 0.82)
          font.weight: Font.Normal
          font.letterSpacing: 2.0
        }

        Text {
          visible: lock.weatherDisplay.length > 0
          text: lock.weatherDisplay
          textFormat: Text.PlainText
          color: lock.oledTeal
          opacity: 0.85
          font.family: lock.monoFont
          font.pixelSize: Math.round(Style.font.baseSize * 0.76)
          font.weight: Font.Normal
          font.letterSpacing: 1.6
        }
      }

      // Low-glare obsidian passcode field
      PasswordField {
        id: field
        lock: lock
        width: parent.width
        height: 42
        radius: 5
        outlineThickness: 1
        showLockGlyph: true
        shakeOnFail: true
        textAlignment: TextInput.AlignLeft
        placeholder: lock.tr("PASSCODE")
        color: lock.obsidianVoid
        textColor: lock.starlight
        mutedColor: lock.carbonAsh
        accentColor: lock.warmAmber
        errorColor: lock.brightRust
        outlineColor: lock.activeInput ? lock.warmAmber : lock.borderGraphite
        outlineErrorColor: lock.mutedRust
      }

      Binding {
        target: field.input
        property: "color"
        value: field.revealed ? lock.starlight : lock.softOffWhite
      }

      // Quiet footer telemetry
      Text {
        opacity: lock.snapshotMode ? 0 : 0.75
        text: lock.failedAttempts > 0
          ? lock.tr(lock.failedAttempts === 1 ? "1 FAILED ATTEMPT" : "%1 FAILED ATTEMPTS").arg(lock.failedAttempts)
          : (lock.userName.toUpperCase() + "  •  PIXEL-OFF STANDBY")
        textFormat: Text.PlainText
        color: lock.failedAttempts > 0 ? lock.brightRust : lock.carbonAsh
        font.family: lock.monoFont
        font.pixelSize: Math.round(Style.font.baseSize * 0.72)
        font.weight: Font.Normal
        font.letterSpacing: 1.8
      }
    }
  }
}
