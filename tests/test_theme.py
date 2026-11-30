from openpi.ui import theme, tokens


def test_palette_modes_have_distinct_backgrounds():
    assert theme.palette("dark").bg == theme.DARK.bg
    assert theme.palette("light").bg == theme.LIGHT.bg
    assert theme.palette("dark").bg != theme.palette("light").bg


def test_qss_covers_scrollbars_and_focus():
    stylesheet = tokens.qss(tokens.tokens("dark"))
    assert "QScrollBar:vertical" in stylesheet
    assert "QScrollBar::handle:horizontal" in stylesheet
    assert "QScrollBar::add-line" in stylesheet
    assert "QPushButton:focus" in stylesheet


def test_apply_sets_the_stylesheet_and_updates_aliases(app):
    theme.apply(app, "light")
    assert "QScrollBar" in app.styleSheet()
    assert theme.BG == theme.LIGHT.bg
    theme.apply(app, "dark")
    assert theme.BG == theme.DARK.bg


def test_zoom_scales_fonts_and_spacing_tokens():
    base = tokens.tokens("dark", 0)
    zoomed = tokens.tokens("dark", 5)
    assert zoomed.pt(11) > base.pt(11)
    assert zoomed.px(12) > base.px(12)
    assert tokens.qss(zoomed) != tokens.qss(base)
