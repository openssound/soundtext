"""La finestra «Prova sul brano» (gui.song_trial_dialog, gui.trial_player): l'ascolto che cambia senza fermarsi, le prove
tenute, le correzioni e il brano nuovo. L'audio e' finto."""

import os
import threading

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox  # noqa: E402

from gui import questions
from core import audio_stream, song_trial  # noqa: E402
from core.model import Clip, Project  # noqa: E402
from core.project_io import project_to_text, save_project_file  # noqa: E402
from core.song_trial import ADAPTED, FAITHFUL, Chord  # noqa: E402
from gui import song_trial_dialog  # noqa: E402
from gui.song_trial_dialog import MaterialFileDialog, SongTrialDialog  # noqa: E402
from tests._waits import wait_for  # noqa: E402

RIFF = "16: 2e*3 2b*3 4e*4 e*4 2g*4 2g*4 2e*4 d*3 |"


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


class FakePlayer:
    """Un PcmPlayer senza scheda audio."""
    made = []

    def __init__(self, samples, rate):
        self.samples, self.samplerate, self.active, self.replaced, self.start_frame = samples, rate, False, 0, None
        FakePlayer.made.append(self)

    total_frames = property(lambda self: len(self.samples))

    def set_loop(self, loop):
        self.loop = loop

    def start(self, frame=0):
        self.start_frame, self.active = frame, True

    def replace_now(self, samples):
        if samples.shape != self.samples.shape:
            return False
        self.samples, self.replaced = samples, self.replaced + 1
        return True

    def content(self):
        return self.samples

    def position_frames(self):
        return self.total_frames // 2

    def is_active(self):
        return self.active

    def stop(self):
        self.active = False


def song(name="Pop di prova", chords=("g*3 b*3 d*4", "g*3 c*4 e*4"), tempo=120):
    project = Project(name, tempo_bpm=tempo, key="G")
    for track_name, instrument, body in (("Piano", "Piano", " | ".join(f"16[{c}]" for c in chords)), ("Basso", "Bass", "16g*2 | 16c*2")):
        track = project.add_track(track_name, instrument)
        track.clips = [Clip(section, f"16: {body} |", 8.0 * i) for i, section in enumerate(("Intro", "Strofa", "Ritornello"))]
        track.text = song_trial.flatten_clips_to_text(track.clips, {}, 4)
    from core.model import Pattern
    project.patterns["Giro"] = Pattern("Giro", RIFF.split())
    return project


@pytest.fixture
def dialog(app, monkeypatch):
    """La finestra con l'audio finto: ogni calcolo ritorna campioni riconoscibili e si annota."""
    FakePlayer.made = []
    renders = []

    def render(_self, project, original, a, b, stop_check=None):
        renders.append((project.name, project is not original, a, b))
        return np.full((1000, 2), len(renders), dtype=np.int16), 8000

    monkeypatch.setattr(song_trial.LoopRenderer, "render", render)
    monkeypatch.setattr(audio_stream, "is_available", lambda: True)
    monkeypatch.setattr(questions, "confirm", lambda *_a, **_k: True)
    used = []
    d = SongTrialDialog(None, song(), use=lambda project: used.append(project) or True)
    d.bar._player_class = FakePlayer
    d.renders, d.used = renders, used
    yield d
    d.kept.clear()
    d.reject()


def idle(d):
    wait_for(lambda: d.bar._worker is None)


def test_opens_ready_to_listen(dialog):
    assert dialog.song_list.count() == 1 and dialog.material().name == "Giro"
    assert dialog.adaptation_buttons[FAITHFUL].isChecked()
    assert dialog.keep_btn.isEnabled() and "Giro" in dialog.summary.text() and "Pop di prova" in dialog.summary.text()
    assert [b.text() for b in dialog.bar.chord_buttons] == ["G", "C"]
    for widget in (dialog.song_list, dialog.material_list, dialog.bar.slider, *dialog.bar.chord_buttons):
        assert widget.accessibleName() and widget.focusPolicy() != Qt.NoFocus


def test_a_change_enters_without_stopping(dialog):
    dialog.bar.toggle()
    wait_for(lambda: FakePlayer.made)
    idle(dialog)
    player = FakePlayer.made[0]
    assert player.active and player.loop == (0, 1000) and dialog.bar.status.text() == ""
    assert [r[1] for r in dialog.renders] == [True, False]          # la prova, e subito l'originale per il confronto
    dialog.adaptation_buttons[ADAPTED].setChecked(True)
    assert player.active and dialog.bar.status.text()               # «Preparo la prova...», e intanto si sente la precedente
    wait_for(lambda: player.replaced == 1)
    dialog.bar.original_btn.setChecked(True)
    wait_for(lambda: player.replaced == 2)
    idle(dialog)
    assert len(FakePlayer.made) == 1 and player.active
    dialog.bar.toggle()
    assert not player.active and not dialog.bar.is_listening()


def test_of_many_fast_changes_only_the_last_counts(dialog, monkeypatch):
    dialog.bar.toggle()
    wait_for(lambda: FakePlayer.made)
    idle(dialog)
    gate, seen = threading.Event(), []

    def slow(_self, project, original, a, b, stop_check=None):
        seen.append(len(project.tracks))
        gate.wait(5)
        if stop_check():
            raise RuntimeError("annullato")
        return np.full((1000, 2), 77, dtype=np.int16), 8000

    monkeypatch.setattr(song_trial.LoopRenderer, "render", slow)
    player = FakePlayer.made[0]
    before = player.replaced
    for i in range(10):
        dialog.adaptation_buttons[ADAPTED if i % 2 == 0 else FAITHFUL].setChecked(True)
        QApplication.processEvents()                                # la finestra risponde
    gate.set()
    wait_for(lambda: player.replaced > before)
    idle(dialog)
    assert player.replaced == before + 1 and player.active          # il primo annullato, l'ultimo sentito
    assert len(seen) <= 3 and dialog.bar.status.text() == ""


def test_another_song_starts_from_the_beginning(dialog):
    dialog.bar.toggle()
    wait_for(lambda: FakePlayer.made)
    idle(dialog)
    dialog.bar._follow()
    assert dialog.bar.slider.value() == 500
    dialog.add_song(song("Un altro", tempo=90))
    wait_for(lambda: len(FakePlayer.made) == 2)
    idle(dialog)
    assert not FakePlayer.made[0].active and FakePlayer.made[1].start_frame == 0
    dialog.add_song(song("Un altro", tempo=90))                     # gia' nell'elenco
    assert dialog.song_list.count() == 2


def test_a_click_on_the_bar_restarts_there(dialog):
    dialog.bar.toggle()
    wait_for(lambda: FakePlayer.made)
    idle(dialog)
    dialog.bar.slider.setValue(750)
    assert FakePlayer.made[-1].start_frame == 750 and not FakePlayer.made[0].active


def test_an_audio_error_is_shown(dialog, monkeypatch):
    def broken(*_a, **_k):
        raise RuntimeError("Nessun SoundFont")
    monkeypatch.setattr(song_trial.LoopRenderer, "render", broken)
    dialog.bar.toggle()
    wait_for(lambda: dialog.bar.status.text() == "Nessun SoundFont")
    assert not dialog.bar.is_listening()
    monkeypatch.setattr(audio_stream, "is_available", lambda: False)
    dialog.bar.toggle()
    assert dialog.bar.status.text() and not dialog.bar.is_listening()


def test_correcting_a_chord_updates_every_trial_on_the_song(dialog, monkeypatch):
    def choose(chord_dialog):
        chord_dialog.root_combo.setCurrentIndex(9)
        chord_dialog.quality_combo.setCurrentIndex(chord_dialog.quality_combo.findData("m"))
        chord_dialog._use()
        return QDialog.Accepted

    monkeypatch.setattr(song_trial_dialog.ChordDialog, "exec", choose)
    dialog.bar.chord_buttons[1].click()
    assert [b.text() for b in dialog.bar.chord_buttons] == ["G", "Am*"]
    chord = next(iter(dialog.song().corrections.values()))
    assert isinstance(chord, Chord) and chord.corrected and chord.start == 20.0      # la seconda battuta del ritornello
    monkeypatch.setattr(song_trial_dialog.ChordDialog, "exec", lambda d: QDialog.Accepted)      # «Togli la correzione»
    dialog.bar.chord_buttons[1].click()
    assert [b.text() for b in dialog.bar.chord_buttons] == ["G", "C"] and not dialog.song().corrections


def test_kept_trials(dialog):
    dialog.keep()
    dialog.keep()                                                   # la stessa non si aggiunge due volte
    dialog.adaptation_buttons[ADAPTED].setChecked(True)
    dialog.section_buttons[1].click()
    dialog.keep()
    assert [k.number for k in dialog.kept] == [1, 2] and "1" in dialog.kept[0].name and "Giro" in dialog.kept[0].name
    dialog.listen_kept(dialog.kept[0])                              # rimette le sue scelte
    assert dialog.adaptation_buttons[FAITHFUL].isChecked()
    assert tuple(dialog.song().sections[song_trial.RIFF]) == dialog.kept[0].sections
    assert [b.isChecked() for b in dialog.section_buttons] == [i in dialog.kept[0].sections for i in range(3)]
    wait_for(lambda: FakePlayer.made)
    dialog.listen_kept(dialog.kept[0])
    assert not dialog.bar.is_listening()
    dialog.remove_kept(dialog.kept[1])
    assert len(dialog.kept) == 1 and len(dialog._kept_rows) == 1


def test_use_makes_a_new_song_and_leaves_the_first(dialog):
    before = project_to_text(dialog.song().project)
    dialog.keep()
    dialog.use_kept(dialog.kept[0])
    new = dialog.used[0]
    assert new.name.startswith("Pop di prova - ") and ":" not in new.name
    assert [t.name for t in new.tracks] == ["Piano", "Basso", "Riff"]
    assert project_to_text(dialog.song().project) == before and dialog.kept[0].used


def test_closing_asks_only_for_unused_trials(dialog, monkeypatch):
    asked = []
    monkeypatch.setattr(questions, "confirm", lambda *_a, **_k: asked.append(1) or False)
    dialog.show()
    dialog.keep()
    assert not dialog.close() and dialog.isVisible() and asked == [1]
    dialog.use_kept(dialog.kept[0])
    assert dialog.close() and asked == [1]


def test_no_section_chosen(dialog):
    for button in dialog.section_buttons:
        if button.isChecked():
            button.click()
    assert not dialog.keep_btn.isEnabled() and dialog.bar.play_btn.isEnabled()


def test_a_song_that_cannot_be_used_says_why(dialog):
    waltz = song("Valzer")
    waltz.time_sig = "3/4"
    dialog.add_song(waltz)
    assert "4/4" in dialog.song_status.text()
    assert not dialog.bar.play_btn.isEnabled() and not dialog.keep_btn.isEnabled()
    dialog.song_list.setCurrentRow(0)
    assert dialog.song_status.text() == "" and dialog.keep_btn.isEnabled()


def test_material_from_a_file(dialog, tmp_path, monkeypatch):
    project = Project("Riff", tempo_bpm=88, key="E minor")
    project.add_track("Chitarra", "Guitar", " ".join([RIFF] * 12))
    save_project_file(project, str(tmp_path / "riff.st"))

    def choose(file_dialog):
        assert file_dialog.bars_spin.maximum() == 8
        file_dialog.first_spin.setValue(3)
        file_dialog.bars_spin.setValue(1)
        file_dialog.name_edit.setText("Riff a scatti")
        file_dialog.accept()
        return QDialog.Accepted

    monkeypatch.setattr(MaterialFileDialog, "exec", choose)
    dialog.add_file(str(tmp_path / "riff.st"))
    assert dialog.material().name == "Riff a scatti" and dialog.material().bars == 1 and len(dialog.material().notes) == 8
    warned = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **_k: warned.append(a[2]))
    count = dialog.material_list.count()
    (tmp_path / "rotto.mid").write_bytes(b"no")
    dialog.add_file(str(tmp_path / "rotto.mid"))
    assert warned and dialog.material_list.count() == count


def test_unusable_patterns_cannot_be_chosen(app):
    from core.model import Pattern
    project = song()
    project.patterns["Lungo"] = Pattern("Lungo", " ".join(["4: c*4 d*4 e*4 f*4 |"] * 9).split())
    d = SongTrialDialog(None, project)
    row = next(i for i, (m, _w) in enumerate(d._materials) if m.name == "Lungo")
    assert "8" in d.material_list.item(row).text() and not d.material_list.item(row).flags() & Qt.ItemIsSelectable
    d.reject()


def test_menu_opens_the_window_and_use_replaces_the_song(app, monkeypatch):
    from gui.main_window import MainWindow
    window = MainWindow()
    window._replace_project(song())
    window.song_trial()
    d = window._song_trial_dialog
    assert d.isVisible() and d.song().project.name == "Pop di prova"
    d.keep()
    d.use_kept(d.kept[0])
    assert window.project.find_track("Riff") and window._dirty and window.current_path is None
    assert window.project.name.startswith("Pop di prova - ")
    window.song_trial()                                             # gia' aperta: il brano nuovo entra nell'elenco
    assert window._song_trial_dialog is d and d.song_list.count() == 2
    d.reject()
    window._dirty = False
    window.close()


# ---- le schede Ritmo e Melodia

GROOVE = "16: 112@ [kick hihat] r 60@ hihat 100@ [snare hihat] 104@ [kick hihat] r [snare hihat] r 110@ [kick hihat] r 60@ hihat 100@ [snare hihat] 104@ [kick hihat] r [snare hihat] r |"


def with_everything():
    from core.instruments import resolve_instrument_type
    from core.model import Pattern
    project = song("Con tutto")
    project.patterns["Ritmo"] = Pattern("Ritmo", GROOVE.split())
    project.patterns["Tema"] = Pattern("Tema", "16: 4g*4 4b*4 8d*5 | 4c*5 4b*4 8g*4 |".split())
    project.instruments["Flute"] = resolve_instrument_type("Flute", "Flute")
    flute = project.add_track("Flauto", "Flute")
    flute.clips = [Clip("Ritornello", "%Tema", 16.0)]
    flute.text = song_trial.flatten_clips_to_text(flute.clips, project.patterns, 4)
    return project


def test_every_tab_remembers_its_choices(dialog):
    dialog.add_song(with_everything())
    dialog.adaptation_buttons[ADAPTED].setChecked(True)
    dialog.section_buttons[1].click()
    riff_sections = list(dialog.song().sections[song_trial.RIFF])
    dialog.set_kind(song_trial.RHYTHM)
    assert dialog.material().name == "Ritmo" and dialog.material().hits
    assert dialog.adaptation_box.isHidden() and dialog.instrument_combo.isHidden()      # resta solo «Dove suona»
    assert [b.isChecked() for b in dialog.section_buttons] == [True, False, True]
    assert dialog.keep_btn.isEnabled()
    dialog.keep()
    dialog.set_kind(song_trial.MELODY)
    assert dialog.material().name == "Tema" and dialog.adaptation_buttons[ADAPTED].isChecked()
    assert not dialog.adaptation_box.isHidden()
    assert not any(b.isChecked() for b in dialog.section_buttons)    # dove va la melodia si chiede
    assert "melodia?" in dialog.where_label.text() and not dialog.keep_btn.isEnabled() and not dialog.bar.trial_btn.isEnabled()
    dialog.section_buttons[2].click()
    assert dialog.where_label.text() == "Dove suona:" and dialog.keep_btn.isEnabled() and dialog.bar.trial_btn.isEnabled()
    dialog.adaptation_buttons[FAITHFUL].setChecked(True)
    dialog.keep()
    dialog.set_kind(song_trial.RIFF)
    assert dialog.material().name == "Giro" and dialog.adaptation_buttons[ADAPTED].isChecked()
    assert dialog.song().sections[song_trial.RIFF] == riff_sections
    dialog.listen_kept(dialog.kept[1])                              # una prova riapre la sua scheda
    assert dialog.kind == song_trial.MELODY and dialog.adaptation_buttons[FAITHFUL].isChecked()
    assert dialog.material().name == "Tema"
    dialog.use_kept(dialog.kept[0])
    dialog.use_kept(dialog.kept[1])
    assert [t.name for t in dialog.used[0].tracks] == ["Piano", "Basso", "Flauto", "Drums"]
    assert len(dialog.used[1].tracks) == 4


def test_a_rhythm_does_not_need_the_chords(app):
    project = Project("Solo melodia", tempo_bpm=120, key="C")
    project.add_track("Canto", "Piano", "4: c*5 d*5 e*5 g*5 | e*5 d*5 c*5 r |")
    from core.model import Pattern
    project.patterns["Ritmo"] = Pattern("Ritmo", GROOVE.split())
    d = SongTrialDialog(None, project)
    d.set_kind(song_trial.RHYTHM)
    assert d.keep_btn.isEnabled() and not d.song_status.text()
    d.reject()


def test_a_file_can_be_used_as_something_else(dialog, tmp_path, monkeypatch):
    project = Project("Batteria", tempo_bpm=100)
    project.add_track("Batteria", "Drums", " ".join([GROOVE] * 12))
    save_project_file(project, str(tmp_path / "batteria.st"))

    def choose(file_dialog):
        ok = file_dialog.buttons.button(file_dialog.buttons.StandardButton.Ok)
        assert file_dialog.kind() == song_trial.RIFF and not ok.isEnabled() and file_dialog.status.text()
        file_dialog.kind_combo.setCurrentIndex(file_dialog.kind_combo.findData(song_trial.RHYTHM))
        assert ok.isEnabled() and file_dialog.bars_spin.value() == 2 and file_dialog.bars_spin.maximum() == 12
        file_dialog.accept()
        return QDialog.Accepted

    monkeypatch.setattr(MaterialFileDialog, "exec", choose)
    dialog.add_file(str(tmp_path / "batteria.st"))
    assert dialog.kind == song_trial.RHYTHM and dialog.material().bars == 2 and len(dialog.material().hits) == 2 * 18
