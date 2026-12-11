"""
Test per le melodie a frasi (core.melody_generate, stili MELODY_STYLES di
core.rhythm_generate): forma A A' B A e domanda-risposta, note dell'accordo
sui tempi forti, andamento ad arco, cadenze, metriche.
"""

import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from core.chords import midi_note, note_name_to_pc
from core.melody_generate import _allowed_pcs, _chord_pcs, estimate_key
from core.notation import parse_track_text, validate_track_text
from core.rhythm_generate import (
    MELODY_STYLES, RIFF_STYLES, ChordSpan, Variability, extract_chords_from_track, generate_melodic_line,
    meter_beats,
)

PROGRESSIONS = ["4C 4G 4Am 4F", "4Am 4Dm 4E7 4Am", "4Dm7 4G7 8Cmaj7", "4C 4F 4C 4G7", "4F 4Bb 4C7 4F"]


def _melody(prog, style="melody_aaba", bars=8, bar_beats=4.0, **kw):
    spans = extract_chords_from_track(prog, {})
    kw.setdefault("variation_every", 0)
    return generate_melodic_line(spans, style, 5, 55, 88, polyphonic=False,
                                 min_total_beats=bars * bar_beats, bar_beats=bar_beats, **kw)


def _notes(text):
    return [(e.start, e.duration, midi_note(note_name_to_pc(e.letter), e.octave))
            for e in parse_track_text(text, {}) if e.kind == "note"]


def _phrase(notes, index, beats=8.0):
    return [n for n in notes if index * beats - 1e-6 <= n[0] < (index + 1) * beats - 1e-6]


def test_melody_styles_are_riff_styles():
    assert set(MELODY_STYLES) <= set(RIFF_STYLES)
    with pytest.raises(ValueError):
        generate_melodic_line(extract_chords_from_track("4C 4G", {}), "melody_aaba", 4, 40, 90, polyphonic=True)


@pytest.mark.parametrize("meter", ["4/4", "3/4", "2/4", "5/4", "6/8", "7/8", "12/8"])
@pytest.mark.parametrize("style", list(MELODY_STYLES))
def test_melody_fills_exactly_the_requested_bars_in_any_meter(style, meter):
    bar_beats = meter_beats(meter)
    for v, seed in ((0.0, None), (0.7, 3)):
        text = _melody("4C 4G 4Am 4F", style, bars=9, bar_beats=bar_beats, meter=meter, variability=v, seed=seed)
        ok, msg = validate_track_text(text, {})
        assert ok, msg
        notes = _notes(text)
        # come basso e accompagnamento: il giro di accordi (16 beat) si ripete
        # fino alle battute richieste, l'ultima ripetizione troncata
        expected = 9 * bar_beats
        assert notes and max(s + d for s, d, _m in notes) == pytest.approx(expected)
        assert all(55 <= m <= 88 for _s, _d, m in notes)


@pytest.mark.parametrize("prog", PROGRESSIONS)
@pytest.mark.parametrize("style", list(MELODY_STYLES))
def test_chord_tones_on_the_downbeats(prog, style):
    spans = extract_chords_from_track(prog, {})
    cycle = spans[-1].start_beat + spans[-1].duration_beats
    for v, seed in ((0.0, None), (1.0, 5)):
        for start, _d, pitch in _notes(_melody(prog, style, variability=v, seed=seed)):
            if abs(start % 4.0) < 1e-6:
                span = [s for s in spans if s.start_beat <= start % cycle + 1e-6][-1]
                assert pitch % 12 in _chord_pcs(span), (prog, style, start)


@pytest.mark.parametrize("prog", PROGRESSIONS)
def test_melody_moves_mostly_by_step_with_an_arch(prog):
    steps = total = peaks_inside = 0
    for style in MELODY_STYLES:
        notes = _notes(_melody(prog, style))
        for p in range(4):
            pitches = [m for _s, _d, m in _phrase(notes, p)]
            for a, b in zip(pitches, pitches[1:]):
                assert abs(a - b) <= 9, (prog, style, p, pitches)     # niente salti enormi nella frase
                total += 1
                steps += abs(a - b) <= 2
            # l'apice (anche ribattuto: la nota piu' alta puo' tornare) sta dentro la frase
            peaks_inside += any(0 < k < len(pitches) - 1 for k, m in enumerate(pitches) if m == max(pitches))
    assert steps / total >= 0.6
    assert peaks_inside >= 12                  # su 16 frasi: l'apice sta dentro la frase


def test_aaba_repeats_the_motif_and_contrasts_with_b():
    # A su do-sol, A' su do-do (chiude sulla tonica), B su fa-sol, A su do-sol
    notes = _notes(_melody("4C 4G 4C 4C 4F 4G 4C 4G"))
    rhythm = lambda p: [round(s - 8 * p, 3) for s, _d, _m in _phrase(notes, p)]
    pitches = lambda p: [m for _s, _d, m in _phrase(notes, p)]
    first_bar = lambda p: [m for s, _d, m in _phrase(notes, p) if s < 8 * p + 4]
    assert rhythm(0) == rhythm(1) == rhythm(3)           # A, A', A: stesso ritmo
    assert rhythm(2) != rhythm(0)                        # B: un altro ritmo
    assert first_bar(0) == first_bar(1)                  # A' riprende A...
    assert pitches(0)[-1] != pitches(1)[-1]              # ...ma chiude diversamente
    assert pitches(1)[-1] % 12 == 0                      # sulla tonica
    assert pitches(3)[:-2] == pitches(0)[:-2]            # la ripresa di A
    assert max(pitches(2)) > max(pitches(0))             # B sta piu' in alto


def test_question_and_answer():
    for prog in ("4C 4G 4C 4C", "4C 4F 4G 4C"):
        notes = _notes(_melody(prog, "melody_period", bars=4))
        question, answer = _phrase(notes, 0), _phrase(notes, 1)
        assert question[-1][2] % 12 != 0                  # la domanda resta aperta
        assert answer[-1][2] % 12 == 0                    # la risposta chiude sulla tonica
        # la risposta riprende il ritmo della domanda
        assert [round(s, 3) for s, _d, _m in question] == [round(s - 8, 3) for s, _d, _m in answer]


def test_closed_ending_over_the_dominant_uses_the_tonic_triad():
    notes = _notes(_melody("4C 4G", "melody_period", bars=4))
    question, answer = _phrase(notes, 0), _phrase(notes, 1)
    assert answer[-1][2] % 12 == 7                        # sul sol: la quinta della tonica
    assert question[-1][2] != answer[-1][2]


@pytest.mark.parametrize("prog,key,tonic", [("4C 4G 4Am 4F", None, 0), ("4Am 4Dm 4E7 4Am", None, 9),
                                            ("4C 4G 4Am 4F", "Am", 9), ("4Dm7 4G7 8Cmaj7", None, 0)])
def test_melody_ends_on_the_tonic(prog, key, tonic):
    for bars in (8, 6):
        last = _notes(_melody(prog, bars=bars, key=key))[-1]
        spans = extract_chords_from_track(prog, {})
        cycle = spans[-1].start_beat + spans[-1].duration_beats
        last_chord = [s for s in spans if s.start_beat <= last[0] % cycle + 1e-6][-1]
        expected = tonic if tonic in _chord_pcs(last_chord) else None
        if expected is not None:
            assert last[2] % 12 == expected, (prog, key, bars)
        else:
            assert last[2] % 12 in _chord_pcs(last_chord)


def test_estimate_key():
    assert estimate_key(extract_chords_from_track("4C 4G 4Am 4F", {})) == (0, "major")
    assert estimate_key(extract_chords_from_track("4Am 4Dm 4E7 4Am", {})) == (9, "minor")
    assert estimate_key(extract_chords_from_track("4Dm7 4G7 8Cmaj7", {})) == (0, "major")
    assert estimate_key(extract_chords_from_track("4Em 4C 4G 4D", {})) == (4, "minor")


def test_altered_chord_tones_replace_the_scale_note():
    minor = [9, 11, 0, 2, 4, 5, 7]                       # la minore naturale
    e7 = extract_chords_from_track("4E7", {})[0]
    assert 8 in _allowed_pcs(minor, e7) and 7 not in _allowed_pcs(minor, e7)   # sol# al posto di sol
    major = [0, 2, 4, 5, 7, 9, 11]
    c7 = extract_chords_from_track("4C7", {})[0]
    assert 10 in _allowed_pcs(major, c7) and 11 not in _allowed_pcs(major, c7)  # sib al posto di si


def test_zero_variability_ignores_the_seed_and_variability_is_reproducible():
    plain = _melody("4C 4G 4Am 4F")
    assert _melody("4C 4G 4Am 4F", variability=0.0, seed=1) == plain == _melody("4C 4G 4Am 4F", seed=99)
    a = _melody("4C 4G 4Am 4F", variability=0.6, seed=4)
    assert a == _melody("4C 4G 4Am 4F", variability=0.6, seed=4)
    assert len({_melody("4C 4G 4Am 4F", variability=0.6, seed=n) for n in range(6)}) > 3
    # solo dinamica: stesse note, con le velocity
    dyn = _melody("4C 4G 4Am 4F", variability=Variability(0, 0, 1), seed=2)
    assert "@" in dyn and " ".join(t for t in dyn.split() if not t.endswith("@")) == plain


def test_intensity_changes_the_density():
    counts = {level: len(_notes(_melody("4C 4G 4Am 4F", intensity=level))) for level in ("light", "normal", "full")}
    assert counts["light"] < counts["normal"] < counts["full"]
    with pytest.raises(ValueError):
        _melody("4C 4G", intensity="boh")


def test_melody_needs_chords_and_a_known_style():
    from core.melody_generate import generate_phrase_melody
    with pytest.raises(ValueError):
        generate_phrase_melody([], "melody_aaba", 5, 55, 88)
    with pytest.raises(ValueError):
        generate_phrase_melody([ChordSpan(0.0, 4.0, 0, True)], "melody_xyz", 5, 55, 88)


def test_dialog_passes_the_key_and_disables_variation_every():
    import os as _os
    _os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from core.model import Project
    from gui.rhythm_generate_dialog import MelodyGenerateDialog
    p = Project(name="t", key="Am")
    p.add_track("Piano", "Piano", "4: 4C 4G 4Am 4F")
    dlg = MelodyGenerateDialog(None, p, "Trumpet", "traccia 'Tromba'", [("Piano", p.tracks[0].text)],
                               polyphonic=False, default_octave=5, range_low=52, range_high=82,
                               default_bars=8, track_name="Tromba")
    assert dlg.variation_every_spin.isEnabled()
    dlg.variability_slider.setValue(0)
    dlg.style_combo.setCurrentIndex(dlg.style_combo.findData("melody_period"))
    assert not dlg.variation_every_spin.isEnabled()
    spans = extract_chords_from_track(p.tracks[0].text, {})
    expected = generate_melodic_line(spans, "melody_period", 5, 52, 82, polyphonic=False,
                                     min_total_beats=32.0, key="Am", meter="4/4")
    assert dlg.preview_edit.toPlainText() == expected


def test_phrases_can_start_with_a_pickup_note_before_the_bar():
    """8.4: con la variabilita' una frase parte un ottavo prima della battuta; a variabilita' 0 mai (il motivo non cambia)."""
    chords = extract_chords_from_track("4C 4Am 4F 4G 4C 4Am 4F 4G", {})

    def onsets(variability, seed):
        text = generate_melodic_line(chords, "melody_ballad", octave=5, range_low=60, range_high=88, polyphonic=False,
                                     min_total_beats=32, variability=variability, seed=seed, key="C")
        return [n[0] for n in _notes(text)]

    def pickups(variability, seed):
        return [t for t in onsets(variability, seed) if abs((t + 0.5) % 8.0) < 1e-6 and t > 0]    # un ottavo prima di una frase

    assert all(not pickups(0, seed) for seed in range(6))
    assert sum(len(pickups(0.9, seed)) for seed in range(12)) >= 6


@pytest.mark.parametrize("style", ["melody_aaba", "melody_ballad", "melody_period", "melody_lively"])
@pytest.mark.parametrize("bars", [10, 14, 16, 24])
def test_the_form_fits_the_length_and_the_melody_ends_on_the_cadence(style, bars):
    """La B lunga che non ci stava veniva tagliata a meta': su 16 battute la melodia finiva su una croma qualsiasi."""
    for v, seed in ((0.0, None), (0.5, 2)):
        notes = _notes(_melody("4C 4F 4G 4C", style, bars=bars, variability=v, seed=seed))
        start, duration, pitch = notes[-1]
        assert start + duration == pytest.approx(bars * 4.0) and duration >= 1.0, (style, bars, notes[-1])
        assert pitch % 12 == 0, (style, bars, v)


def test_phrases_breathe_before_the_next_one():
    """Fra una frase e l'altra mezzo tempo di pausa (tolto alla nota lunga di cadenza); l'ultima nota tiene fino alla fine."""
    for prog in PROGRESSIONS:
        notes = _notes(_melody(prog, "melody_period", bars=8))
        for boundary in (8.0, 16.0, 24.0):
            before = [n for n in notes if n[0] < boundary]
            assert before[-1][0] + before[-1][1] == pytest.approx(boundary - 0.5), (prog, boundary)
        assert notes[-1][0] + notes[-1][1] == pytest.approx(32.0)


def test_syncopation_puts_long_notes_off_the_beat():
    def syncopes(amount):
        count = 0
        for seed in range(8):
            spans = extract_chords_from_track("4C 4G 4Am 4F", {})
            text = generate_melodic_line(spans, "melody_period", 5, 55, 88, polyphonic=False, min_total_beats=32,
                                         variability=0.5, seed=seed, syncopation=amount, appoggiatura=0)
            count += sum(1 for s, d, _m in _notes(text) if abs(s - round(s)) > 1e-6 and d >= 1.0)
        return count
    assert syncopes(0.0) == 0
    assert syncopes(1.0) >= 8


def test_appoggiature_on_the_third_beat_resolve_by_step_and_never_clash():
    spans = extract_chords_from_track("4C 4G 4Am 4F", {})
    found = 0
    for seed in range(10):
        for amount in (0.0, 1.0):
            text = generate_melodic_line(spans, "melody_ballad", 5, 55, 88, polyphonic=False, min_total_beats=32,
                                         variability=0.4, seed=seed, appoggiatura=amount)
            notes = _notes(text)
            for i, (start, _d, pitch) in enumerate(notes):
                span = [s for s in spans if s.start_beat <= start % 16 + 1e-6][-1]
                chord = _chord_pcs(span)
                if abs(start % 4 - 2) > 1e-6 or pitch % 12 in chord:
                    continue
                assert not any((pitch - pc) % 12 in (1, 11) for pc in chord)    # non stride con l'accompagnamento
                resolution = notes[i + 1][2]
                if amount == 0.0:
                    # senza appoggiature, fuori dall'accordo sul terzo tempo c'e' solo una nota di passaggio o di volta (una nota
                    # breve: un tempo al massimo), raggiunta o lasciata per grado, come nelle melodie vere
                    assert _d <= 1.0 and (1 <= abs(resolution - pitch) <= 2 or 1 <= abs(pitch - notes[i - 1][2]) <= 2), (seed, start)
                    continue
                found += 1
                assert resolution % 12 in chord and 1 <= abs(resolution - pitch) <= 2
    assert found >= 5


def test_the_first_bar_of_the_motif_comes_back_even_with_variability():
    """Il motivo si riconosce: con la variabilita' cambia la seconda battuta o qualche nota dopo, mai la prima."""
    for seed in range(12):
        notes = _notes(_melody("4C 4G", "melody_period", bars=16, variability=0.6, seed=seed))
        first_bar = lambda b: [(round(s - 4 * b, 3), d, m) for s, d, m in notes if 4 * b - 1e-6 <= s < 4 * b + 4 - 1e-6]
        for bar in range(2, 16, 2):
            assert first_bar(bar) == first_bar(0), (seed, bar)


def test_in_forms_with_a_b_the_highest_note_belongs_to_the_b():
    spans = extract_chords_from_track("4C 4Am 4F 4G", {})
    for seed in range(10):
        text = generate_melodic_line(spans, "melody_aaba", 5, 55, 88, polyphonic=False, min_total_beats=40,
                                     variability=0.4, seed=seed)
        notes = _notes(text)
        a = [m for s, _d, m in notes if s < 16 or s >= 32]
        b = [m for s, _d, m in notes if 16 <= s < 32]
        assert max(b) >= max(a), seed


def test_where_the_note_weighs_the_melody_avoids_the_tritone_with_the_bass_that_is_playing():
    """Il basso boogie passa sulla sesta (sol# sotto si minore): il re della melodia sul tempo faceva il tritono. Con le note del
    basso gia' scritto la melodia lo evita."""
    from core.melody_generate import generate_phrase_melody
    spans = extract_chords_from_track("4Bm 4Bm 4Em 4F#7", {})
    boogie = {11: (11, 2, 6, 8), 4: (4, 7, 11, 1), 6: (6, 10, 1, 3)}       # fondamentale, terza, quinta, sesta
    bass = []
    for bar in range(8):
        root = (11, 11, 4, 6)[bar % 4]
        for beat, pc in enumerate(boogie[root]):
            bass.append((bar * 4.0 + beat, bar * 4.0 + beat + 1, 36 + pc))
    for seed in range(8):
        text = generate_phrase_melody(spans, "melody_lively", 5, 60, 84, key="Bm", min_total_beats=32, variability=0.5,
                                      seed=seed, appoggiatura=0, bass_notes=bass)
        for start, duration, pitch in _notes(text):
            if abs(start - round(start)) < 1e-6 or duration >= 1.0:
                sounding = [n for a, b, n in bass if a <= start < b]
                assert all((pitch - n) % 12 != 6 for n in sounding), (seed, start, pitch, sounding)


def test_the_riff_leaves_the_last_bar_of_each_phrase_to_the_band():
    spans = extract_chords_from_track("4C 4F 4C 4G", {})
    for seed in range(6):
        text = generate_melodic_line(spans, "melody_riff", 5, 55, 80, polyphonic=False, min_total_beats=32, variability=0.5,
                                     seed=seed, key="C")
        notes = _notes(text)
        for phrase in range(3):                                          # le frasi prima dell'ultima: riff, arrivo, silenzio
            inside = [n for n in notes if 8 * phrase <= n[0] < 8 * phrase + 8]
            assert inside[-1][0] == 8 * phrase + 4 and inside[-1][1] <= 1.0
        assert notes[-1][0] + notes[-1][1] == pytest.approx(32.0)        # l'ultima tiene fino alla fine
        first_bar = lambda p: [(round(s - 8 * p, 3), m) for s, _d, m in notes if 8 * p <= s < 8 * p + 4]
        assert first_bar(0) == first_bar(2)                              # il riff torna uguale


def test_the_blues_melody_sings_two_bars_and_leaves_two_to_the_band():
    spans = extract_chords_from_track("16C7 8F7 8C7 4G7 4F7 4C7 4G7", {})
    for seed in range(6):
        text = generate_melodic_line(spans, "melody_blues", 5, 55, 84, polyphonic=False, min_total_beats=48, variability=0.4,
                                     seed=seed, key="C")
        notes = _notes(text)
        for line in range(2):                                            # i due versi A: due battute cantate, l'arrivo, la risposta
            inside = [n for n in notes if 16 * line <= n[0] < 16 * line + 16]
            assert inside[-1][0] == 16 * line + 8 and all(n[0] < 16 * line + 8 + 1e-6 for n in inside)
        assert notes[-1][0] + notes[-1][1] == pytest.approx(48.0)


def test_inner_phrases_over_a_major_seventh_chord_close_on_the_third_or_fifth():
    """Sopra Fmaj7 la tonica sta un semitono sopra la settima dell'accompagnamento: le frasi intermedie chiudono sulla terza o
    sulla quinta, l'ultima sempre sulla tonica."""
    from core.melody_generate import generate_phrase_melody
    spans = extract_chords_from_track("4Gm7 4C7 8Fmaj7", {})
    for seed in range(6):
        notes = _notes(generate_phrase_melody(spans, "melody_period", 5, 55, 84, key="F", min_total_beats=32, seed=seed,
                                              variability=0.4))
        for end in (16.0,):                                               # la fine della prima frase A' (chiusa) sopra Fmaj7
            last = [n for n in notes if n[0] < end][-1]
            assert last[2] % 12 in (9, 0), (seed, last)                    # la o do, non fa
        assert notes[-1][2] % 12 == 5                                      # l'ultima: la tonica


def test_anticipations_tie_a_tone_of_the_new_chord_over_the_bar_line_without_clashing():
    """Le note anticipate (7): la nota sul primo tempo di un accordo nuovo entra un ottavo prima e si lega; e' una nota del
    nuovo accordo e non fa la seconda minore con l'accordo che sta finendo. La scelta vale per la forma delle battute: dove il
    motivo torna uguale (qui la nota lunga dopo la nota lunga) torna anche l'anticipo."""
    import random
    from core.melody_generate import _Harmony, _add_anticipations
    spans = extract_chords_from_track("4C 4F 4G 4C 4C 4F 4G 4C", {})
    harmony = _Harmony(spans, [0, 2, 4, 5, 7, 9, 11], 55, 88)
    # una nota lunga per battuta, sulla quinta o sulla terza del nuovo accordo
    pitches = [67, 69, 67, 67, 67, 69, 67, 67]
    notes = [(4.0 * i, 4.0, p, False) for i, p in enumerate(pitches)]
    out = _add_anticipations(notes, harmony, 4.0, 1.0, random.Random(1))
    assert abs(sum(d for _t, d, _p, _b in out) - 32.0) < 1e-6         # niente buchi e niente sovrapposizioni
    moved = [(t, p) for t, d, p, _b in out if abs(t % 4 - 3.5) < 1e-6]
    assert moved, out
    for t, p in moved:
        new, old = harmony.chord_at(t + 0.5), harmony.chord_at(t)
        assert p % 12 in _chord_pcs(new)
        assert all((p - pc) % 12 not in (1, 11) for pc in _chord_pcs(old))
    # tutte le battute hanno la stessa forma: dove l'anticipo si puo' fare, si fa ovunque o in nessun posto
    possible = [4.0 * i for i in range(1, 8)
                if set(_chord_pcs(harmony.chord_at(4.0 * i - 0.5))) != set(_chord_pcs(harmony.chord_at(4.0 * i)))
                and pitches[i] % 12 in _chord_pcs(harmony.chord_at(4.0 * i))
                and all((pitches[i] - pc) % 12 not in (1, 11) for pc in _chord_pcs(harmony.chord_at(4.0 * i - 0.5)))
                and (pitches[i] - harmony.chord_at(4.0 * i - 0.5).root_pc) % 12 != 6]
    assert len(moved) == len(possible), (moved, possible)
    assert _add_anticipations(notes, harmony, 4.0, 0.0, random.Random(1)) == notes


def test_the_corpus_model_prefers_steps_to_irregular_leaps():
    """Il modello delle melodie vere (6, core/melody_stats.py): una scala che sale e scende e' piu' probabile di salti
    irregolari, e il termine in melody_score costa solo per i secondi; nel jazz e nel parlato il termine non c'e'. (Il zig-zag
    regolare fra due corde, come 5 -6 5 gradi, nelle danze per violino del corpus e' frequente: il modello lo sa.)"""
    from core.melody_generate import _corpus_cost, _corpus_model, _trigram_logp
    model = _corpus_model()
    assert model and model["tunes"] and set(model["figures"]) >= {"3/4", "4/4", "6/8"}
    assert _trigram_logp(model, (1, 1, 1)) > _trigram_logp(model, (4, -4, 4)) + 2
    scale = [0, 2, 4, 5, 7, 9, 11]
    steps = [60, 62, 64, 65, 67, 65, 64, 62, 60]
    zigzag = [60, 67, 64, 72, 62, 69, 65, 74, 60]
    notes = lambda ps: [(float(i), 1.0, p) for i, p in enumerate(ps)]  # noqa: E731
    assert _corpus_cost(steps, notes(steps), scale, 4.0, False, {"rhythm": "straight"}) < 0.5
    assert _corpus_cost(zigzag, notes(zigzag), scale, 4.0, False, {"rhythm": "straight"}) > 2.0
    assert _corpus_cost(zigzag, notes(zigzag), scale, 4.0, False, {"tensions": True}) == 0.0


def test_lifting_by_scale_degrees_keeps_the_rhythm_and_the_chord_tones():
    """Il ritornello alzato per gradi della scala (lift_degrees, vedi _transpose_degrees): stesso ritmo, ogni nota piu' in alto,
    il motivo trasposto (intervalli in gradi quasi sempre uguali) e sul primo tempo le note dell'accordo."""
    from core.melody_generate import _scale_degree
    prog = "4C 4Am 4F 4G 4C 4Am 4F 4G"
    plain = _notes(_melody(prog, "melody_period", role="chorus"))
    lifted = _notes(_melody(prog, "melody_period", role="chorus", lift_degrees=2))
    assert [(s, d) for s, d, _p in plain] == [(s, d) for s, d, _p in lifted]
    assert all(b > a for (_s, _d, a), (_t, _e, b) in zip(plain, lifted))
    scale = [0, 2, 4, 5, 7, 9, 11]
    same = sum(round(_scale_degree(b, scale) - _scale_degree(a, scale)) == 2 for (_s, _d, a), (_t, _e, b) in zip(plain, lifted))
    assert same >= 0.6 * len(plain), (same, len(plain))
    spans = extract_chords_from_track(prog, {})
    for s, _d, p in lifted:
        if abs(s % 4) < 1e-6:
            span = next(sp for sp in spans if sp.start_beat - 1e-6 <= s < sp.start_beat + sp.duration_beats - 1e-6)
            assert p % 12 in _chord_pcs(span), (s, p)
