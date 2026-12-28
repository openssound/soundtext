"""Le scene del cinema muto per l'orchestrale (core.orchestrale): l'inseguimento, il mistero, la tempesta, l'amore, il trionfo.

Il modello e' il repertorio stampato nei primi decenni del Novecento per chi accompagnava i film in sala, brani brevi con in testa il
nome della scena, ormai di tutti: se ne prendono i gesti (l'ostinato che corre, i passi in punta di piedi, il tremolo che cresce, la
melodia larga sulla sottodominante minore, la fanfara), non le melodie, che sono scritte qui.

Ogni scena e' una variante di suoni e accordi del genere (core.varianti_dati, SOUNDS): un seme senza numeri resta quello di sempre.
I gradi si contano sulla scala (0 = la tonica, 7 = l'ottava); ogni figura dura due battute.
"""

from typing import List

from .rock import _span_at

# {scena: (la famiglia dell'orchestrale che le somiglia, i primi temi)}
SCENES = {
    "inseguimento": ("epico", (
        (((0, .5, 7), (.5, .5, 8), (1, .5, 9), (1.5, .5, 7), (2, 1, 11), (3, 1, 9), (4, .5, 8), (4.5, .5, 9), (5, .5, 8), (5.5, .5, 7), (6, 2, 6)),
         ((0, .5, 7), (.5, .5, 8), (1, .5, 9), (1.5, .5, 7), (2, 1, 12), (3, 1, 11), (4, .5, 9), (4.5, .5, 8), (5, .5, 7), (5.5, .5, 8), (6, 2, 9)),
         ((0, .5, 11), (.5, .5, 9), (1, .5, 11), (1.5, .5, 9), (2, 1, 10), (3, 1, 8), (4, .5, 9), (4.5, .5, 7), (5, .5, 9), (5.5, .5, 7), (6, 2, 8)),
         ((0, 1, 9), (1, 1, 8), (2, .5, 7), (2.5, .5, 8), (3, 1, 6), (4, 3, 7))),
        (((0, .5, 4), (.5, .5, 4), (1, 1, 7), (2, .5, 4), (2.5, .5, 4), (3, 1, 8), (4, .5, 9), (4.5, .5, 8), (5, 1, 7), (6, 2, 4)),
         ((0, .5, 4), (.5, .5, 4), (1, 1, 7), (2, .5, 4), (2.5, .5, 4), (3, 1, 9), (4, .5, 10), (4.5, .5, 9), (5, 1, 8), (6, 2, 6)),
         ((0, 1, 11), (1, .5, 10), (1.5, .5, 9), (2, 1, 10), (3, .5, 9), (3.5, .5, 8), (4, 1, 9), (5, .5, 8), (5.5, .5, 7), (6, 2, 5)),
         ((0, .5, 4), (.5, .5, 5), (1, .5, 6), (1.5, .5, 7), (2, 1, 8), (3, 1, 6), (4, 3, 7))))),
    "mistero": ("lirico", (
        (((0, 1.5, 0), (1.5, .5, 1), (2, 2, 2), (4.5, .5, 1), (5, 2.5, 0)), ((0, 1.5, 2), (1.5, .5, 3), (2, 2, 4), (4.5, .5, 3), (5, 2.5, 2)),
         ((0, 1.5, 5), (1.5, .5, 4), (2, 2, 3), (4.5, .5, 4), (5, 2.5, 1)), ((0, 1, 2), (1, 1, 1), (2, 2, -1), (4, 3, 0))),
        (((1, .5, 4), (1.5, .5, 5), (2, 3, 4), (5, .5, 2), (5.5, 2, 1)), ((1, .5, 3), (1.5, .5, 4), (2, 3, 3), (5, .5, 1), (5.5, 2, 0)),
         ((1, .5, 5), (1.5, .5, 6), (2, 3, 7), (5, .5, 5), (5.5, 2, 4)), ((1, .5, 3), (1.5, .5, 2), (2, 2, 1), (4, 3, 0))))),
    "tempesta": ("epico", (
        (((0, 3, 7), (3, .5, 6), (3.5, .5, 5), (4, 4, 4)), ((0, 3, 8), (3, .5, 7), (3.5, .5, 6), (4, 4, 5)),
         ((0, 1, 4), (1, 1, 5), (2, 1, 6), (3, 1, 7), (4, 2, 9), (6, 2, 8)), ((0, 2, 9), (2, 1, 8), (3, 1, 6), (4, 4, 7))),
        (((0, .5, 0), (.5, .5, 2), (1, .5, 4), (1.5, 2.5, 7), (4, .5, 6), (4.5, .5, 5), (5, 3, 4)), ((0, .5, 1), (.5, .5, 3), (1, .5, 5), (1.5, 2.5, 8), (4, .5, 7), (4.5, .5, 6), (5, 3, 5)),
         ((0, .5, 2), (.5, .5, 4), (1, .5, 7), (1.5, 2.5, 9), (4, 2, 10), (6, 2, 11)), ((0, 2, 9), (2, 2, 8), (4, 4, 7))))),
    "amore": ("lirico", (
        (((0, 3, 4), (3, 1, 7), (4, 3, 6), (7, 1, 5)), ((0, 3, 4), (3, 1, 9), (4, 4, 8)), ((0, 3, 9), (3, 1, 11), (4, 2, 10), (6, 1, 9), (7, 1, 8)),
         ((0, 1.5, 9), (1.5, .5, 8), (2, 1, 5), (3, 1, 6), (4, 4, 7))),
        (((0, 1, 2), (1, 2, 4), (3, 1, 5), (4, 3, 9), (7, 1, 8)), ((0, 1, 7), (1, 2, 5), (3, 1, 4), (4, 4, 5)), ((0, 1, 3), (1, 2, 5), (3, 1, 7), (4, 3, 10), (7, 1, 9)),
         ((0, 2, 8), (2, 1, 9), (3, 1, 6), (4, 4, 7))))),
    "trionfo": ("epico", (
        (((0, 1, 4), (1, .5, 4), (1.5, .5, 4), (2, 2, 7), (4, 1, 7), (5, .5, 8), (5.5, .5, 7), (6, 2, 9)), ((0, 1, 9), (1, .5, 9), (1.5, .5, 8), (2, 2, 7), (4, 1, 5), (5, .5, 7), (5.5, .5, 5), (6, 2, 4)),
         ((0, 1, 4), (1, .5, 4), (1.5, .5, 4), (2, 2, 7), (4, 1, 9), (5, .5, 10), (5.5, .5, 9), (6, 2, 11)), ((0, 1, 10), (1, .5, 9), (1.5, .5, 8), (2, 1, 9), (3, 1, 8), (4, 4, 7))),
        (((0, 2, 7), (2, 1.5, 9), (3.5, .5, 8), (4, 1, 7), (5, 1, 4), (6, 2, 7)), ((0, 2, 5), (2, 1.5, 9), (3.5, .5, 8), (4, 1, 7), (5, 1, 9), (6, 2, 8)),
         ((0, 2, 11), (2, 1.5, 11), (3.5, .5, 10), (4, 1, 9), (5, 1, 7), (6, 2, 9)), ((0, 1, 5), (1, 1, 7), (2, 1, 8), (3, 1, 6), (4, 4, 7))))),
}


def scene_of(c: dict) -> str:
    """La scena della variante di suoni del brano, "" se non ce n'e'."""
    from .varianti import sound
    return sound(c["genre"], (c.get("variants") or (0, 0, 0, 0))[3]).get("scene", "")


def backdrop(scene: str, chords, total: float, scale, velocity: int) -> List[tuple]:
    """Gli archi sotto il primo tema: [(inizio, durata, note, velocity)] sui sedicesimi."""
    from .orchestrale import _grip
    out: List[tuple] = []
    for bar in range(int(round(total / 4.0))):
        t0 = 4.0 * bar
        grip = lambda b, low=52: _grip(_span_at(chords, t0 + b), scale, low)
        if scene == "inseguimento":                          # il galoppo, la seconda meta' in risalita
            for beat in range(4):
                g = grip(beat)
                ladder = [*g, g[0] + 12]
                for k, (s, d) in enumerate(((0.0, .5), (.5, .25), (.75, .25))):
                    out.append((t0 + beat + s, d, g[:2] if k == 0 else [ladder[(beat + k) % len(ladder)]], velocity - (0 if k == 0 else 10)))
        elif scene == "mistero":                             # i passi in punta di piedi; ogni quattro battute un brivido
            if bar % 4 == 3:
                out += [(t0 + k / 4.0, .25, grip(k / 4.0), velocity - 24 + k) for k in range(16)]
            else:
                out += [(t0 + b, .25, [grip(b)[k]], velocity - 6) for b, k in ((0.0, 0), (1.0, 1), (2.0, 2), (2.5, 1), (3.5, 0))]
        elif scene == "tempesta":                            # il tremolo che monta ogni due battute
            out += [(t0 + k / 4.0, .25, grip(k / 4.0, 48), velocity - 16 + 8 * (bar % 2) + k // 2) for k in range(16)]
        elif scene == "amore":                               # l'arpeggio largo che sale e ricade
            for k, step in enumerate((0, 1, 2, 3, 4, 3, 2, 1)):
                g = grip(k / 2.0, 48)
                out.append((t0 + k / 2.0, .5, [[*g, *(p + 12 for p in g)][step % (2 * len(g))]], velocity - (0 if k == 0 else 7)))
        else:                                                # la fanfara degli archi
            out += [(t0 + s, d, grip(s), velocity - (0 if s in (0.0, 2.0) else 8)) for s, d in ((0.0, 1.0), (1.0, .5), (1.5, .5), (2.0, 1.0), (3.0, 1.0))]
    return out
