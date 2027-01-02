"""La finestra «Da audio a brano» (gui.audio_song_dialog): il file, l'analisi che riparte, le correzioni, l'ascolto che cambia senza
fermarsi e il brano nuovo. L'analisi, il suono e la scheda audio sono finti."""

import os
import threading
import wave

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox  # noqa: E402

from core import audio_song, audio_song_listen, audio_stream  # noqa: E402
from core.audio_song import (  # noqa: E402
    BASS, COMP, DRUMS, HARMONY, MELODY, PARTS, AnalysisCancelled, AudioSongError, SongAnalysis, SongChord, SongNote,
)
from gui import audio_song_dialog, questions  # noqa: E402
from gui.audio_song_dialog import AudioSongDialog, SongChordDialog  # noqa: E402
from tests._waits import wait_for  # noqa: E402

BARS = 12


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


class FakePlayer:
    """Un PcmPlayer senza scheda audio."""
    made = []

    def __init__(self, samples, rate):
        self.samples, self.samplerate, self.active, self.replaced, self.frame = samples, rate, False, 0, None
        FakePlayer.made.append(self)

    def start(self, frame=0):
        self.frame, self.active = frame, True

    def replace_now(self, samples):
        self.samples, self.replaced = samples, self.replaced + 1
        return True

    def content(self):
        return self.samples

    def position_frames(self):
        return self.frame

    def is_active(self):
        return self.active

    def stop(self):
        self.active = False


def an_analysis(tempo, start, certain=True):
    notes = {MELODY: [SongNote(s, 4, 72 + s % 5) for s in range(0, BARS * 16, 8)],
             COMP: [SongNote(s, 2, p, 70, certainty=1 - (i % 20) / 20) for i, (s, p) in
                    enumerate((s, p) for s in range(0, BARS * 16, 4) for p in (60, 64, 67))],
             BASS: [SongNote(s, 8, 36) for s in range(0, BARS * 16, 16)],
             DRUMS: [SongNote(s, 1, 0, 90, "snare" if s % 8 else "kick") for s in range(0, BARS * 16, 4)]}
    chords = [SongChord(0, "", certain=i % 4 != 3) if i % 4 < 2 else SongChord(7, "7", certain=i % 4 != 3) for i in range(BARS * 2)]
    return SongAnalysis(tempo, start, certain, 0.0, BARS * 16, chords, notes, (60, 84))


class FakeAnalysis:
    def __init__(self):
        self.asked, self.gate, self.error, self.certain, self.cancelled = [], None, None, True, 0

    def __call__(self, samples, rate, options, progress):
        self.asked.append((options.tempo, options.start))
        while self.gate is not None and not self.gate.wait(0.005):
            if progress(0.5) is False:
                self.cancelled += 1
                raise AnalysisCancelled
        if progress(1.0) is False:
            self.cancelled += 1
            raise AnalysisCancelled
        if self.error:
            raise AudioSongError(self.error)
        return an_analysis(options.tempo or 120.0, 0.0 if options.start is None else options.start, self.certain)


def fake_render(project, track, stop_check):
    seconds = 8 * 60 / project.tempo_bpm
    level = 0.01 + 0.0001 * (len(track.text) % 97)          # un testo diverso suona diverso
    return np.full((int(seconds * 8000), 2), level, np.float32), 8000


@pytest.fixture
def analysis(monkeypatch):
    fake = FakeAnalysis()
    monkeypatch.setattr(audio_song, "analyze_song", fake)
    monkeypatch.setattr(audio_song_listen, "_render_track", fake_render)
    monkeypatch.setattr(audio_stream, "is_available", lambda: True)
    monkeypatch.setattr(audio_song_dialog, "ANALYSIS_DELAY", 0)
    FakePlayer.made = []
    return fake


@pytest.fixture
def recording(tmp_path):
    path = str(tmp_path / "Prova in sala.wav")
    samples = (3000 * np.sin(np.arange(int(8000 * (BARS * 2 + 0.5))) / 5)).astype("<i2")
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(8000)
        f.writeframes(samples.tobytes())
    return path


@pytest.fixture
def made():
    return []


@pytest.fixture
def dialog(app, analysis, recording, made):
    d = AudioSongDialog(None, use=lambda project: made.append(project) or True, player_class=FakePlayer)
    d.show()
    d.open_file(recording)
    assert wait_for(lambda: d.analysis is not None)
    yield d
    d.close_audio()
    d.deleteLater()


def heard(d):
    assert wait_for(lambda: d._mixer is None and d._player is not None and not d.listen_status.text())
    return FakePlayer.made[-1]


# ---- il file e l'analisi

def test_opening_a_file_analyses_it_and_shows_the_parts(dialog, analysis):
    assert analysis.asked == [(0.0, None)]
    assert dialog.tempo_spin.value() == 120.0 and dialog.create_btn.isEnabled()
    assert "Prova in sala.wav" in dialog.file_label.text()
    assert all(dialog.lanes[part].notes() for part in PARTS)
    assert dialog.low_combo.currentData() == 60 and dialog.high_combo.currentData() == 84
    assert [b.text() for b in dialog.chord_buttons[:4]] == ["C", "C", "G7", "G7"]
    assert "dashed" in dialog.chord_buttons[3].styleSheet() and "dashed" not in dialog.chord_buttons[2].styleSheet()
    assert dialog.side() == "song"                          # finita l'analisi si propone la trascrizione
    dialog.grab()


def test_an_unreadable_file_leaves_everything_as_it_was(dialog, monkeypatch, tmp_path):
    said = []
    monkeypatch.setattr(QMessageBox, "warning", lambda _parent, _title, text: said.append(text))
    bad = tmp_path / "rotto.wav"
    bad.write_bytes(b"niente")
    before = dialog.analysis
    monkeypatch.setattr(audio_song_dialog, "read_recording", lambda path: (_ for _ in ()).throw(RuntimeError("no")))
    dialog.open_file(str(bad))
    assert wait_for(lambda: said)
    assert said == ["Non riesco ad aprire questo file audio."] and dialog.analysis is before


def test_a_problem_of_the_analysis_is_written_in_the_window(app, analysis, recording):
    analysis.error = "Non sento musica in questo file."
    d = AudioSongDialog(None, player_class=FakePlayer)
    d.show()
    d.open_file(recording)
    assert wait_for(lambda: d.status.text() == analysis.error)
    assert not d.create_btn.isEnabled() and d.again_btn.isVisible() and d.play_btn.isEnabled()
    d.close_audio()


def test_an_unsure_tempo_is_said_until_it_is_written_by_hand(app, analysis, recording):
    analysis.certain = False
    d = AudioSongDialog(None, player_class=FakePlayer)
    d.show()
    d.open_file(recording)
    assert wait_for(lambda: d.analysis is not None)
    assert "Non sono sicuro del tempo" in d.status.text()
    analysis.certain = True
    d.tempo_spin.setValue(121.5)
    assert wait_for(lambda: d.analysis is not None)
    assert not d.status.isVisible()
    d.close_audio()


def test_the_analysis_can_be_cancelled_and_started_again(app, analysis, recording):
    analysis.gate = threading.Event()
    d = AudioSongDialog(None, player_class=FakePlayer)
    d.show()
    d.open_file(recording)
    assert wait_for(lambda: d.cancel_btn.isVisible() and analysis.asked)
    assert wait_for(lambda: d.progress.value() == 50)
    d.cancel_btn.click()
    assert wait_for(lambda: d._analyzer is None)
    assert analysis.cancelled == 1 and d.analysis is None and d.again_btn.isVisible() and not d.progress.isVisible()
    analysis.gate = None
    d.again_btn.click()
    assert wait_for(lambda: d.analysis is not None)
    d.close_audio()


# ---- il tempo

def test_tempo_and_bar_start_redo_the_analysis(dialog, analysis):
    dialog.half_btn.click()
    assert dialog.analysis is None and dialog.view.tempo == 60.0 and not dialog.create_btn.isEnabled()
    assert wait_for(lambda: dialog.analysis is not None)
    dialog.double_btn.click()
    dialog.after_btn.click()                                # due ritocchi di fila
    assert wait_for(lambda: dialog.analysis is not None)
    assert analysis.asked[-1] == (120.0, 0.5)
    for _ in range(3):
        dialog.after_btn.click()
    assert dialog.view.start == pytest.approx(0.0)          # quattro quarti dopo si e' allo stesso punto
    dialog.before_btn.click()
    assert dialog.view.start == pytest.approx(-0.5)
    assert wait_for(lambda: dialog.analysis is not None) and analysis.asked[-1] == (120.0, pytest.approx(-0.5))


def test_a_new_tempo_while_analysing_stops_the_old_analysis(dialog, analysis):
    analysis.gate = threading.Event()
    dialog.tempo_spin.setValue(100)
    assert wait_for(lambda: analysis.asked[-1][0] == 100.0)
    dialog.tempo_spin.setValue(90)
    analysis_gate, analysis.gate = analysis.gate, None
    assert wait_for(lambda: dialog.analysis is not None)
    analysis_gate.set()
    assert dialog.analysis.tempo == 90.0 and analysis.cancelled == 1


def test_changing_the_tempo_warns_before_losing_corrections(dialog, monkeypatch, analysis):
    dialog._note_toggled((BASS, 0, 36), False)
    answers = [False, True]
    monkeypatch.setattr(questions, "confirm", lambda *_a, **_k: answers.pop(0))
    dialog.tempo_spin.setValue(100)
    assert dialog.tempo_spin.value() == 120.0 and dialog.analysis is not None and dialog.choices.by_hand
    dialog.tempo_spin.setValue(100)
    assert wait_for(lambda: dialog.analysis is not None and dialog.analysis.tempo == 100.0)
    assert not dialog.choices.by_hand and not answers


# ---- accordi e note

def correct(dialog, monkeypatch, half, root, quality, everywhere=False, reset=False):
    def answer(d):
        d.root_combo.setCurrentIndex(root)
        d.quality_combo.setCurrentIndex(d.quality_combo.findData(quality))
        d.all_check.setChecked(everywhere)
        (d.reset_btn.click if reset else d._use)()
        return QDialog.Accepted
    monkeypatch.setattr(SongChordDialog, "exec", answer)
    dialog.chord_buttons[half].click()


def test_correcting_a_chord_here_or_everywhere(dialog, monkeypatch):
    correct(dialog, monkeypatch, 2, 9, "m")
    assert dialog.choices.chords == {2: (9, "m")} and dialog.chord_buttons[2].text() == "Am*"
    correct(dialog, monkeypatch, 3, 2, "m7b5", everywhere=True)
    assert set(dialog.choices.chords) == {2} | {i for i in range(BARS * 2) if i % 4 >= 2}
    assert dialog.chord_buttons[2].text() == "Am*" and dialog.chord_buttons[7].text() == "Dm7b5*"
    held = {n.pitch % 12 for n in audio_song.select_notes(dialog.analysis, dialog.choices)[HARMONY] if n.step == 24}
    assert held == {2, 5, 8, 0}
    correct(dialog, monkeypatch, 3, 0, "", everywhere=True, reset=True)
    assert dialog.choices.chords == {2: (9, "m")}


def test_notes_are_removed_and_put_back_with_a_click_or_the_keyboard(dialog):
    lane = dialog.lanes[BASS]
    at = lane.rect_of(lane.notes()[1]).center().toPoint()
    QTest.mouseClick(lane, Qt.LeftButton, pos=at)
    assert dialog.choices.by_hand == {(BASS, 16, 36): False} and not lane.notes()[1].kept
    QTest.mouseClick(lane, Qt.LeftButton, pos=at)
    assert lane.notes()[1].kept
    QTest.keyClick(lane, Qt.Key_Right)
    QTest.keyClick(lane, Qt.Key_Space)
    assert not lane.notes()[2].kept and "scartata" in lane.accessibleDescription()
    for _ in range(8):
        QTest.keyClick(lane, Qt.Key_Right)                  # la vista segue la nota scelta
    assert dialog.view.first > 0
    QTest.mouseClick(dialog.lanes[DRUMS], Qt.LeftButton, pos=QPoint(3, 31))            # fra un colpo e l'altro: niente
    assert all(c.kept for c in dialog.lanes[DRUMS].notes())


def test_the_slider_and_the_range(dialog):
    kept = lambda: sum(c.kept for c in dialog.lanes[COMP].notes())  # noqa: E731
    few = kept()
    dialog.amount.setValue(100)
    assert kept() == len(dialog.lanes[COMP].notes()) > few
    dialog.low_combo.setCurrentIndex(dialog.low_combo.findData(80))           # almeno un'ottava
    assert (dialog.low_combo.currentData(), dialog.high_combo.currentData()) == (80, 92) == dialog.choices.melody_range
    assert all(80 <= c.note.pitch <= 92 for c in dialog.lanes[MELODY].notes() if c.kept)
    dialog.high_combo.setCurrentIndex(0)
    assert dialog.high_combo.currentData() - dialog.low_combo.currentData() == 12


# ---- l'ascolto

def test_every_change_enters_while_listening(dialog):
    dialog.listen()
    player = heard(dialog)
    assert len(player.samples) == dialog.recording.listener.frames
    for change in (lambda: dialog.amount.setValue(90), lambda: dialog.solo_buttons[BASS].click(), lambda: dialog.click_btn.click(),
                   lambda: dialog.side_buttons["both"].click(), lambda: dialog.side_buttons["recording"].click()):
        before, content = player.replaced, player.samples
        change()
        assert wait_for(lambda: player.replaced > before)
        assert heard(dialog) is player and not np.array_equal(player.samples, content)
    dialog.stop()
    assert not player.active and not dialog.is_listening()


def test_a_click_on_the_recording_listens_from_there(dialog):
    QTest.mouseClick(dialog.wave, Qt.LeftButton, pos=QPoint(dialog.wave.width() // 2, 20))
    player = heard(dialog)
    assert player.frame / player.samplerate == pytest.approx(8.0, abs=0.1)    # a meta' di otto battute da due secondi
    QTest.mouseClick(dialog.wave, Qt.LeftButton, pos=QPoint(dialog.wave.width() // 4, 20))
    assert heard(dialog).frame / player.samplerate == pytest.approx(4.0, abs=0.1)
    now = FakePlayer.made[-1]
    now.frame = int(17.0 * now.samplerate)                  # la pagina gira da sola, fino alle ultime otto battute
    assert wait_for(lambda: dialog.view.first == 5)
    dialog.bar_scroll.setValue(0)                           # chi guarda altrove ci resta
    now.frame += now.samplerate // 10
    assert wait_for(lambda: dialog.view.position > 17.05) and dialog.view.first == 0
    now.active = False                                      # arrivata in fondo
    assert wait_for(lambda: not dialog.is_listening())
    assert dialog.view.position == 0.0


def test_the_click_can_be_heard_before_the_analysis_is_ready(app, analysis, recording):
    analysis.gate = threading.Event()
    d = AudioSongDialog(None, player_class=FakePlayer)
    d.show()
    d.open_file(recording)
    assert wait_for(lambda: d.recording is not None)
    d.click_btn.click()
    heard(d)
    assert d.side() == "recording" and not d.side_buttons["song"].isEnabled()
    d.close_audio()
    assert d._analyzer is None or d._analyzer.isFinished()


# ---- il brano

def test_the_new_song_has_the_chosen_parts(dialog, made):
    dialog.part_checks[HARMONY].setChecked(False)
    combo = dialog.instrument_combos[BASS]
    combo.setCurrentIndex(combo.findData("Acoustic_Bass"))
    dialog._note_toggled((BASS, 0, 36), False)
    dialog.create_btn.click()
    project = made[0]
    assert [t.name for t in project.tracks] == ["Melodia", "Accompagnamento", "Basso", "Batteria"]
    assert project.name == "Prova in sala" and project.find_track("Basso").instrument_name == "Acoustic_Bass"
    assert project.find_track("Basso").text.startswith("16: 16r |")
    assert not dialog.isVisible()


def test_removing_a_note_does_not_change_the_other_volumes(dialog):
    volumes = [t.volume for t in dialog.project().tracks]
    for s in range(0, BARS * 16, 16):
        dialog._note_toggled((BASS, s, 36), False)
    assert [t.volume for t in dialog.project().tracks] == volumes


def test_every_instrument_of_the_lists_exists(dialog):
    from core.instruments import all_instruments, resolve_instrument_type
    for part, combo in dialog.instrument_combos.items():
        assert combo.currentData() == audio_song.DEFAULT_INSTRUMENTS[part]
        for i in range(combo.count()):
            name = combo.itemData(i)
            profile = all_instruments().get(name) or resolve_instrument_type(name, name)
            assert profile.is_percussion == (part == DRUMS) and profile.resolved, name
    assert dialog.instrument_combos[MELODY].count() > 120


def test_the_menu_opens_it_and_the_work_is_still_there_when_it_reopens(app, analysis, recording, monkeypatch):
    from gui.main_window import MainWindow
    w = MainWindow()
    monkeypatch.setattr(audio_song_dialog.QFileDialog, "getOpenFileName", lambda *_a, **_k: (recording, ""))
    w.audio_song()
    d = w._audio_song_dialog
    assert wait_for(lambda: d.analysis is not None)
    d._note_toggled((BASS, 0, 36), False)
    d.reject()
    assert not d.isVisible()
    w.audio_song()
    assert d is w._audio_song_dialog and d.isVisible() and d.choices.by_hand and len(analysis.asked) == 1
    before = len(w.project.tracks)
    d.create_btn.click()
    assert before != 5 and [t.name for t in w.project.tracks][:2] == ["Melodia", "Accompagnamento"] and w._dirty
    w._dirty = False
    w.close()
