"""Design tokens: every colour, size, radius and gap lives here.

`qss(tokens)` renders the one application stylesheet from those tokens, so a theme or zoom change
is a single sheet rebuild and nothing hardcodes a number. Widgets opt into roles through object
names (`QLabel#muted`, `QFrame#card`, `QLabel#role`) or dynamic properties (`state="error"`).
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtWidgets import QApplication

MONO = "'JetBrains Mono','DejaVu Sans Mono',ui-monospace,monospace"


@dataclass(frozen=True)
class Palette:
    bg: str
    surface: str
    surface2: str
    surface3: str
    border: str
    border_strong: str
    text: str
    text_strong: str
    muted: str
    accent: str
    accent_fg: str
    accent_soft: str
    success: str
    success_soft: str
    warning: str
    danger: str
    danger_soft: str
    code_bg: str
    code_fg: str


DARK = Palette(
    bg="#14161b", surface="#1a1d24", surface2="#20242e", surface3="#272c38",
    border="#2c313c", border_strong="#3a4150",
    text="#d7dbe3", text_strong="#f2f4f8", muted="#8b93a1",
    accent="#7aa2f7", accent_fg="#0b1220", accent_soft="#233049",
    success="#5fd3a6", success_soft="#16352b",
    warning="#e0b050", danger="#e06c75", danger_soft="#3a2529",
    code_bg="#181b22", code_fg="#c9d1d9",
)

LIGHT = Palette(
    bg="#f3f4f7", surface="#ffffff", surface2="#f6f7f9", surface3="#eceef2",
    border="#dfe3ea", border_strong="#c8ced9",
    text="#2b3038", text_strong="#11151b", muted="#6b7280",
    accent="#2f6fed", accent_fg="#ffffff", accent_soft="#e8efff",
    success="#12805c", success_soft="#e3f5ec",
    warning="#9a6700", danger="#c0392b", danger_soft="#fbe9e7",
    code_bg="#f4f5f8", code_fg="#24292f",
)


def resolve_mode(mode: str) -> str:
    if mode == "system":
        app = QApplication.instance()
        if app is not None and app.styleHints().colorScheme().name.lower() == "dark":
            return "dark"
        return "light"
    return "dark" if mode == "dark" else "light"


def palette(mode: str) -> Palette:
    return DARK if resolve_mode(mode) == "dark" else LIGHT


@dataclass(frozen=True)
class Tokens:
    p: Palette
    zoom: int = 0

    @property
    def factor(self) -> float:
        return 1.0 + self.zoom * 0.07

    # 4 px base grid
    def px(self, n: float) -> int:
        return max(1, round(n * self.factor))

    def pt(self, n: float) -> int:
        return max(7, round(n + self.zoom))

    @property
    def row(self) -> int:
        return self.px(30)

    @property
    def control(self) -> int:
        return self.px(30)


def tokens(mode: str = "dark", zoom: int = 0) -> Tokens:
    return Tokens(palette(mode), zoom)


def qss(t: Tokens) -> str:
    p = t.p
    px, pt = t.px, t.pt
    r6, r8, r10, r14 = px(6), px(8), px(10), px(14)
    return f"""
QWidget {{ background: {p.bg}; color: {p.text}; }}
QMainWindow, QDialog {{ background: {p.bg}; }}

QLabel#muted, QLabel#stats {{ color: {p.muted}; }}
QLabel#role {{ color: {p.muted}; font-size: {pt(10)}pt; letter-spacing: 1px; }}
QLabel#title {{ color: {p.text_strong}; font-weight: 600; }}
QLabel#brand {{ color: {p.text_strong}; font-weight: 700; font-size: {pt(14)}pt; }}
QLabel#section {{ color: {p.muted}; font-size: {pt(10)}pt; letter-spacing: 1px; padding: {px(6)}px {px(2)}px {px(2)}px; }}

/* --- lists and tree ------------------------------------------------- */
QListWidget, QTreeWidget, QListView {{
    background: {p.surface}; border: none; border-radius: {r8}px;
    padding: {px(4)}px; outline: none; }}
QListWidget::item, QTreeWidget::item, QListView::item {{
    padding: {px(7)}px {px(10)}px; border-radius: {r6}px; min-height: {t.row - px(8)}px; }}
QListWidget::item:selected, QTreeWidget::item:selected, QListView::item:selected {{
    background: {p.accent_soft}; color: {p.text_strong}; border-left: 2px solid {p.accent}; }}
QListWidget::item:hover:!selected, QTreeWidget::item:hover:!selected {{
    background: {p.surface2}; }}

QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}

/* --- inputs --------------------------------------------------------- */
QPlainTextEdit, QTextEdit, QLineEdit {{
    background: {p.surface}; border: 1px solid {p.border}; border-radius: {r8}px;
    padding: {px(6)}px; selection-background-color: {p.accent_soft};
    selection-color: {p.text_strong}; }}
QPlainTextEdit:focus, QTextEdit:focus, QLineEdit:focus {{
    border-color: {p.accent}; }}
QPlainTextEdit#composer {{ background: transparent; border: none; padding: 0; }}

/* --- buttons -------------------------------------------------------- */
QPushButton {{
    background: {p.surface2}; border: 1px solid {p.border}; border-radius: {r6}px;
    padding: {px(5)}px {px(12)}px; min-height: {t.control - px(10)}px; }}
QPushButton:hover {{ background: {p.surface3}; }}
QPushButton:pressed {{ background: {p.surface2}; }}
QPushButton:focus {{ border-color: {p.accent}; }}
QPushButton:checked {{ background: {p.accent}; color: {p.accent_fg}; border-color: {p.accent}; }}
QPushButton#send {{ background: {p.accent}; color: {p.accent_fg}; border: none; font-weight: 600; }}
QPushButton#send:hover {{ background: {p.accent}; border: 1px solid {p.accent_fg}; }}
QPushButton#send:disabled {{ background: {p.surface3}; color: {p.muted}; }}
QPushButton#stop {{ background: transparent; border-color: {p.danger}; color: {p.danger}; }}
QPushButton#flat {{ background: transparent; border: none; color: {p.muted}; }}
QPushButton#flat:hover {{ color: {p.text_strong}; background: {p.surface2}; }}

QToolButton {{ border: none; color: {p.muted}; border-radius: {r6}px; padding: {px(4)}px; }}
QToolButton:hover {{ color: {p.text_strong}; background: {p.surface2}; }}

/* --- combos --------------------------------------------------------- */
QComboBox {{ background: {p.surface2}; border: 1px solid {p.border}; border-radius: {r6}px;
    padding: {px(4)}px {px(8)}px; min-height: {px(22)}px; }}
QComboBox:focus {{ border-color: {p.accent}; }}
QComboBox::drop-down {{ border: none; width: {px(18)}px; }}
QComboBox QAbstractItemView {{ background: {p.surface}; border: 1px solid {p.border};
    selection-background-color: {p.accent_soft}; selection-color: {p.text_strong}; }}

/* --- cards / messages ----------------------------------------------- */
QFrame#card {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: {r10}px; }}
QFrame#userCard {{ background: {p.surface2}; border: 1px solid {p.border}; border-radius: {r14}px; }}
QFrame#notice {{ background: transparent; }}
QFrame#composerCard, QWidget#composerCard {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: {r14}px; }}
QFrame#toolCard {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: {r8}px; }}
QLabel#code {{
    font-family: {MONO}; font-size: {pt(11)}pt; color: {p.code_fg};
    background: {p.code_bg}; border-radius: {r6}px; padding: {px(8)}px; }}
QLabel#codeInline {{ font-family: {MONO}; font-size: {pt(11)}pt; color: {p.accent}; }}
QLabel#thinking {{ color: {p.muted}; font-style: italic; border-left: 2px solid {p.border_strong};
    padding-left: {px(10)}px; }}
QLabel#notice {{ color: {p.muted}; font-size: {pt(11)}pt; }}
QLabel#toolName {{ color: {p.text_strong}; font-weight: 500; }}
QLabel#toolPath {{ font-family: {MONO}; color: {p.muted}; font-size: {pt(11)}pt; }}
QLabel[state="ok"] {{ color: {p.success}; }}
QLabel[state="warn"] {{ color: {p.warning}; }}
QLabel[state="error"] {{ color: {p.danger}; }}
QLabel[state="muted"] {{ color: {p.muted}; }}

/* --- progress ------------------------------------------------------- */
QProgressBar {{ background: {p.surface3}; border: none; border-radius: {px(4)}px;
    height: {px(6)}px; text-align: center; color: transparent; }}
QProgressBar::chunk {{ background: {p.success}; border-radius: {px(4)}px; }}
QProgressBar[state="warn"]::chunk {{ background: {p.warning}; }}
QProgressBar[state="error"]::chunk {{ background: {p.danger}; }}

/* --- chrome --------------------------------------------------------- */
QStatusBar {{ background: {p.surface}; color: {p.muted}; border-top: 1px solid {p.border}; }}
QSplitter::handle {{ background: {p.border}; }}
QSplitter::handle:horizontal {{ width: {px(6)}px; }}
QSplitter::handle:vertical {{ height: {px(6)}px; }}
QSplitter::handle:hover {{ background: {p.accent}; }}

QScrollBar:vertical {{ background: transparent; width: {px(12)}px; margin: {px(2)}px; }}
QScrollBar::handle:vertical {{ background: {p.border_strong}; border-radius: {px(5)}px; min-height: {px(30)}px; }}
QScrollBar::handle:vertical:hover {{ background: {p.muted}; }}
QScrollBar:horizontal {{ background: transparent; height: {px(12)}px; margin: {px(2)}px; }}
QScrollBar::handle:horizontal {{ background: {p.border_strong}; border-radius: {px(5)}px; min-width: {px(30)}px; }}
QScrollBar::handle:horizontal:hover {{ background: {p.muted}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QTabWidget::pane {{ border: 1px solid {p.border}; border-radius: {r8}px; top: -1px; }}
QTabBar::tab {{ background: transparent; color: {p.muted}; padding: {px(7)}px {px(14)}px;
    border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: {p.text_strong}; border-bottom: 2px solid {p.accent}; }}
QTabBar::tab:hover {{ color: {p.text_strong}; }}
QTabBar::tab:focus {{ color: {p.text_strong}; }}

QMenu {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: {r8}px; padding: {px(4)}px; }}
QMenu::item {{ padding: {px(6)}px {px(18)}px; border-radius: {px(5)}px; }}
QMenu::item:selected {{ background: {p.accent_soft}; color: {p.text_strong}; }}
QMenu::separator {{ height: 1px; background: {p.border}; margin: {px(4)}px {px(8)}px; }}

QToolTip {{ background: {p.surface3}; color: {p.text}; border: 1px solid {p.border};
    border-radius: {px(4)}px; padding: {px(4)}px {px(6)}px; }}
"""
