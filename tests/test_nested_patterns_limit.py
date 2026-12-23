"""
Test dei pattern annidati (core._st): un brano che svolto avrebbe milioni di
note da' un messaggio, invece di fermare il programma.

Esecuzione:
    python3 -m pytest tests/test_nested_patterns_limit.py -v
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import os
import subprocess
import sys
import textwrap
import time

import pytest

from core import _st
from core.notation import NotationError, expand_patterns, tokenize, validate_track_text
from core.project_io import parse_project_text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def nested(levels, calls=4, header="ST: 2.12\n"):
    text = f"{header}Tempo: 90 BPM\n\nPattern %P0:\n  4: c\n\n"
    for i in range(1, levels + 1):
        text += f"Pattern %P{i}:\n  " + f"%P{i - 1} " * calls + "\n\n"
    return text + f"Piano:\n  %P{levels}\n"


def _env():
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([ROOT, os.path.join(ROOT, "tests")]), "PYTHONIOENCODING": "utf-8",
           "QT_QPA_PLATFORM": "offscreen"}
    env.pop("PYTEST_XDIST_WORKER", None)
    return env


def _run(code, *args, timeout=60):
    """In un processo a parte: se il limite non funzionasse, il test fallirebbe invece di non finire mai."""
    out = subprocess.run([sys.executable, "-c", code, *args], env=_env(), capture_output=True, encoding="utf-8", timeout=timeout)
    assert out.returncode == 0, out.stderr
    return out.stdout


@pytest.mark.parametrize("header", ["ST: 2.12\n", ""], ids=["nuovo", "prima della 2.12"])
def test_deep_nesting_is_refused_with_a_message(tmp_path, header):
    path = tmp_path / "x.st"
    path.write_text(nested(14, header=header), encoding="utf-8")
    out = _run("import sys\nimport _config_isolation\nfrom core.project_io import load_project_file\n"
               "p = load_project_file(sys.argv[1])\n"
               "try:\n    p.tracks[0].parsed_events(p.patterns)\n"
               "except Exception as e:\n    print(e)\n", str(path))
    assert "troppe note" in out and "60000" in out


def test_window_opens_a_song_with_too_many_notes(tmp_path):
    """Si aspetta che la finestra arrivi in fondo ("FINE"), non che il processo si chiuda: su Windows la chiusura brusca
    di un processo con Qt Multimedia puo' restare appesa, e qui non interessa. Se non arriva in fondo, il test mostra
    dove si e' fermata."""
    path = tmp_path / "x.st"
    path.write_text(nested(14), encoding="utf-8")
    code = """
        import faulthandler, sys
        faulthandler.dump_traceback_later(50)
        import _config_isolation
        from PySide6.QtWidgets import QApplication, QMessageBox
        app = QApplication([])
        QMessageBox.exec = lambda self: 0
        for name in ("critical", "warning", "information"):
            setattr(QMessageBox, name, staticmethod(lambda *a, **k: print("MSG", a[2], flush=True)))
        from gui.main_window import MainWindow
        w = MainWindow()
        print("CREATA", flush=True)
        print("APERTO", w.open_path(sys.argv[1], ask_to_save=False), len(w.project.patterns), flush=True)
        for _ in range(20):
            app.processEvents()
        w.show()
        app.processEvents()
        w.autosave.close()
        print("FINE", flush=True)
    """
    log = tmp_path / "log.txt"
    with open(log, "wb") as f:
        child = subprocess.Popen([sys.executable, "-c", textwrap.dedent(code), str(path)], env=_env(), stdout=f, stderr=f)
        try:
            end = time.monotonic() + 60
            while time.monotonic() < end and child.poll() is None and b"FINE" not in log.read_bytes():
                time.sleep(0.1)
        finally:
            child.kill()
            child.wait(30)
    out = log.read_text(encoding="utf-8", errors="replace")
    assert "APERTO True 15" in out and "FINE" in out, out


@pytest.mark.parametrize("text", ["1000(1000(1000(c)))", "99999999(c)", "{ 4: c ; 99999999(d) }", "99999999%A", "99999999%A.retro"])
def test_huge_repeats_are_refused(text):
    project = parse_project_text("ST: 2.12\nPattern %A:\n  4: c d\n\nPiano:\n  4: c |\n")
    ok, message = validate_track_text(text, project.patterns)
    assert not ok and "troppe note" in message


def test_the_count_is_the_real_length():
    project = parse_project_text("ST: 2.12\nPattern %A:\n  4: c d e f\n\nPattern %B:\n  2%A 3(c %A) %A+2\n\nPiano:\n  4: c |\n")
    for text in ("%A", "%B 5%B", "4: c d 7(e f)", "2(%B 3(c)) r"):
        tokens = tokenize(text)
        real = len(expand_patterns(tokens, project.patterns))
        assert real * 0.6 <= _st._expanded_length(tokens, project.patterns, None, {}) <= real, text


def test_normal_nesting_and_long_plain_text_are_not_touched():
    project = parse_project_text(nested(5))
    assert len(project.tracks[0].parsed_events(project.patterns)) == 4 ** 5
    tokens = ["c"] * (_st.MAX_EXPANDED_TOKENS + 1)         # scritto per esteso (un MIDI importato): nessun limite
    assert len(expand_patterns(tokens, {})) == len(tokens)


def test_a_cycle_keeps_its_own_message():
    project = parse_project_text("ST: 2.12\nPattern %A:\n  c %B %B\n\nPattern %B:\n  %A %A\n\nPiano:\n  %A\n")
    with pytest.raises(NotationError, match="ciclico"):
        expand_patterns(["%A"], project.patterns)


def test_expanding_in_the_text_is_refused_too():
    out = _run("import sys\nimport _config_isolation\nfrom core.arrangement import expand_pattern_refs_text\n"
               "from core.project_io import parse_project_text\nfrom core.reorganize import expand_patterns_for_project\n"
               "p = parse_project_text(sys.argv[1])\ntext = p.tracks[0].text\n"
               "assert expand_pattern_refs_text(text, p.patterns, 4) == text\n"
               "try:\n    expand_patterns_for_project(p)\nexcept ValueError as e:\n    print(e)\n"
               "assert p.tracks[0].text == text and len(p.patterns) == 15\n", nested(14))
    assert "troppe note" in out
