# Qt 6 / PySide6 UI: research notes

Target: Qt 6.12 LTS, PySide6 6.12.0, Linux, applied to openpi's QWidgets UI. Captured
2026-11-30.

**Short version.** Keep Widgets. Qt 6.12 calls style sheets "a tool for prototyping… not for the
production look of an application"; production is a `QStyle` subclass ([sa][sa]). A token-driven
QSS layer plus a small `QProxyStyle` is the cheapest route to polish; a QML rewrite costs 4–6
weeks and risks selection, IME and long-transcript rendering.

## 1. QSS: reach, limits, cost

- CSS2 selectors plus sub-controls and pseudo-states; specificity is a-b-c, type selectors tie, so
  the later rule wins (`QPushButton` does not beat `QAbstractButton`). No `!important`, no
  inheritance by default ([syntax][qss]).
- No `box-shadow`, `transition` or flex/grid; it has `outline`, `border-radius`, `qproperty-*`,
  `widget-animation-duration` ([reference][qssref]).
- **Every** `setStyleSheet()` repolishes all affected widgets and recomputes fonts, palettes,
  geometry and hints; it "can visibly flicker. Don't build theme switching on style sheets"
  ([sa][sa]).
- Partial rules lose native drawing (`QPushButton { background: red }` needs `border: none`);
  styling one sub-control forces the rest (combo popup: `QComboBox QAbstractItemView`); dynamic
  properties need `unpolish`/`polish`, and a `QWidget` subclass needs `PE_Widget` in `paintEvent`
  ([qssx][qssx], [combo][combo], [qss][qss], [qssref][qssref]).
- Past that: `QProxyStyle` overrides one metric/hint, `QCommonStyle` is a full custom look
  ([sa][sa], [qps][qps]). qBittorrent re-sets the style after an OS scheme change to refresh
  styled controls ([qbt][qbt]).

## 2. Widgets vs Qt Quick

Quick is GPU scene-graph with first-class fluid animation; Widgets "render in software" and
animation is "limited… not designed for fluid UI animation". Widgets have mature desktop controls
and complete rich text; Quick needs C++ for some rich text. Same page: "For new applications, we
recommend Qt Quick" — a default, not a migration argument ([ui][ui]).

- Python: `QQmlApplicationEngine.loadFromModule()`, `QQuickStyle`, `Property`/`Signal`/`Slot`,
  `QAbstractListModel` as a `ListView` model ([pyside][pyside]).
- A chat fits `ListView` + delegates, but its hard parts are QML's weak parts: selection across
  delegates, IME/preedit, very long rich text, screen-reader traversal.
- openpi: ~1.8k UI lines plus transcript behaviour ⇒ 4–6 weeks to parity; `QQuickWidget` hybrid is
  possible but theme/font/DPI/focus bridging is not worth it.

## 3. Qt Quick Controls styles

- Basic is "simple and light-weight… maximum performance", minimal primitives, few animations, and
  the fallback for every style ([basic][basic]). Also: Fusion, Material, Universal, Imagine,
  macOS/iOS/Windows (OS-only), FluentWinUI3, and `QtQuick.Controls.Native` (6.12)
  ([styles][qcs], [new612][new612]).
- **Basic is the right base** for a custom design: least opinionated, and the template others fall
  back to.
- StyleKit (Labs, 6.12) is one QML `Style` with hierarchical properties, themes, state styles and
  transitions, consumed by Quick **and** `QStyleKitStyle` (a `QCommonStyle`) for Widgets
  ([sk][sk], [sa][sa]). Verified: PySide6 6.12 ships `QtLabsStyleKit`; a 40-line `Plain.qml`
  styled a `QPushButton` (6 px radius, 40 px) offscreen, themes `System/Light/Dark`. Labs: "API
  may change between Qt releases" ([sa][sa]).

## 4. Responsive layout

- Widgets: `sizeHint` + `QSizePolicy` + stretch factors; set `minimumWidth` so the chat survives
  ~360 px. `QSplitter.setStretchFactor()` decides who absorbs resize, `setCollapsible()` lets the
  sidebar vanish, `saveState()` persists it ([split][split]).
  `QScrollArea.setWidgetResizable(True)` is required for a reflowing transcript ([scroll][scroll]).
- Narrow plan: hide the sidebar (already `Ctrl+B`), flip header/composer `QBoxLayout` direction in
  `resizeEvent`, wrap chips with a `FlowLayout`; never let a fixed-width picker set the window
  minimum.
- QML: `RowLayout`/`ColumnLayout` + `Layout.fillWidth`, anchors for edges, `State { when: width <
  720 }`; no media queries ([states][states]).

## 5. Typography

- `setPointSize()` is device-independent; `setPixelSize()` "makes the font device dependent"
  ([font][font]). QSS: `em`/`ex` for padding, `pt` for fonts; "A px value scales with the display
  but not with the user's font" ([sa][sa]).
- openpi bug: `QWidget { font-size: 13px }` overrides the app font, so `apply_zoom()` moves text
  but not QSS-sized text/padding. Sheets override `setFont()` by design ([sa][sa]).
- `QFont.setFamilies([...])` for fallback, check with `QFontInfo`; variable fonts via
  `setVariableAxis(QFont.Tag("wght"), 550)` since 6.7 ([font][font]).
- Scale 11/12/13/15/18/22 pt, weights 400/500/600, line-height 1.45, mono for code. Zoom
  multiplies font size **and** spacing/radius tokens, sheet rebuilt once.

## 6. HiDPI

- Qt 6 scales automatically; coordinates are device-independent, `devicePixelRatio` maps to
  physical pixels. Fractional factors pass through
  (`QT_SCALE_FACTOR_ROUNDING_POLICY=PassThrough`); integers or 25 % steps look best. Wayland is
  integer-only; X11 uses `Xft.dpi`. Test `QT_SCALE_FACTOR=1.5` and `2` ([hidpi][hidpi]). Vectors
  render at target DPR; only pixmaps need `@2x` ([icon][icon]).

## 7. Colour and theming

- `QPalette` roles drive Qt's own drawing, including `Accent` (6.6, defaults to `Highlight`)
  ([pal][pal]). Don't mix with sheets: "Do not use this function in conjunction with Qt Style
  Sheets" ([qw][qw]). Palette for native menus/dialogs/tooltips, QSS for the rest.
- OS scheme: `styleHints().colorScheme()` (6.5) + `colorSchemeChanged`; `setColorScheme()` and
  `unsetColorScheme()` override/restore ([sh][sh]). Qt updates default palette entries, not
  explicit ones; custom `paintEvent` widgets watch `ApplicationPaletteChange` ([sh][sh]).
- `QPalette.Accent` is the only portable accent hook. Theme switch: tokens → palette → one sheet
  (or StyleKit theme) → repaint.

## 8. Motion

- `QPropertyAnimation` on any property with a setter; `QVariantAnimation` for values; parallel/
  sequential groups ([qpa][qpa]). `QEasingCurve.fromCubicBezier()` is new in 6.12; reuse two
  curves and durations (e.g. `OutCubic` 150/200 ms) ([new612][new612]).
- Reduced motion: `styleHints().accessibility().motionPreference()` (6.12) and
  `contrastPreference()` (6.10) ([ahints][ahints]); set `widget-animation-duration: 0` and skip
  custom animations. Never animate `maximumHeight` inside a scrolling transcript.

## 9. Icons

- `QIcon` modes Normal/Disabled/Active/Selected; vectors render at target DPR ([icon][icon]). QML
  controls expose `icon.color` ([qicons][qicons]); Widgets have none — pre-render per theme, paint
  with `CompositionMode_SourceIn`, or write a `QIconEngine`; cache `(name, colour, dpr)`.
- Theme icons: `QIcon.fromTheme()` + `setThemeName()`, `32x32@2` with `Scale=2` ([icon][icon]).
- Icon fonts render cheaply at any size but antialias poorly at fractional DPR; SVG is safer.
- Lucide **ISC**, Phosphor **MIT**, Tabler **MIT**, Feather **MIT**; Remix Icon v1.0 allows
  commercial use, optional attribution, no standalone resale ([lucide][lucide], [phos][phos],
  [tabler][tabler], [feather][feather], [remix][remix]). Pick Lucide or Phosphor (24 px grid, ~2 px
  stroke), bundle used glyphs only.

## 10. Shadows

- `QGraphicsDropShadowEffect` blurs into an offscreen buffer per widget; cost grows with area and
  blur ([effect][effect]), and Widgets are software-rendered ([ui][ui]). No shadow on every
  message bubble: use 1 px border + a surface step, and real shadows only for popovers/menus/
  dialogs. Nine-patch `border-image` is cheaper for cards.

## 11. Scrollbars

- QSS styles groove and `::handle`/`::add-line`/`::sub-line`/`::add-page`/`::sub-page`; styling one
  means doing the rest ([qssref][qssref]). `SH_ScrollBar_Transient` reports overlay support
  ([qstyle][qstyle]); a custom overlay is an event filter + fade, reserving no width.
- Smooth wheel: `setVerticalScrollMode(ScrollPerPixel)` ([aiv][aiv]); kinetic touch:
  `QScroller.grabGesture(...)` ([qscroller][qscroller]); QML: `Flickable` + `ScrollBar.AsNeeded`
  ([flick][flick]).

## 12. Accessibility and keyboard

- Custom widgets need `accessibleName`/description, `QAccessible.updateAccessibility()` on state
  changes, and announcement events ([qw][qw], [acc][acc]); QML: `Accessible.name`,
  `Accessible.role`, `Accessible.announce()` (6.8) ([qmlacc][qmlacc]). Custom-painted rows still
  need keyboard activation.
- Current `* { outline: 0 }` removes every focus ring — replace with a 2 px accent ring on
  `:focus`. `setTabOrder()` for reading order; `QAction`/`QShortcut` for shortcuts.

## 13. How real Qt apps look

- **Telegram Desktop**: fully custom-painted widgets, palette in `.style` files, custom
  corners/scrollbars/menus — not QSS pretending ([tdesktop][tg]).
- **OBS Studio**: QSS themes with `OBSThemeVars`; at load it substitutes `var(--name)` tokens and
  calls `setStyleSheet()` once, clearing the old sheet first ([obs][obs]).
- **qBittorrent**: one app sheet, style re-applied on OS scheme change ([qbt][qbt]).
  **Strawberry**: `data/style/strawberry.css` ([strawberry][straw]).
- Pattern: custom-paint the few signature widgets, keep one global sheet, resolve tokens first.

## 14. Qt 6.12 / 6.13

- 6.12 is **LTS** ([blog][blog612]). Adds StyleKit (Labs), `QtQuick.Controls.Native`,
  `QAccessibilityHints.motionPreference`, `QStyleHints.toolTipWakeUpDelay`,
  `QEasingCurve.fromCubicBezier()` ([new612][new612]); Widgets gained `SP_TabScroll*Button` and
  `QTreeView.itemDecorationRect()` — not plan-changing.
- 6.13 is unreleased; no claims. QML hot reloading is in coverage but not the what's-new page
  ([phoronix][phoronix]).

## 15. Design-system blueprint

One `ui/tokens.py` owns every number; nothing else hardcodes colour, radius or gap.

- **Spacing** 4 px base: 4/8/12/16/24/32; row 28 compact / 34 comfortable; chat block 10×12.
- **Type** 11/12/13/15/18/22 pt; 400/500/600; line-height 1.45; mono 12.
- **Shape** radii 6 controls / 8 rows / 10 cards / 14 popovers; 1 px border; hover raises surface;
  selected = 12 % accent tint + 2 px marker, not a full accent fill.
- **Elevation** L0 flat, L1 border, L2 `0 8 24 rgba(0,0,0,.28)` popovers, L3 dialogs.
- **Colour/states** neutral + accent ramps, semantic success/warning/danger, diff add/del, ≥ 4.5:1
  contrast; hover/pressed from ramp steps; rest/hover/active/selected/focus/disabled/loading/error;
  empty state = title + sentence + action.
- Encode as `@dataclass(frozen=True) Tokens` (`spacing(n)`, `text(step)`, `radius(k)`,
  `qss(tokens, zoom)`); emit once; a future QML singleton is generated from it.

## Recommendation for openpi

**Pick: Widgets with a real design system. Do not rewrite in QML.**

Qt's 6.12 guidance is QSS-as-scaffolding, `QStyle` as production ([sa][sa]); for 1.8k lines, use a
thin token QSS layer plus custom paint only where it pays. A QML rewrite re-implements transcript
text handling, and dense desktop surfaces are what Widgets does well ([ui][ui]).

1. `ui/tokens.py` — one schema, two palettes, `qss(tokens, zoom)`; `apply()` sets palette + sheet
   once.
2. `ui/style.py` — `OpenPiStyle(QProxyStyle)`: splitter handle, scrollbar extent, focus rect,
   menu/tooltip metrics, row height, `SH_ScrollBar_Transient`.
3. `ui/sidebar.py` — `QTreeView` + model + delegate (two-line rows, status dot, keyboard).
4. `ui/transcript.py` — token-built message frame; keep streaming/coalescing; hover actions
   overlaid.
5. `ui/scroll.py`, `ui/motion.py`, `ui/icons.py` — overlay scrollbar; one easing table honouring
   reduced motion; recoloured Lucide SVGs cached by `(name, colour, dpr)`.
6. `ui/layout.py` — sidebar collapse, header/composer reflow; test 360/720/1180 px and
   `QT_SCALE_FACTOR=1.5`.

Effort: ~2 weeks, shippable in increments; QML is 4–6 weeks to parity. **StyleKit** already paints
Widgets from one QML file and PySide6 exposes it (verified): spike 2–3 days *after* tokens exist,
for buttons/inputs only — Labs API, no item views ([sk][sk], [sa][sa]).

**Risks.** Sheet swaps flicker (build both, switch once); custom paint must keep accessible names
and keyboard handling; QSS stops matching when object names change (offscreen grab smoke test);
1.25× needs a real HiDPI pass.

**Fix now:** remove `* { outline: 0 }`; delete inline `setStyleSheet` calls in `window.py`,
`pane.py`, `transcript.py`; drop `font-size: 13px` from the global QSS so zoom works; add a 6 px
splitter handle and stretch factors.

*Unverified:* Qt 6.13 (unreleased); QML hot-reload details; StyleKit on `QTreeView`; shadow cost
here; Telegram build flags (source read, not built).

## Sources

[sa]: https://doc.qt.io/qt-6/qtwidgets-styling-approaches.html
[qss]: https://doc.qt.io/qt-6/stylesheet-syntax.html
[qssref]: https://doc.qt.io/qt-6/stylesheet-reference.html
[qssx]: https://doc.qt.io/qt-6/stylesheet-examples.html
[combo]: https://doc.qt.io/qt-6/qcombobox.html
[qps]: https://doc.qt.io/qt-6/qproxystyle.html
[qbt]: https://github.com/qbittorrent/qBittorrent/blob/master/src/gui/uithememanager.cpp
[ui]: https://doc.qt.io/qt-6/topics-ui.html
[pyside]: https://doc.qt.io/qtforpython-6/tutorials/qmlintegration/qmlintegration.html
[qcs]: https://doc.qt.io/qt-6/qtquickcontrols-styles.html
[basic]: https://doc.qt.io/qt-6/qtquickcontrols-basic.html
[sk]: https://doc.qt.io/qt-6/qtlabsstylekit-index.html
[new612]: https://doc.qt.io/qt-6/whatsnew612.html
[blog612]: https://www.qt.io/blog/qt-6.12-released
[split]: https://doc.qt.io/qt-6/qsplitter.html
[scroll]: https://doc.qt.io/qt-6/qscrollarea.html
[states]: https://doc.qt.io/qt-6/qtquick-statesanimations-states.html
[font]: https://doc.qt.io/qt-6/qfont.html
[hidpi]: https://doc.qt.io/qt-6/highdpi.html
[icon]: https://doc.qt.io/qt-6/qicon.html
[qicons]: https://doc.qt.io/qt-6/qtquickcontrols-icons.html
[pal]: https://doc.qt.io/qt-6/qpalette.html
[qw]: https://doc.qt.io/qt-6/qwidget.html
[sh]: https://doc.qt.io/qt-6/qstylehints.html
[ahints]: https://doc.qt.io/qt-6/qaccessibilityhints.html
[qpa]: https://doc.qt.io/qt-6/qpropertyanimation.html
[effect]: https://doc.qt.io/qt-6/qgraphicsdropshadoweffect.html
[qstyle]: https://doc.qt.io/qt-6/qstyle.html
[aiv]: https://doc.qt.io/qt-6/qabstractitemview.html
[qscroller]: https://doc.qt.io/qt-6/qscroller.html
[flick]: https://doc.qt.io/qt-6/qml-qtquick-flickable.html
[acc]: https://doc.qt.io/qt-6/accessibility.html
[qmlacc]: https://doc.qt.io/qt-6/qml-qtquick-accessible.html
[tg]: https://github.com/telegramdesktop/tdesktop/blob/dev/Telegram/SourceFiles/ui/color_indices.style
[obs]: https://github.com/obsproject/obs-studio/blob/master/frontend/OBSApp_Themes.cpp
[straw]: https://github.com/strawberrymusicplayer/strawberry/blob/master/data/style/strawberry.css
[lucide]: https://github.com/lucide-icons/lucide/blob/main/LICENSE
[phos]: https://github.com/phosphor-icons/phosphor-icons
[tabler]: https://github.com/tabler/tabler-icons
[feather]: https://github.com/feathericons/feather
[remix]: https://github.com/Remix-Design/RemixIcon/blob/master/License
[phoronix]: https://www.phoronix.com/news/Qt-6.12-LTS-Released
