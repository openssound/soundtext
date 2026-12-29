"""
Bilancia i volumi (core.auto_balance): i ruoli delle tracce (del brano generato o indovinati dalle note), i volumi che
portano ogni traccia al livello del suo ruolo rispetto alla melodia, la scrittura nei blocchi «Mixer» del testo, la prova
col suono vero (se c'e' un SoundFont), il motore del telefono e il bottone del computer con Annulla.
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import auto_balance as ab                         # noqa: E402
from core.project_io import parse_project_text                # noqa: E402

HAND = """ST: 2.6
Tempo: 100 BPM

Piano:
  4: [c*4 e*4 g*4] [c*4 e*4 g*4] [f*4 a*4 c*5] [g*4 b*4 d*5] |

Strings:
  1: [c*4 e*4 g*4] | [f*4 a*4 c*5] |

Bass:
  4: c*2 g*2 f*2 g*2 |

Flute:
  4: e*5 g*5 a*5 g*5 |

Drums:
  4: kick snare kick snare |
"""


def test_roles_of_a_hand_written_song_are_guessed_from_the_notes():
    project = parse_project_text(HAND, "x")
    assert ab.track_roles(project, HAND) == {"Drums": "drums", "Bass": "bass", "Flute": "melody", "Piano": "comp",
                                             "Strings": "pad"}


def test_roles_of_a_generated_song_are_its_parts():
    from core import quicksong as q
    song = q.quick_song({"genre": "disco", "seed": 11, "duration": 30})
    roles = ab.track_roles(parse_project_text(song["text"], "x"), song["text"])
    inst = song["choices"]["instruments"]
    assert roles[inst["melody"]] == "melody" and roles[inst["bass"]] == "bass" and roles["Drums"] == "drums"
    assert ab.quick_parts("// niente\nPiano:\n") is None


def _mean_offset(roles):
    return sum(ab.ROLE_OFFSETS[r] for r in roles.values()) / len(roles)


def test_volumes_bring_each_role_to_its_level_and_keep_the_song_as_loud():
    project = parse_project_text(HAND, "x")
    roles = ab.track_roles(project, HAND)
    # tutti allo stesso livello: ognuno va al suo ruolo, e nell'insieme il brano resta forte com'era
    volumes = ab.target_volumes(project, {name: -30.0 for name in roles}, roles)
    base = -_mean_offset(roles)
    for name, role in roles.items():
        assert volumes[name] == round(100 * 10 ** ((base + ab.ROLE_OFFSETS[role]) / ab.SLOPE_DB)), name
    # una melodia che copre tutti scende, non sono solo gli altri a salire
    right = {name: -30.0 + ab.ROLE_OFFSETS[role] for name, role in roles.items()}
    volumes = ab.target_volumes(project, {**right, "Flute": -22.0}, roles)
    assert volumes["Flute"] < 85 and all(100 < volumes[name] < 110 for name in roles if name != "Flute")
    # una traccia che non suona (None) non si tocca; il volume resta fra MIN_VOLUME e MAX_VOLUME
    loud = ab.target_volumes(project, {"Flute": -30.0, "Bass": None, "Strings": +200.0}, roles)
    assert "Bass" not in loud and loud["Strings"] == ab.MIN_VOLUME


def test_the_level_is_what_the_ear_hears():
    """Alla stessa energia un suono acuto (tromba, flauto) si sente piu' forte di uno grave: la pesatura K della norma BS.1770."""
    np = pytest.importorskip("numpy")
    for rate in (11025, 44100, 48000):
        t = np.arange(rate * 2) / rate
        low, mid, high = (ab.level_db(0.1 * np.sin(2 * np.pi * f * t), rate) for f in (60, 1000, 3000))
        assert abs(mid - (-23.0 + 0.7)) < 0.3, (rate, mid)
        assert 2.5 < high - mid < 3.8 and 1.0 < mid - low < 4.0, (rate, low, mid, high)


def test_volumes_are_written_in_the_mixer_blocks_without_touching_the_rest():
    text = HAND.replace("Drums:", "Mixer Piano:\n  volume: 100 pan: -20 mute: no solo: no\n\nDrums:")
    out = ab.set_volumes_in_text(text, {"Piano": 80, "Strings": 70})
    project = parse_project_text(out, "x")
    assert project.find_track("Piano").volume == 80 and project.find_track("Strings").volume == 70
    assert project.find_track("Piano").pan != 64                              # il resto del blocco resta
    assert out.replace("volume: 80", "volume: 100").replace("Mixer Strings:\n  volume: 70\n\n", "") == text
    # un nome con lo spazio («Guitar 1»): si cambia il suo blocco, non se ne aggiunge un altro
    spaced = "Mixer Guitar 1:\n  volume: 72 pan: 0 mute: no solo: no\n"
    assert ab.set_volumes_in_text(spaced, {"Guitar 1": 77}) == spaced.replace("72", "77")


def test_balancing_with_the_real_sound_reaches_the_targets():
    from core import quicksong as q
    song = q.quick_song({"genre": "pop", "seed": 11, "duration": 30})
    project = parse_project_text(song["text"], "x")
    try:
        ab.balance_project(project, song["text"])
        levels = ab.measure_levels(project, list(ab.track_roles(project, song["text"])))
    except RuntimeError as e:                                                 # niente SoundFont o fluidsynth
        pytest.skip(str(e))
    if not any(v is not None for v in levels.values()):
        pytest.skip("niente suono")
    roles = ab.track_roles(project, song["text"])
    melody = levels[song["choices"]["instruments"]["melody"]]
    for name, level in levels.items():
        if level is None or project.find_track(name).volume in (ab.MIN_VOLUME, ab.MAX_VOLUME):
            continue
        assert abs((level - melody) - ab.ROLE_OFFSETS[roles[name]]) < 1.5, (name, level - melody)


def test_phone_engine_gives_roles_and_writes_the_volumes():
    sys.path.insert(0, os.path.join(ROOT, "mobile"))
    try:
        import engine
    finally:
        sys.path.remove(os.path.join(ROOT, "mobile"))
    roles = engine.balance_roles(HAND)["roles"]
    assert roles["Strings"] == "pad"
    out = engine.balance_apply(HAND, {name: -30.0 for name in roles})
    assert out["changes"]["Strings"][0] == 100 and out["changes"]["Strings"][1] < 100
    assert parse_project_text(out["text"], "x").find_track("Strings").volume == out["changes"]["Strings"][1]


def test_the_balance_button_changes_the_volumes_and_undo_restores(monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from gui.main_window import MainWindow
    QApplication.instance() or QApplication([])
    win = MainWindow()
    win.project = parse_project_text(HAND, "x")
    win.refresh_mixer()
    win._mark_dirty()

    def fake_balance(project, text="", passes=2, stop_check=None):
        project.find_track("Strings").volume = 60
        return {"Strings": (100, 60)}
    monkeypatch.setattr(ab, "balance_project", fake_balance)
    assert win.balance_volumes() == {"Strings": (100, 60)}
    assert win.project.find_track("Strings").volume == 60
    assert win.master_strip.balance_btn is not None
    win.undo()
    assert win.project.find_track("Strings").volume == 100
    win._dirty = False                                  # niente domanda «salvare?» alla chiusura
    win.close()


def test_mobile_mixer_sets_one_track_volume_by_hand():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mobile"))
    import engine
    info = engine.Engine().load(HAND)
    assert all("volume" in t for t in info["tracks"])
    name = info["tracks"][0]["name"]
    text = engine.set_track_volume(HAND, name, 150)["text"]
    assert engine.Engine().load(text)["tracks"][0]["volume"] == 150
    assert engine.Engine().load(engine.set_track_volume(HAND, name, 900)["text"])["tracks"][0]["volume"] == 200


def test_a_track_that_cannot_reach_its_level_brings_the_others_down():
    """Il contrabbasso campionato restava a 200 e sotto di 8 dB: la tromba, mai abbassata, sporgeva su tutto."""
    project = parse_project_text(HAND, "x")
    roles = ab.track_roles(project, HAND)
    project.find_track("Bass").volume = ab.MAX_VOLUME
    right = {name: -30.0 + ab.ROLE_OFFSETS[role] for name, role in roles.items()}
    volumes = ab.target_volumes(project, {**right, "Bass": right["Bass"] - 8}, roles)      # vorrebbe 8 dB oltre il massimo
    assert volumes["Bass"] == ab.MAX_VOLUME
    for name in ("Flute", "Strings", "Piano"):
        assert volumes[name] == round(100 * 10 ** (-8 / ab.SLOPE_DB)), name
    # irraggiungibile: non si ammutolisce il brano
    far = ab.target_volumes(project, {**right, "Bass": right["Bass"] - 60}, roles)
    assert far["Flute"] == round(100 * 10 ** ((-60 / len(roles) - ab.MAX_CUT_DB) / ab.SLOPE_DB))
