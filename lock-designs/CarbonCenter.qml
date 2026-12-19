// CarbonOLED — Minimal Centered OLED Ring Lockscreen
// Built for Omarchy Lockscreen Explorer (io.github.sirjul1337.lock-explorer).
// Pure #000000 OLED pixel-off backdrop with a minimal centered soft off-white
// (#c8cdd6 / #d8dce4) clock framed by whisper-thin Warm Amber (#d49a4a) and
// Muted OLED Teal (#5fa3a8) aperture ring arcs.
// Edit here or with:
//   omarchy-shell lock editDesign my-carboncenter
import QtQuick
import QtQuick.Effects
import Quickshell
import qs.Commons
import "../plugins/io.github.sirjul1337.lock-explorer/designs"

DesignBase {
  id: lock
  inputItem: field.input
  chromeRadius: 8

  // CarbonOLED Low-Halation Palette
  readonly property color oledBlack: "#000000"
  readonly property color obsidianVoid: "#050507"
  readonly property color matteCarbon: "#16181d"
  readonly property color selGraphite: "#232730"
  readonly property color borderGraphite: "#2a2d34"
  readonly property color carbonAsh: "#646b78"
  readonly property color softOffWhite: "#c8cdd6"
  readonly property color starlight: "#d8dce4"
  readonly property color warmAmber: "#d49a4a"
  readonly property color brightAmber: "#e3b26a"
  readonly property color oledTeal: "#5fa3a8"
  readonly property color brightTeal: "#7cbdc2"
  readonly property color softSage: "#6a9978"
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

  // 1. Pure #000000 True OLED Pixel-Off Backdrop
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

  // 2. Centered Minimal OLED Aperture Ring + Soft Off-White Clock
  Item {
    id: ringCluster
    visible: !lock.hideTime
    anchors.horizontalCenter: parent.horizontalCenter
    anchors.bottom: authStack.top
    anchors.bottomMargin: Math.round(Math.max(32, Math.min(64, lock.height * 0.048)))
    width: Math.max(clockCol.implicitWidth + 210, 520)
    height: Math.max(clockCol.implicitHeight + 170, 440)

    Canvas {
      id: apertureRingCanvas
      anchors.fill: parent
      onPaint: {
        var ctx = getContext("2d")
        ctx.clearRect(0, 0, width, height)
        var cx = width / 2
        var cy = height / 2
        var rOuter = Math.min(width, height) * 0.48
        var rInner = rOuter - 14

        // Subtle matte graphite base ring (very low OLED luminance)
        ctx.strokeStyle = "rgba(42, 45, 52, 0.55)"
        ctx.lineWidth = 1.1
        ctx.beginPath()
        ctx.arc(cx, cy, rOuter, 0, Math.PI * 2)
        ctx.stroke()

        // Inner dashed calibration ring
        ctx.save()
        ctx.strokeStyle = "rgba(22, 24, 29, 0.90)"
        ctx.setLineDash([4, 8])
        ctx.lineWidth = 1.0
        ctx.beginPath()
        ctx.arc(cx, cy, rInner, 0, Math.PI * 2)
        ctx.stroke()
        ctx.restore()

        // Thin Warm Amber upper-left arc
        ctx.strokeStyle = "rgba(212, 154, 74, 0.78)"
        ctx.lineWidth = 1.8
        ctx.beginPath()
        ctx.arc(cx, cy, rOuter, Math.PI * 1.08, Math.PI * 1.68)
        ctx.stroke()

        // Thin Muted Teal lower-right arc
        ctx.strokeStyle = "rgba(95, 163, 168, 0.72)"
        ctx.lineWidth = 1.8
        ctx.beginPath()
        ctx.arc(cx, cy, rOuter, Math.PI * 0.08, Math.PI * 0.68)
        ctx.stroke()

        // 4 cardinal hairline alignment ticks
        var ticks = [0, Math.PI * 0.5, Math.PI, Math.PI * 1.5]
        for (var i = 0; i < ticks.length; i++) {
          var a = ticks[i]
          ctx.strokeStyle = (i === 0 || i === 2) ? "rgba(212, 154, 74, 0.62)" : "rgba(95, 163, 168, 0.58)"
          ctx.lineWidth = 1.4
          ctx.beginPath()
          ctx.moveTo(cx + (rOuter - 6) * Math.cos(a), cy + (rOuter - 6) * Math.sin(a))
          ctx.lineTo(cx + (rOuter + 10) * Math.cos(a), cy + (rOuter + 10) * Math.sin(a))
          ctx.stroke()
        }
      }
      onWidthChanged: requestPaint()
      onHeightChanged: requestPaint()
    }

    Column {
      id: clockCol
      anchors.centerIn: parent
      spacing: 10

      // Restrained eyebrow
      Text {
        anchors.horizontalCenter: parent.horizontalCenter
        text: "CARBON  •  OLED"
        textFormat: Text.PlainText
        color: lock.carbonAsh
        font.family: lock.monoFont
        font.pixelSize: Math.round(Style.font.baseSize * 0.74)
        font.weight: Font.Medium
        font.letterSpacing: 4.0
      }

      // Soft Off-White Clock (zero pure-white halation)
      Row {
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 6

        Text {
          text: lock.clock("HH")
          textFormat: Text.PlainText
          color: lock.starlight
          font.family: lock.displayFont
          font.pixelSize: Math.round(Style.font.baseSize * 7.6)
          font.weight: Font.Light
          font.letterSpacing: 4
        }

        Text {
          text: ":"
          textFormat: Text.PlainText
          color: lock.warmAmber
          font.family: lock.displayFont
          font.pixelSize: Math.round(Style.font.baseSize * 6.4)
          font.weight: Font.Light
          anchors.verticalCenter: parent.verticalCenter
          anchors.verticalCenterOffset: -6
        }

        Text {
          text: lock.clock("mm")
          textFormat: Text.PlainText
          color: lock.softOffWhite
          font.family: lock.displayFont
          font.pixelSize: Math.round(Style.font.baseSize * 7.6)
          font.weight: Font.Light
          font.letterSpacing: 4
        }
      }

      // Minimal Amber -> Graphite -> Teal hairline divider
      Row {
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 6

        Rectangle { width: 54; height: 2; radius: 1; color: lock.warmAmber; opacity: 0.78 }
        Rectangle { width: 24; height: 2; radius: 1; color: lock.borderGraphite }
        Rectangle { width: 54; height: 2; radius: 1; color: lock.oledTeal; opacity: 0.74 }
      }

      // Date readout
      Text {
        anchors.horizontalCenter: parent.horizontalCenter
        topPadding: 4
        text: (lock.date("dddd") + "  •  " + lock.date("MMM d, yyyy")).toUpperCase()
        textFormat: Text.PlainText
        color: lock.softOffWhite
        font.family: lock.monoFont
        font.pixelSize: Math.round(Style.font.baseSize * 0.86)
        font.weight: Font.Normal
        font.letterSpacing: 2.6
      }

      // Live weather readout
      Text {
        visible: lock.weatherDisplay.length > 0
        anchors.horizontalCenter: parent.horizontalCenter
        text: lock.weatherDisplay
        textFormat: Text.PlainText
        color: lock.oledTeal
        font.family: lock.monoFont
        font.pixelSize: Math.round(Style.font.baseSize * 0.80)
        font.weight: Font.Normal
        font.letterSpacing: 2.0
      }
    }
  }

  // 3. Minimal Centered Passcode Field & Quiet OLED Status
  Column {
    id: authStack
    anchors.horizontalCenter: parent.horizontalCenter
    anchors.verticalCenter: parent.verticalCenter
    anchors.verticalCenterOffset: Math.round(lock.height * 0.21)
    spacing: 14

    PasswordField {
      id: field
      lock: lock
      anchors.horizontalCenter: parent.horizontalCenter
      width: 356
      height: 46
      radius: 6
      outlineThickness: 1
      showLockGlyph: false
      shakeOnFail: true
      textAlignment: TextInput.AlignHCenter
      placeholder: lock.tr("AUTHENTICATE")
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

    Text {
      anchors.horizontalCenter: parent.horizontalCenter
      opacity: lock.snapshotMode ? 0 : 0.86
      text: lock.failedAttempts > 0
        ? lock.tr(lock.failedAttempts === 1 ? "1 FAILED ATTEMPT" : "%1 FAILED ATTEMPTS").arg(lock.failedAttempts)
        : (lock.userName.toUpperCase() + "  //  OLED STANDBY")
      textFormat: Text.PlainText
      color: lock.failedAttempts > 0 ? lock.brightRust : lock.carbonAsh
      font.family: lock.monoFont
      font.pixelSize: Math.round(Style.font.baseSize * 0.76)
      font.weight: Font.Normal
      font.letterSpacing: 2.4
    }
  }
}
