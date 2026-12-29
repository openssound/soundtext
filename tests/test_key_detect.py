"""
Test di core.key_detect.detect_key_of_text: la tonalita' di un singolo box,
proposta da "Genera giro armonico" per il box successivo.

Esecuzione:
    python3 -m pytest tests/test_key_detect.py -v
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.key_detect import detect_key_of_text
from core.rhythm_generate import PROGRESSION_STYLES, generate_chord_progression, parse_key

KEYS = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B",
        "Cm", "C#m", "Dm", "Ebm", "Em", "Fm", "F#m", "Gm", "G#m", "Am", "Bbm", "Bm"]


# i ponti modulano (al IV, alle dominanti, alla relativa): da soli non dicono la tonalita' del brano, dopo la loro A si'
BRIDGES = {"bridge_fourth": "standard_turn", "bridge_dominants": "standard_turn", "bridge_relative": "minor_circle",
           # i ritornelli della fusion partono lontano dalla tonica e prendono accordi in prestito: nel brano seguono il vamp della strofa
           "fusion_sunny": "fusion_groove", "fusion_climb": "fusion_groove", "fusion_flight": "fusion_dorian",
           "folk_dark_refrain": "folk_lament",               # il ritornello minore del folk comincia dalla relativa maggiore
           "guitar_shadow": "guitar_descent",                # il ponte della chitarra sola comincia dalla relativa minore
           # le seconde parti e i ritornelli che partono lontano dalla tonica
           "rag_turn": "rag_home", "rag_answer": "rag_home", "rag_minor_turn": "rag_minor", "gospel_lift": "gospel_walk", "klez_bright_third": "klez_bright", "klez_light": "klez_dance",
           "rumba_song": "rumba_fall", "rumba_open": "rumba_fall", "flam_song": "flam_fall", "flam_deep": "flam_fall", "flam_close": "flam_fall",
           # il modo frigio di dominante riposa sul quinto grado: da solo il giro sembra nella tonalita' della dominante
           "klez_home": "klez_dance", "klez_sway": "klez_dance", "flam_home": "flam_fall", "flam_lament": "flam_fall",
           "balkan_well": "balkan_bridge"}                  # il ritornello balcanico comincia dal quarto grado


@pytest.mark.parametrize("style", sorted(BRIDGES))
def test_a_bridge_after_its_a_keeps_the_key_of_the_song(style):
    mode = PROGRESSION_STYLES[style]["mode"]
    for key in (k for k in KEYS if parse_key(k)[1] == mode):
        for variability in (0.0, 0.6, 1.0):
            a, bridge = (generate_chord_progression(key, s, bars=8, variability=variability, seed=1) for s in (BRIDGES[style], style))
            text = " ".join([a, a.split(":", 1)[1], bridge.split(":", 1)[1], a.split(":", 1)[1]])      # l'AABA
            found = detect_key_of_text(text, {})
            assert found is not None and parse_key(found)[:2] == parse_key(key)[:2], (style, key, variability, text, found)


@pytest.mark.parametrize("style", sorted(set(PROGRESSION_STYLES) - set(BRIDGES)))
def test_every_generated_progression_is_recognised_in_every_key(style):
    """Anche i casi ambigui con la relativa (Am F C G), i giri che restano
    piu' a lungo fuori dalla tonica (Cm Bb Ab Bb) e quelli che non partono
    dalla tonica (II-V-I)."""
    mode = PROGRESSION_STYLES[style]["mode"]
    for key in (k for k in KEYS if parse_key(k)[1] == mode):
        for variability in (0.0, 0.6, 1.0):
            for bars in (0, 8):
                text = generate_chord_progression(key, style, bars=bars, variability=variability, seed=1)
                found = detect_key_of_text(text, {})
                assert found is not None and parse_key(found)[:2] == parse_key(key)[:2], \
                    (style, key, variability, bars, text, found)


def test_melody_without_chords_uses_the_note_statistics():
    assert detect_key_of_text("4: a b c*5 d*5 e*5 c*5 a*2", {}) == "Am"
    assert detect_key_of_text("4: c d e f g e c*2", {}) == "C"


def test_nothing_to_analyse():
    assert detect_key_of_text("", {}) is None
    assert detect_key_of_text("4: 4r", {}) is None
