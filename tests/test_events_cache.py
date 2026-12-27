"""Le note di una traccia si leggono una volta sola finche' non cambia niente (core.events_cache): qualunque modifica che le
cambia si deve sentire subito, e chi modifica gli eventi ricevuti non tocca quelli degli altri.

    python3 -m pytest tests/test_events_cache.py -v
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import glob
import os

import pytest

from core import events_cache, model
from core.instruments import InstrumentProfile
from core.midi_export import export_project_to_midi
from core.model import Project
from core.notation import parse_track_text
from core.project_io import load_project_file

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(autouse=True)
def _empty():
    events_cache.clear_caches()
    yield
    events_cache.clear_caches()


def _song(text="4: c [e g] %A bar=3 %A.step(1) C"):
    project = Project(name="Prova", key="C")
    project.add_pattern("A", "8: d e")
    return project, project.add_track("P", "Piano", text)


def _read(project, track):
    return track.parsed_events(project.patterns, meter=project.meter())


def _fresh(project, track):
    instrument = track.instrument
    return parse_track_text(track.text, project.patterns, default_octave=instrument.default_octave, meter=project.meter(),
                            instrument=instrument)


def test_a_track_is_read_once(monkeypatch):
    project, track = _song()
    reads = []
    monkeypatch.setattr(model, "parse_track_text", lambda *a, **k: reads.append(1) or parse_track_text(*a, **k))
    first = _read(project, track)
    assert _read(project, track) == first == _fresh(project, track) and len(reads) == 1


@pytest.mark.parametrize("change", [
    lambda p, t: setattr(t, "text", t.text + " a"),
    lambda p, t: setattr(p.patterns["A"], "tokens", ["4:", "f"]),
    lambda p, t: p.patterns["A"].tokens.append("a"),
    lambda p, t: setattr(p, "time_sig", "3/4"),
    lambda p, t: p.metrica_changes.extend([(1, "5/4"), (2, "4/4")]),
    lambda p, t: setattr(p, "pickup", 1.0),
    lambda p, t: setattr(p, "key", "Eb"),
    lambda p, t: p.key_changes.append((1, "Ab")),
    lambda p, t: setattr(t, "instrument_name", "Bass"),
    lambda p, t: setattr(t, "instrument_def", InstrumentProfile("Piano", 0, default_octave=2)),
])
def test_every_change_is_heard(change):
    project, track = _song()
    before = _read(project, track)
    change(project, track)
    after = _read(project, track)
    assert after == _fresh(project, track) and after != before


def test_changing_the_events_does_not_change_the_next_ones():
    project, track = _song()
    expected = _fresh(project, track)
    for _ in range(3):
        events = _read(project, track)
        assert events == expected
        for event in events:
            event.start += 1
            for item in event.items or []:
                item["octave"] = 0
        events.clear()


def test_a_song_that_calls_a_midi_file_is_read_every_time(monkeypatch):
    project, track = _song("4: c")
    reads = []
    monkeypatch.setattr(model, "parse_track_text", lambda *a, **k: reads.append(1) or [])
    track.text = "&Batteria"
    _read(project, track), _read(project, track)
    track.text = "%A"
    project.patterns["A"].tokens = ["&Batteria"]
    _read(project, track), _read(project, track)
    assert len(reads) == 4


def test_the_memory_has_a_limit(monkeypatch):
    monkeypatch.setattr(events_cache, "MAX_EVENTS", 40)
    project, track = _song()
    for n in range(1, 30):
        track.text = "4: " + "c " * (n % 9 + 1) + f"vol={n}"
        assert _read(project, track) == _fresh(project, track)
        assert events_cache._store.count == sum(map(len, events_cache._store.known.values())) <= 40


def test_a_busy_memory_never_makes_anyone_wait():
    project, track = _song()
    expected = _read(project, track)
    with events_cache._store.lock:              # un altro thread la sta usando
        assert _read(project, track) == expected
        track.text += " a"
        assert _read(project, track) == _fresh(project, track)
        events_cache.clear_caches()
    assert _read(project, track) == _fresh(project, track)


def test_many_threads_read_together():
    from concurrent.futures import ThreadPoolExecutor
    project, track = _song()
    texts = [f"4: c d %A vol={n}" for n in range(12)] * 20
    expected = {}
    for text in texts[:12]:
        track.text = text
        expected[text] = _fresh(project, track)

    def read(text):
        return _read(project, model.Track("P", "Piano", text)) == expected[text]
    with ThreadPoolExecutor(8) as pool:
        assert all(pool.map(read, texts))


@pytest.mark.parametrize("path", sorted(glob.glob(os.path.join(ROOT, "examples", "*.st"))), ids=os.path.basename)
def test_the_examples_export_the_same_midi(tmp_path, path):
    """La seconda volta le note arrivano dalla memoria: il file deve essere identico."""
    project = load_project_file(path)
    files = []
    for _ in range(2):
        export_project_to_midi(project, str(tmp_path / "x.mid"))
        files.append((tmp_path / "x.mid").read_bytes())
    assert files[0] == files[1] and events_cache._store.known
