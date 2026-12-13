"""«Genera riff/melodia» su tutto il brano (core.section_track e la finestra): un box per sezione."""

import _config_isolation  # noqa: F401
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication            # noqa: E402

from core.project_io import parse_project_text          # noqa: E402

SONG = """ST: 2.13
Tempo: 100 BPM
Metrica: 4/4
Tonalita: C

Piano:

Box Piano "Intro" |0:
  4: 4C 4G |

Box Piano "Strofa" |8:
  4: 4C 4Am 4F 4G |

Box Piano "Ritornello" |24:
  4: 4F 4G 4C 4Am |

Box Piano "Strofa 2" |40:
  4: 4C 4Am 4F 4G |

Box Piano "Ritornello" |56:
  4: 4F 4G 4C 4Am |
"""


def _dialog(project, name="Tromba"):
    from gui.rhythm_generate_dialog import MelodyGenerateDialog
    return MelodyGenerateDialog(None, project, "Trumpet", "prova", [("Piano", project.get_track("Piano").text)],
                                polyphonic=False, default_octave=5, range_low=52, range_high=82,
                                default_bars=4, track_name=name)


def test_the_whole_track_follows_the_sections():
    QApplication.instance() or QApplication([])
    project = parse_project_text(SONG, "x")
    dlg = _dialog(project)
    assert dlg.song_check.isEnabled() and dlg.song_check.isChecked() and not dlg.bars_spin.isEnabled()
    assert dlg.style_combo.currentData() == "melody_period"
    dlg.compact_check.setChecked(False)
    dlg.accept()
    assert [(n, s) for n, s, _t in dlg.sections] == [("Intro", 0.0), ("Strofa", 8.0), ("Ritornello", 24.0),
                                                     ("Strofa 2", 40.0), ("Ritornello", 56.0)]
    texts = [t for _n, _s, t in dlg.sections]
    assert texts[1] == texts[3] and texts[2] == texts[4] and texts[1] != texts[2]      # le sezioni tornano uguali
    from core.arrangement import clip_duration_beats
    assert [clip_duration_beats(t, {}, 5, meter=project.meter()) for t in texts] == [8, 16, 16, 16, 16]


def test_without_sections_or_on_a_written_track_one_piece_as_before():
    QApplication.instance() or QApplication([])
    plain = parse_project_text("Tempo: 100 BPM\n\nPiano:\n  4: 4C 4Am 4F 4G |\n", "x")
    dlg = _dialog(plain)
    assert not dlg.song_check.isEnabled() and dlg.bars_spin.isEnabled()
    written = parse_project_text(SONG + "\nTrumpet:\n  4: c d e f |\n", "x")
    dlg = _dialog(written, "Trumpet")
    assert not dlg.song_check.isEnabled()
    dlg.accept()
    assert dlg.sections is None and dlg.result_text()
