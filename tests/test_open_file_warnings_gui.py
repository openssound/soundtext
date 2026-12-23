"""
Test GUI (PySide6, offscreen) dell'apertura di file con righe che SoundText
non riconosce: gli avvisi si vedono, un .txt qualunque non resta legato al
progetto e Salva chiede conferma prima di sovrascrivere un file di cui delle
righe sono state saltate.

Esecuzione:
    python3 -m pytest tests/test_open_file_warnings_gui.py -v
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import glob
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from core.project_io import EXAMPLES_DIR, load_project_file, parse_project_text
from gui.main_window import MainWindow

_app = QApplication.instance() or QApplication([])

BLANK_LINE = "Piano:\n  4: c d e f |\n\n  4: g a b c*5 |\n"


@pytest.fixture
def shown(monkeypatch):
    """I testi degli avvisi mostrati, senza finestre che aspettano."""
    texts = []

    def fake(_parent, _title, text, *a, **k):
        texts.append(text)
        return QMessageBox.Ok

    for name in ("information", "warning", "critical"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(fake))
    monkeypatch.setattr(QMessageBox, "exec", lambda self: texts.append(self.text()) or QMessageBox.Ok)
    return texts


def _open(tmp_path, text, name="brano.st"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    w = MainWindow()
    assert w.open_path(str(path), ask_to_save=False)
    return w, path


# ------------------------------------------------------------ lettura

def test_reader_reports_lines_after_a_blank_line():
    project = parse_project_text(BLANK_LINE)
    assert project.file_recognized
    assert project.skipped_lines == [(4, "4: g a b c*5 |")]


def test_reader_reports_unknown_header_and_box_without_track():
    project = parse_project_text('Pianoo:\n  4: c d |\n\nPiano:\n  4: c |\n\nBox Basso "a" |0:\n  4: e |\n')
    assert [line for line, _text in project.skipped_lines] == [1, 2, 7]


def test_comments_are_not_reported_and_empty_file_is_a_project():
    assert parse_project_text("// nota\n\nPiano:\n  4: c |\n").skipped_lines == []
    assert parse_project_text("").file_recognized
    assert not parse_project_text("Lista:\npane\nlatte\n").file_recognized


def test_examples_have_no_skipped_lines():
    for path in glob.glob(os.path.join(EXAMPLES_DIR, "*.st")):
        project = load_project_file(path)
        assert project.file_recognized and not project.skipped_lines, path


def test_bom_does_not_hide_the_first_line(tmp_path):
    path = tmp_path / "blocco_note.st"
    path.write_bytes(b"\xef\xbb\xbfTempo: 90 BPM\r\n\r\nPiano:\r\n  4: c |\r\n")
    project = load_project_file(str(path))
    assert project.tempo_bpm == 90 and not project.skipped_lines


# ------------------------------------------------------------ finestra

def test_any_txt_opens_untitled_and_is_not_overwritten(tmp_path, monkeypatch, shown):
    text = "Lista della spesa\npane\nlatte\n"
    w, path = _open(tmp_path, text, "spesa.txt")
    assert w.current_path is None
    assert len(shown) == 1 and "spesa.txt" in shown[0]
    asked = []
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: asked.append(1) or ("", "")))
    w.save_project()
    assert asked and path.read_text(encoding="utf-8") == text


def test_only_a_misspelled_track_suggests_the_name(tmp_path, shown):
    w, _path = _open(tmp_path, "Pianoo:\n  4: c d e f |\n")
    assert w.current_path is None
    assert len(shown) == 1 and "«piano»" in shown[0]


def test_skipped_lines_are_shown_and_save_asks(tmp_path, monkeypatch, shown):
    w, path = _open(tmp_path, BLANK_LINE)
    assert w.current_path == str(path)
    assert len(shown) == 1 and "g a b c*5" in shown[0]

    monkeypatch.setattr(w, "_ask_overwrite_skipped", lambda: "")
    w._mark_dirty()
    w.save_project()
    assert w._dirty and path.read_text(encoding="utf-8") == BLANK_LINE

    copy = tmp_path / "copia.st"
    monkeypatch.setattr(w, "_ask_overwrite_skipped", lambda: "save_as")
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(copy), "")))
    w.save_project()
    assert copy.exists() and path.read_text(encoding="utf-8") == BLANK_LINE
    # la copia e' completa: Salva non chiede piu' niente
    monkeypatch.setattr(w, "_ask_overwrite_skipped", lambda: pytest.fail("domanda di troppo"))
    w.save_project()


def test_overwrite_saves_and_asks_only_once(tmp_path, monkeypatch, shown):
    w, path = _open(tmp_path, BLANK_LINE)
    asked = []
    monkeypatch.setattr(w, "_ask_overwrite_skipped", lambda: asked.append(1) or "overwrite")
    w.save_project()
    w.save_project()
    assert asked == [1] and path.read_text(encoding="utf-8") != BLANK_LINE


def test_closing_the_question_does_not_save(tmp_path, shown):
    w, path = _open(tmp_path, BLANK_LINE)
    assert w._ask_overwrite_skipped() == ""       # nessun pulsante premuto


def test_unknown_instrument_is_shown_without_blocking_save(tmp_path, monkeypatch, shown):
    w, _path = _open(tmp_path, "Traccia X [Flautoo]:\n  4: c |\n")
    assert len(shown) == 1 and "Flautoo" in shown[0]
    monkeypatch.setattr(w, "_ask_overwrite_skipped", lambda: pytest.fail("domanda di troppo"))
    w.save_project()


def test_good_file_opens_without_messages(tmp_path, shown):
    _open(tmp_path, "Tempo: 90 BPM\n\nPiano:\n  4: c d e f |\n")
    assert shown == []


def test_recovered_copy_still_asks_before_overwriting(tmp_path, shown):
    w, path = _open(tmp_path, BLANK_LINE)
    project = w.project

    class Candidate:
        original_path = str(path)

        def load(self):
            return project

        def discard(self):
            pass

    w._dirty = False
    assert w.autosave.recover(Candidate())
    assert w.current_path == str(path) and w._file_has_skipped_lines


@pytest.mark.parametrize("header, tempo", [("Tempo: 0 BPM", 120), ("Tempo: 3 BPM", 120), ("Tempo: 1000 BPM", 120),
                                           ("Tempo: 90 BPM\nTempo: 1: 100, 2: 0", 90)])
def test_impossible_tempo_is_skipped_and_told(tmp_path, monkeypatch, shown, header, tempo):
    from core.midi_export import export_project_to_midi
    w, path = _open(tmp_path, f"{header}\n\nPiano:\n  4: c d e f | g a b c |\n")
    assert w.project.tempo_bpm == tempo and not w.project.tempo_changes
    line = header.count("\n") + 1
    assert [n for n, _text in w.project.skipped_lines] == [line]
    assert len(shown) == 1 and f"Riga {line}: " in shown[0] and "BPM non è possibile, va da 4 a 999" in shown[0]
    export_project_to_midi(w.project, str(tmp_path / "x.mid"))
    asked = []
    monkeypatch.setattr(w, "_ask_overwrite_skipped", lambda: asked.append(1) or "")
    w.save_project()                                    # la riga saltata non si perde senza chiedere
    assert asked and header in path.read_text(encoding="utf-8")


def test_possible_tempos_open_without_messages(tmp_path, shown):
    for header in ("Tempo: 4 BPM", "Tempo: 101.4 BPM", "Tempo: 999 BPM", "Tempo: 1: 60, 2: 999"):
        assert not parse_project_text(f"{header}\n\nPiano:\n  4: c d e f |\n").file_warnings, header


def test_very_slow_tempo_inside_a_track_can_be_exported(tmp_path):
    from core.midi_export import export_project_to_midi
    project = parse_project_text("Tempo: 90 BPM\n\nPiano:\n  4: c d e f | tempo=1 g a b c |\n")
    export_project_to_midi(project, str(tmp_path / "x.mid"))
    assert (tmp_path / "x.mid").stat().st_size > 0


@pytest.mark.parametrize("encoding", ["latin-1", "utf-16"])
def test_file_not_in_utf8_is_explained(tmp_path, shown, encoding):
    path = tmp_path / "vecchio.st"
    data = "Titolo: Perché\nTempo: 90 BPM\n\nPiano:\n  4: c d e f |\n".encode(encoding)
    path.write_bytes(data)
    w = MainWindow()
    assert not w.open_path(str(path), ask_to_save=False)
    assert len(shown) == 1 and "«vecchio.st»" in shown[0] and "UTF-8" in shown[0] and "codec" not in shown[0]
    assert w.current_path is None and path.read_bytes() == data
