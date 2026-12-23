"""
Test dei commenti fuori dal testo delle tracce (Project.comments): aprire e
salvare un brano non li perde.

Esecuzione:
    python3 -m pytest tests/test_comments_kept.py -v
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import glob
import os

import pytest

from core.project_io import EXAMPLES_DIR, parse_project_text, project_to_text

SONG = """\
// Il mio brano
//   seconda riga, rientrata
//

// altro paragrafo

ST: 2.6
Tempo: 90 BPM
// la metrica
Metrica: 4/4

// ---- i pattern

Pattern %Giro:
  // nel corpo
  4: c d e f |

// il piano
Piano:
  4: c d e f | // dentro la traccia
  // riga sua
  4: g a b c |

Traccia Basso [Bass]:
  4: c*2 d e f |

// ---- mixer
Mixer Piano:
  volume: 100 pan: 0 mute: no solo: no

Mixer Basso:
  // piu' basso
  volume: 70 pan: 0 mute: no solo: no

// fine
"""


def _comments(text):
    return [line.strip() for line in text.splitlines() if line.strip().startswith("//")]


def test_comments_stay_near_their_block():
    text = project_to_text(parse_project_text(SONG))
    assert sorted(_comments(text)) == sorted(_comments(SONG))
    assert text.startswith("// Il mio brano\n//   seconda riga, rientrata\n//\n\n// altro paragrafo\n\n// la metrica\nST: ")
    assert "// il piano\nPiano:\n" in text and "// ---- i pattern\n\n// nel corpo\nPattern %Giro:\n" in text
    # il mixer del Piano ha i valori di partenza e non si scrive: il suo titolo passa al primo che c'e'
    assert "// ---- mixer\n// piu' basso\nMixer Basso:\n" in text
    assert text.endswith("\n\n// fine\n")
    assert project_to_text(parse_project_text(text)) == text


def test_comments_change_nothing_else():
    bare = "\n".join(line for line in SONG.splitlines() if not line.startswith("//") and line != "  // nel corpo")
    a, b = parse_project_text(SONG), parse_project_text(bare)
    assert a.comments and not a.skipped_lines
    a.comments.clear()
    b.comments.clear()
    assert project_to_text(a) == project_to_text(b)


def test_comments_follow_a_rename_and_survive_a_removal():
    project = parse_project_text(SONG)
    project.update_track("Piano", "Tastiera", "Piano")
    project.rename_pattern("Giro", "Vamp")
    text = project_to_text(project)
    assert "// il piano\nTraccia Tastiera [Piano]:\n" in text and "// nel corpo\nPattern %Vamp:\n" in text
    project.remove_track("Tastiera")
    del project.patterns["Vamp"]
    text = project_to_text(project)
    assert "// il piano" in text and "// nel corpo" in text
    assert project_to_text(parse_project_text(text)) == text


def test_file_with_only_comments_after_the_header():
    text = project_to_text(parse_project_text("Tempo: 90 BPM\n\n// da scrivere\n"))
    assert _comments(text) == ["// da scrivere"]


@pytest.mark.parametrize("path", sorted(glob.glob(os.path.join(EXAMPLES_DIR, "*.st"))), ids=os.path.basename)
def test_examples_keep_their_comments(path):
    with open(path, encoding="utf-8") as f:
        original = f.read()
    saved = project_to_text(parse_project_text(original))
    assert sorted(_comments(saved)) == sorted(_comments(original))
    assert saved.split("ST:")[0] == original.split("ST:")[0]            # la descrizione in cima, tale e quale
    assert project_to_text(parse_project_text(saved)) == saved
