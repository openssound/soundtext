"""
Il brano nuovo dell'app mobile (newSongText in mobile/app/base.js): e' vuoto, solo commenti con le indicazioni per
scrivere. Niente tempo, metrica, tonalita' o tracce decise dall'app; gli esempi nei commenti, tolte le //, sono validi.
"""

import json
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "mobile"))

import engine  # noqa: E402


def _new_song(lang: str) -> str:
    with open(os.path.join(ROOT, "mobile", "app", "base.js"), encoding="utf-8") as f:
        body = re.search(r"const newSongText = \(\) => `(.*?)`;", f.read(), re.S).group(1)
    catalog = {}
    if lang != "it":
        with open(os.path.join(ROOT, "locales", lang + ".json"), encoding="utf-8") as f:
            catalog = json.load(f)
    return re.sub(r'\$\{t\("(.*?)"\)\}', lambda m: m.group(1) if lang == "it" else catalog[m.group(1)], body)


@pytest.mark.parametrize("lang", ("it", "en", "fr", "es"))
def test_new_song_is_only_comments(lang):
    text = _new_song(lang)
    assert "${" not in text
    assert all(line.startswith("//") for line in text.splitlines() if line.strip())
    song = engine.analyze(text, "Nuovo")
    assert song["info"]["tracks"] == []
    checked = engine.check_text(text)
    assert checked["error"] == "" and checked["warnings"] == [] and checked["blocks"] == []


def test_examples_in_the_comments_are_valid():
    from core.project_io import parse_project_text
    lines = [line[4:] for line in _new_song("it").splitlines() if line.startswith("//   ")]
    text = re.sub(r"(?m)^(?=(Piano|Flute):)", "\n", "\n".join(lines)) + "\n"
    checked = engine.check_text(text)
    assert checked["error"] == "" and checked["warnings"] == []
    project = parse_project_text(text, "Nuovo")
    assert engine.analyze(text, "Nuovo")["info"]["bpm"] == 90
    assert [t.name for t in project.tracks] == ["Piano", "Flute"]


def test_first_track_goes_after_the_comments():
    text = _new_song("it")
    added = engine.new_track(text, "Flute")
    assert added["text"].startswith(text.rstrip("\n"))
    assert added["text"].endswith("\n\nFlute:\n  ")
