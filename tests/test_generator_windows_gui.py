"""Le finestre dei generatori, «Arrangia il brano» e «Un brano in 60 secondi» ridisegnate: le note disegnate, gli accordi da
cliccare, «Altre regolazioni», l'ascolto con un pulsante solo e la misura che entra in uno schermo da 1366 x 768."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import _config_isolation  # noqa: F401,E402

import pytest  # noqa: E402
from PySide6.QtGui import QFontMetrics  # noqa: E402
from PySide6.QtWidgets import QApplication, QScrollArea  # noqa: E402

_app = QApplication.instance() or QApplication([])

from core import settings  # noqa: E402
from core.instruments import get_instrument  # noqa: E402
from core.model import Clip, Project  # noqa: E402
from gui import note_drawing  # noqa: E402
from gui.arrange_dialog import ArrangeDialog  # noqa: E402
from gui.note_drawing import ChordButtons, NoteCanvas, chords_of_key  # noqa: E402
from gui.rhythm_generate_dialog import (  # noqa: E402
    BassGenerateDialog, ChordProgressionDialog, DrumGenerateDialog, LyricsMelodyDialog, MelodyGenerateDialog,
)


@pytest.fixture(autouse=True)
def usual_view():
    settings.set_generator_view(False, False)
    yield
    settings.set_generator_view(False, False)


def _project():
    p = Project(name="t", tempo_bpm=100, key="Am")
    piano = p.add_track("Piano", "Piano", "")
    piano.clips = [Clip("Strofa", "4: 4Am 4F 4C 4G", 0.0), Clip("Ritornello", "4: 4F 4G 4C 4Am", 16.0)]
    p.add_track("Drums", "Drums", "16: kick r snare r")
    return p


SOURCE = [("Piano", "4: 4Am 4F 4C 4G")]


def _windows():
    p, trumpet, piano = _project(), get_instrument("Trumpet"), get_instrument("Piano")
    yield DrumGenerateDialog(None, p, "Drums", "nuovo box", default_bars=4, track_name="Drums")
    yield BassGenerateDialog(None, p, "Bass", "nuovo box", SOURCE, default_bars=4)
    yield MelodyGenerateDialog(None, p, "Trumpet", "nuovo box", SOURCE, False, 4, trumpet.range_low, trumpet.range_high, default_bars=4)
    yield MelodyGenerateDialog(None, p, "Piano", "nuovo box", SOURCE, True, 4, piano.range_low, piano.range_high, default_bars=4)
    yield ChordProgressionDialog(None, p, "Piano", "nuovo box", default_bars=4)
    yield LyricsMelodyDialog(None, p, "Trumpet", "nuovo box", SOURCE, 4, trumpet.range_low, trumpet.range_high)


def _drums(bars=4):
    return DrumGenerateDialog(None, _project(), "Drums", "nuovo box", default_bars=bars, track_name="Drums")


def _chords():
    return ChordProgressionDialog(None, _project(), "Piano", "nuovo box", default_bars=4)


class _Playback:
    def __init__(self):
        self.seconds = None

    def play(self, project, **_kwargs):
        self.seconds = 0.0

    def stop(self):
        self.seconds = None

    def is_playing(self):
        return self.seconds is not None

    def position_seconds(self):
        return self.seconds


def _room(width):
    """Una larghezza in punti, misurata col carattere che c'e': offscreen su Windows non ci sono caratteri di sistema e quello di
    riserva e' largo piu' del doppio di quelli veri. Col carattere normale il limite e' proprio 'width'."""
    sample = "Tutto il brano, sezione per sezione"
    metrics = QFontMetrics(QApplication.font())
    return width * max(1.0, metrics.horizontalAdvance(sample) / (metrics.height() * 11.5))


def test_every_window_fits_a_small_screen_even_with_everything_open():
    settings.set_generator_view(True, False)
    windows = list(_windows()) + [ArrangeDialog(None, _project())]
    windows[-1].more_btn.setChecked(True)
    for dialog in windows:
        needed = dialog.minimumSizeHint()
        assert needed.width() <= _room(1060) and needed.height() <= 730, (dialog.windowTitle(), needed)


def test_the_result_is_drawn_and_the_text_opens_on_request():
    for dialog in _windows():
        assert dialog.drawing.isVisibleTo(dialog) and not dialog.preview_edit.isVisibleTo(dialog)
        dialog.text_btn.setChecked(True)
        assert dialog.preview_edit.isVisibleTo(dialog) and not dialog.drawing.isVisibleTo(dialog)
        dialog.text_btn.setChecked(False)


def test_drum_hits_go_on_three_rows_and_notes_follow_the_text():
    canvas = NoteCanvas()
    canvas.show_text("4: kick snare hihat r", {}, get_instrument("Drums"), 4.0)
    assert [(start, row) for start, row, _ in canvas.hits] == [(0.0, 2), (1.0, 1), (2.0, 0)] and canvas.bars == 1
    canvas.show_text("4: c*4 [e*4 g*4] r c*5 2d*4", {}, get_instrument("Piano"), 4.0)
    assert [(s, d, p) for s, d, p in canvas.notes] == [(0.0, 1.0, 60), (1.0, 1.0, 64), (1.0, 1.0, 67), (3.0, 1.0, 72), (4.0, 2.0, 62)]
    assert canvas.bars == 2 and "5" in canvas.accessibleDescription()
    canvas.show_text("4: [c*4", {}, get_instrument("Piano"), 4.0)
    assert canvas.message and not canvas.notes                     # un testo sbagliato lo dice, non resta il disegno di prima
    canvas.resize(400, 150)
    assert not canvas.grab().isNull()


def test_the_drawing_follows_a_correction_by_hand():
    dialog = _drums()
    dialog.preview_edit.setPlainText("4: kick kick kick kick")
    dialog._redraw.timeout.emit()
    assert [row for _s, row, _v in dialog.drawing.hits] == [2, 2, 2, 2]


def test_bars_chosen_on_the_drawing_are_the_ones_regenerated():
    dialog = _drums(bars=8)
    assert (dialog.regen_from_spin.value(), dialog.regen_to_spin.value()) == (1, 8)         # di partenza, tutte
    dialog.bars_spin.setValue(6)
    assert dialog.regen_to_spin.value() == 6
    dialog.drawing.bars_chosen.emit(2, 3)
    assert (dialog.regen_from_spin.value(), dialog.regen_to_spin.value()) == (2, 3) and dialog.drawing.selected == (2, 3)
    dialog.regen_bars_btn.click()
    assert dialog._overrides[0][:2] == (2, 3)
    assert (dialog.regen_from_spin.value(), dialog.regen_to_spin.value()) == (2, 3)         # la scelta resta


def test_other_settings_say_how_many_are_changed_and_the_window_remembers_how_it_was():
    dialog = _drums()
    assert dialog.details_btn.text() == "Altre regolazioni ▸"
    dialog.fill_every_spin.setValue(2)
    assert dialog.details_btn.text() == "Altre regolazioni · 1 cambiata ▸"
    dialog.ending_check.setChecked(True)
    assert "2 cambiate" in dialog.details_btn.text()
    dialog.fill_every_spin.setValue(4)
    dialog.ending_check.setChecked(False)
    dialog.preset_combo.setCurrentIndex(dialog.preset_combo.findData("faithful"))           # le quote del preset non contano
    assert dialog.details_btn.text() == "Altre regolazioni ▸"
    dialog.details_btn.setChecked(True)
    dialog.text_btn.setChecked(True)
    again = _drums()
    assert again.details_widget.isVisibleTo(again) and again.preview_edit.isVisibleTo(again)


def test_one_button_listens_and_stops_and_the_drawing_shows_where():
    dialog = _drums()
    dialog._playback = _Playback()
    dialog.play_btn.click()
    assert dialog.play_btn.text() == "■ Ferma"
    dialog._playback.seconds = 1.2                                 # a 100 BPM: 2 quarti
    dialog._play_highlight._update()
    assert dialog.drawing.playing == pytest.approx(2.0)
    dialog.play_btn.click()
    assert dialog.play_btn.text() == "▶ Ascolta" and dialog.drawing.playing is None
    dialog.play_btn.click()
    dialog._playback.seconds = None                                # finito da solo
    dialog._play_highlight._start_wall = 0.0
    dialog._play_highlight._update()
    assert dialog.play_btn.text() == "▶ Ascolta"


def test_a_chord_button_changes_only_that_chord():
    dialog = _chords()
    dialog.preview_edit.setPlainText("4: 4Am 2F 2C7 4G")
    dialog._draw_result()
    buttons = dialog.drawing
    assert isinstance(buttons, ChordButtons) and [b.text() for b in buttons.buttons] == ["Am", "F", "C7", "G"]
    assert buttons.replace(1, "Dm7")
    assert dialog.preview_edit.toPlainText() == "4: 4Am 2Dm7 2C7 4G" and buttons.buttons[1].text() == "Dm7"
    for wrong in ("zzz", "", "C G", "H"):
        assert not buttons.replace(0, wrong)
    assert dialog.preview_edit.toPlainText() == "4: 4Am 2Dm7 2C7 4G"
    buttons.show_position(5.0)
    assert [bool(b.property("playing")) for b in buttons.buttons] == [False, True, False, False]


def test_every_proposed_chord_can_be_written():
    from gui.rhythm_generate_dialog import KEY_CHOICES
    buttons = ChordButtons()
    assert chords_of_key("C") == ["C", "Dm", "Em", "F", "G", "Am", "Bdim"] and "E" in chords_of_key("Am")
    for key in KEY_CHOICES:
        for name in chords_of_key(key):
            buttons.show_text("4: 4C", {}, get_instrument("Piano"), 4.0)
            assert buttons.replace(0, name), (key, name)


def test_a_long_progression_says_where_the_other_chords_are():
    buttons = ChordButtons()
    buttons.show_text("4: " + " ".join(["4C"] * 70), {}, get_instrument("Piano"), 4.0)
    assert len(buttons.buttons) == note_drawing.MOST_CHORDS and "6" in buttons.more.text()
    buttons.show_text("4: 4C 4G", {}, get_instrument("Piano"), 4.0)
    assert len(buttons.buttons) == 2 and not buttons.more.text()


def test_arrange_shows_the_sections_beside_the_choices():
    dialog = ArrangeDialog(None, _project())
    assert not dialog.swing_spin.isVisibleTo(dialog) and dialog.table.isVisibleTo(dialog)
    dialog.swing_spin.setValue(60)
    assert "1 cambiata" in dialog.more_btn.text()
    dialog.more_btn.setChecked(True)
    assert dialog.swing_spin.isVisibleTo(dialog) and dialog.options().swing == 60


@pytest.fixture
def quick(monkeypatch):
    from gui.quick_song_dialog import QuickSongDialog
    dialog = QuickSongDialog()
    dialog._playback = dialog.position._playback = _Playback()
    dialog.duration_combo.setCurrentIndex(0)
    return dialog


def test_quick_song_search_keeps_the_choice_or_takes_the_first_found(quick):
    def shown():
        return [quick.genre_list.item(i).text() for i in range(quick.genre_list.count()) if not quick.genre_list.item(i).isHidden()]
    quick.genre_filter.setText("BLUES")
    assert shown() and all("blues" in name.lower() for name in shown()) and quick._genre() != "pop"
    chosen = quick._genre()
    quick.genre_filter.setText("niente di simile")
    assert shown() == [] and quick._genre() == chosen              # la scelta di prima resta valida
    quick.genre_filter.clear()
    assert len(shown()) == quick.genre_list.count() and quick._genre() == chosen


def test_quick_song_one_button_composes_and_stops_and_the_blue_one_is_the_next_step(quick):
    assert quick.make_btn.property("primary") and not quick.replay_btn.isEnabled()
    quick.make_btn.click()
    assert quick.make_btn.text() == "■ Ferma" and not quick.make_btn.property("primary") and not quick.replay_btn.isEnabled()
    song = quick.song
    quick.make_btn.click()
    assert quick.make_btn.text() == "▶ Componi e ascolta" and quick.replay_btn.isEnabled()
    quick.replay_btn.click()
    assert quick.song is song and quick.position.is_listening()    # lo stesso brano, non uno nuovo
    quick.reject()
    assert not quick.position.is_listening()


def test_quick_song_details_count_even_when_closed(quick):
    assert "key" not in quick.options() and "density" not in quick.options()                # chiusi e mai toccati: decide il seme
    quick.key_combo.setCurrentIndex(quick.key_combo.findData("Am"))
    assert "1 cambiata" in quick.detail_check.text() and quick.options()["key"] == "Am"
    quick.detail_check.setChecked(True)
    assert isinstance(quick.detail_box, QScrollArea) and quick.detail_box.isVisibleTo(quick)
    assert quick.detail_box.widget().minimumSizeHint().width() <= _room(600)
