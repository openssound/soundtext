"""
Test GUI (offscreen) dell'aspetto comune delle finestre (gui.dialog_style e
gui.theme): pulsante principale, pulsanti premuti, margini, icone dei
controlli, testi non tagliati.

Esecuzione:
    python3 -m pytest tests/test_dialog_style_gui.py -v
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import os
import re
import sys

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QMessageBox, QPushButton,
    QSpinBox, QVBoxLayout,
)

from gui import dialog_style, theme

_app = QApplication.instance() or QApplication([])


@pytest.fixture(params=("dark", "light"))
def themed(request):
    before = _app.styleSheet(), _app.palette()
    _app.setPalette(theme.palette_for(request.param))
    _app.setStyleSheet(theme.stylesheet_for(request.param))
    yield request.param
    _app.setStyleSheet(before[0])
    _app.setPalette(before[1])


def _color(widget, x=8, y=8):
    _app.processEvents()
    return widget.grab().toImage().pixelColor(x, y)


def _dialog(buttons):
    dialog = QDialog()
    layout = QVBoxLayout(dialog)
    row = QHBoxLayout()
    row.addWidget(QComboBox())
    row.addWidget(QSpinBox())
    layout.addLayout(row)
    box = QDialogButtonBox(buttons)
    layout.addWidget(box)
    return dialog, box


def test_every_icon_of_the_stylesheet_exists():
    for name in ("dark", "light"):
        paths = re.findall(r'url\("([^"]+)"\)', theme.stylesheet_for(name))
        assert len(set(paths)) == 6
        for path in paths:
            assert not QImage(path).isNull(), path
            assert QImage(path.replace(".png", "@2x.png")).width() == 2 * QImage(path).width()


def test_a_pressed_button_lights_up(themed):
    button = QPushButton("Prima / Dopo")
    button.setCheckable(True)
    button.show()
    assert _color(button) != QColor(theme.ACCENT)
    button.setChecked(True)
    assert _color(button) == QColor(theme.ACCENT)
    button.setEnabled(False)
    assert _color(button) != QColor(theme.ACCENT)


def test_a_disclosure_button_stays_neutral(themed):
    button = QPushButton("Dettagli")
    button.setProperty("disclosure", True)
    button.setCheckable(True)
    button.setChecked(True)
    button.show()
    assert _color(button) != QColor(theme.ACCENT)


def test_the_tick_is_drawn_on_the_checked_box(themed):
    check = QCheckBox("x")
    check.setChecked(True)
    check.show()
    _app.processEvents()
    image = check.grab().toImage()
    middle = [image.pixelColor(x, y).lightness() for x in range(3, 14) for y in range(image.height())]
    assert min(middle) < 60            # il segno scuro sul blu


def test_the_confirm_button_is_the_primary_one(themed):
    dialog, box = _dialog(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    dialog_style.apply(dialog)
    dialog.show()
    ok, cancel = box.button(QDialogButtonBox.Ok), box.button(QDialogButtonBox.Cancel)
    assert ok.property("primary") is True and not cancel.property("primary")
    assert _color(ok) == QColor(theme.ACCENT) and _color(cancel) != QColor(theme.ACCENT)
    ok.setEnabled(False)
    assert _color(ok) != QColor(theme.ACCENT)
    dialog.close()


def test_a_window_with_only_close_has_no_primary_button():
    dialog, box = _dialog(QDialogButtonBox.Close)
    dialog_style.apply(dialog)
    assert not box.button(QDialogButtonBox.Close).property("primary")


def test_a_message_marks_only_the_chosen_default():
    message = QMessageBox(QMessageBox.Question, "t", "Elimino?", QMessageBox.Yes | QMessageBox.No)
    message.setDefaultButton(QMessageBox.No)
    dialog_style.apply(message)
    assert message.button(QMessageBox.No).property("primary")
    assert not message.button(QMessageBox.Yes).property("primary")


def test_margins_are_common_but_a_chosen_one_stays():
    dialog, _box = _dialog(QDialogButtonBox.Ok)
    row = dialog.layout().itemAt(0).layout()
    across = row.spacing()
    dialog_style.apply(dialog)
    assert dialog.layout().contentsMargins().left() == dialog_style.MARGIN
    assert dialog.layout().spacing() == dialog_style.SPACING
    assert row.spacing() == across                     # le righe fitte non si allargano
    dialog, _box = _dialog(QDialogButtonBox.Ok)
    dialog.layout().setContentsMargins(3, 3, 3, 3)
    dialog.layout().setSpacing(2)
    dialog_style.apply(dialog)
    assert dialog.layout().contentsMargins().left() == 3 and dialog.layout().spacing() == 2


def test_a_fixed_size_does_not_squeeze_the_controls():
    dialog, _box = _dialog(QDialogButtonBox.Ok)
    label = QLabel("parola " * 60)
    label.setWordWrap(True)
    dialog.layout().insertWidget(0, label)
    dialog.resize(300, 60)
    dialog_style.apply(dialog)
    assert label.heightForWidth(dialog.width()) > 60
    assert dialog.height() >= dialog.layout().minimumHeightForWidth(dialog.width())


def test_the_filter_reaches_a_new_window():
    dialog, box = _dialog(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
    styler = dialog_style._Styler()
    _app.installEventFilter(styler)
    try:
        dialog.show()
    finally:
        _app.removeEventFilter(styler)
    assert box.button(QDialogButtonBox.Save).property("primary")
    dialog.close()


# ---- le parole

def _program_texts():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "locales"))
    from extract import source_strings
    return source_strings()


def test_accents_are_written_with_the_right_letter():
    """"Tonalità" e non "Tonalita'". Restano gli apostrofi veri (po', di') e i due preset salvati nei brani."""
    wrong = re.compile(r"(?<!\w)(?<!\W')(?<!^')(?:e|piu|gia|puo|cosi|perche|finche|cioe|pero|li|giu|meta|ne|se|"
                       r"\w{2,}(?:ita|eta|erra))'(?!\w)", re.I)
    found = [t for t in _program_texts() if wrong.search(t) and t not in ("Piu' spinto", "Piu' pulito")]
    assert not found, found[:5]


def test_every_confirm_button_says_what_it_does():
    """Chi usa il pulsante Ok gli da' un verbo ("Trasponi", "Crea il brano"): "OK" da solo non dice che cosa succede."""
    folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gui")
    for name in sorted(os.listdir(folder)):
        if name.endswith(".py"):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                source = f.read()
            boxes = source.count("QDialogButtonBox(QDialogButtonBox.Ok")
            named = len(re.findall(r"button\(QDialogButtonBox\.Ok\)\.setText\(", source))
            if name == "audio_import_dialog.py":
                named += source.count("ok.setText(")
            assert named >= boxes, name


def test_explanations_are_short_and_the_rest_is_in_the_tooltip():
    label = dialog_style.explain("Breve.", "Tutto il resto.")
    assert label.property("dim") and label.wordWrap() and label.toolTip() == "Tutto il resto."


def test_the_longest_choice_of_a_menu_is_not_cut(themed):
    from PySide6.QtWidgets import QStyle, QStyleOptionComboBox
    combo = QComboBox()
    combo.addItem("dello strumento")
    combo.show()
    combo.adjustSize()
    _app.processEvents()
    option = QStyleOptionComboBox()
    combo.initStyleOption(option)
    field = combo.style().subControlRect(QStyle.CC_ComboBox, option, QStyle.SC_ComboBoxEditField, combo)
    assert field.width() >= combo.fontMetrics().horizontalAdvance("dello strumento")
