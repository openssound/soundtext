"""«Nuovo brano in 60 secondi» sul computer (gui.quick_song_dialog, core.quicksong): la finestra compone, ascolta e, con
Crea il brano, il brano diventa il progetto (da salvare)."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")


@pytest.fixture
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _dialog(app, monkeypatch):
    from gui.quick_song_dialog import QuickSongDialog
    dlg = QuickSongDialog()
    monkeypatch.setattr(dlg._playback, "play", lambda project, *a, **k: setattr(dlg, "played", project))
    monkeypatch.setattr(dlg._playback, "stop", lambda *a, **k: None)
    return dlg


def test_the_dialog_lists_every_genre_and_only_the_moods_of_the_genre(app, monkeypatch):
    from core.quicksong import GENRES, GENRES_DATA
    dlg = _dialog(app, monkeypatch)
    assert dlg.genre_list.count() == len(GENRES) == 57
    for row in (0, 4, 24):
        dlg.genre_list.setCurrentRow(row)
        genre = GENRES[row]
        assert [dlg.mood_combo.itemData(i) for i in range(dlg.mood_combo.count())] == list(GENRES_DATA[genre]["moods"])
    assert dlg.duration_combo.currentData() == 60
    assert not dlg.buttons.button(dlg.buttons.StandardButton.Ok).isEnabled()           # niente da creare prima di comporre


def test_compose_makes_a_valid_song_and_listens_to_it(app, monkeypatch):
    dlg = _dialog(app, monkeypatch)
    dlg.genre_list.setCurrentRow(4)
    dlg.duration_combo.setCurrentIndex(0)                                              # 15 secondi
    dlg.compose()
    assert dlg.song and dlg.song["genre"] == "jazz" and dlg.song["text"].startswith("//")
    assert dlg.played is not None and dlg.played.tracks
    assert dlg.buttons.button(dlg.buttons.StandardButton.Ok).isEnabled()
    assert "BPM" in dlg.summary.text() and str(dlg.song["seed"]) in dlg.summary.text()


def test_details_and_seed_give_the_same_song(app, monkeypatch):
    dlg = _dialog(app, monkeypatch)
    dlg.detail_check.setChecked(True)
    dlg.seed_spin.setValue(12345)
    dlg.key_combo.setCurrentIndex(dlg.key_combo.findData("Am"))
    dlg.bpm_spin.setValue(90)
    dlg.duration_combo.setCurrentIndex(0)
    dlg.compose(listen=False)
    first = dlg.song
    dlg.compose(listen=False)
    assert dlg.song["text"] == first["text"] and first["key"] == "Am" and first["bpm"] == 90
    dlg.chords_edit.setText("Dm G C")
    dlg.compose(listen=False)
    assert dlg.song["text"] != first["text"]


def test_another_and_surprise_change_the_song_and_the_menu_command_replaces_the_project(app, monkeypatch):
    from PySide6.QtWidgets import QDialog
    from gui.main_window import MainWindow
    from gui.quick_song_dialog import QuickSongDialog
    monkeypatch.setattr(QuickSongDialog, "_listen", lambda self: None)
    dlg = QuickSongDialog()
    dlg.duration_combo.setCurrentIndex(0)
    dlg.compose(listen=False)
    seed = dlg.song["seed"]
    dlg._another()
    assert dlg.song["seed"] != seed
    dlg._surprise()
    assert dlg.song is not None and dlg.song["seconds"] > 0

    w = MainWindow()

    def fake_exec(d):
        d.genre_list.setCurrentRow(1)
        d.duration_combo.setCurrentIndex(0)
        d.compose(listen=False)
        d.accept()
        return QDialog.Accepted

    monkeypatch.setattr(QuickSongDialog, "exec", fake_exec)
    monkeypatch.setattr(QuickSongDialog, "_listen", lambda self: None)
    w.new_quick_song()
    assert w._quick_song_dialog.song["genre"] == "rock"
    assert len(w.project.tracks) >= 4 and w.project.name == w._quick_song_dialog.song["name"]
    assert any(t.clips for t in w.project.tracks)                                    # box, uno per sezione
    assert w._dirty                                                                  # un brano nuovo da salvare


def test_daily_button_composes_todays_song(app, monkeypatch):
    """«Brano del giorno»: il dialogo compone con le scelte e il seme di oggi, qualunque cosa ci sia nei dettagli."""
    from core.quicksong import quick_daily
    dlg = _dialog(app, monkeypatch)
    dlg.detail_check.setChecked(True)
    dlg.density.setValue(100)
    seen = []
    # sulla classe: rimesso a posto sulla finestra, resterebbe un metodo che la tiene in vita (un ciclo)
    monkeypatch.setattr(type(dlg), "compose", lambda self, listen=True: seen.append(self.options()))
    dlg._daily()
    daily = quick_daily()
    assert seen == [{"genre": daily["genre"], "mood": daily["mood"], "duration": 60, "seed": daily["seed"]}]
    assert dlg._daily_seed is None


def test_arrange_dialog_lists_every_section_and_says_where_the_chords_are_missing(app):
    from core.project_io import parse_project_text
    from core.quicksong import quick_song
    from gui.arrange_dialog import ArrangeDialog
    made = quick_song({"genre": "pop", "mood": "allegra", "duration": 60, "seed": 3, "variety": 0})
    project = parse_project_text(made["text"], made["name"])
    dlg = ArrangeDialog(None, project)
    names = [dlg.table.item(r, 0).text() for r in range(dlg.table.rowCount())]
    assert names == [s["name"] for s in made["sections"]]                                   # tutte, anche l'Intro
    assert dlg.table.item(0, 3).text() == "senza accordi" and dlg.table.item(names.index("Ritornello"), 3).text() == "della traccia scelta"
    dlg.accept()
    assert dlg.parts() and dlg.parts()["drums"]


def test_the_code_of_a_song_remakes_it_and_one_number_can_be_changed(app, monkeypatch):
    from core import varianti
    from core.quicksong import GENRES
    dlg = _dialog(app, monkeypatch)
    dlg.genre_list.setCurrentRow(GENRES.index("pop"))
    dlg.duration_combo.setCurrentIndex(0)
    assert [s.maximum() for s in dlg.variant_spins] == list(varianti.counts("pop")) and not dlg.recall_btn.isEnabled()
    monkeypatch.setattr(varianti, "choose", lambda genre, wanted, seed, _real=varianti.choose: (1, 2, 3, 1, 4) if wanted == "new" else _real(genre, wanted, seed))
    monkeypatch.setattr("random.randrange", lambda *_a: 12345)                         # un brano nuovo: anche i cinque numeri a caso
    dlg.compose()
    first = dlg.song
    assert first["code"] == "12345-1-2-3-1-4" and first["code"] in dlg.summary.text()
    dlg.detail_check.setChecked(True)                                                  # composto a Dettagli chiusi, ripreso aprendoli
    dlg.recall_btn.click()
    assert dlg.seed_spin.value() == 12345 and [s.value() for s in dlg.variant_spins] == [1, 2, 3, 1, 4]
    dlg.compose()
    assert dlg.song["text"] == first["text"]
    dlg.variant_spins[2].setValue(0)                                                   # cambia la sola batteria
    dlg.compose()
    assert dlg.song["code"] == "12345-1-2-0-1-4" and dlg.song["text"] != first["text"]
    dlg.genre_list.setCurrentRow(GENRES.index("corale"))                               # un genere senza batteria: quel numero non c'e'
    assert not dlg.variant_spins[2].isEnabled() and dlg.variant_spins[2].value() == 0


def test_the_bar_follows_the_song_and_jumps_to_a_bar(app, monkeypatch):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    dlg = _dialog(app, monkeypatch)
    calls, where, playing = [], [None], [True]
    monkeypatch.setattr(dlg._playback, "play", lambda project, *a, **k: calls.append(k))
    monkeypatch.setattr(dlg._playback, "is_playing", lambda: playing[0])
    monkeypatch.setattr(dlg._playback, "position_seconds", lambda: where[0])
    bar = dlg.position
    assert not bar.isEnabled()
    dlg.duration_combo.setCurrentIndex(dlg.duration_combo.findData(60))
    dlg.compose()
    song = dlg.song
    bars = sum(s["bars"] for s in song["sections"])
    bar.refresh()
    assert bar.isEnabled() and "/" not in bar.label.text() and bar.slider.value() == 0             # l'audio non e' ancora partito
    second = song["sections"][1]
    beats = bar._bar_beats * second["start_bar"]
    from core.tempo_map import seconds_for_beats
    where[0] = seconds_for_beats(bar._tempo_map, beats) + 0.05
    bar.refresh()
    assert second["name"] in bar.label.text() and f"{second['start_bar'] + 1} di {bars}" in bar.label.text()
    assert 0 < bar.slider.value() < 1000 and len(calls) == 1                                       # avanzare non e' un salto
    dlg.show()
    QTest.mouseClick(bar.slider, Qt.LeftButton, pos=QPoint(bar.slider.width() * 3 // 4, bar.slider.height() // 2))
    assert len(calls) == 2 and calls[1]["start_offset_beats"] % bar._bar_beats == 0
    assert 0.65 * bar._total < calls[1]["start_offset_beats"] < 0.8 * bar._total
    where[0] = None                                                                                 # senza streaming: il cronometro parte con l'audio
    assert bar.beat() is None
    calls[1]["on_audio_started"]()
    calls[0]["on_audio_started"]()                                                                  # l'ascolto di prima non conta piu'
    assert calls[1]["start_offset_beats"] <= bar.beat() < calls[1]["start_offset_beats"] + 2
    playing[0] = False
    bar.refresh()
    assert bar.slider.value() == 0 and bar.label.text().startswith("0:00 / ")
    dlg.done(0)
    assert not bar.isEnabled()
