"""I dati di «Un brano in 60 secondi» (core/quicksong.py): i generi, le atmosfere, gli strumenti, le forme e le tabelle che li
descrivono. Solo valori: la logica sta in quicksong.py, che li rimporta con gli stessi nomi."""

import re


# ------------------------------------------------------------ valori

GENRES = ("pop", "rock", "ballata", "bossa", "jazz", "swing", "funk", "soul", "disco", "lofi", "elettronica",
          "orchestrale", "blues", "reggae", "country", "punk", "metal", "rocknroll", "samba", "chacha", "valzer",
          "marcia", "ballata68", "afro68", "balcanico78", "ska", "grunge", "hiphop", "polka", "mazurka", "tarantella",
          "pianosolo", "chitarrasola", "minuetto", "preludio", "corale", "bigband", "fusion", "newwave", "psichedelico",
          "modale", "bluesacustico", "rurale", "folk", "sinfonica", "quartetto", "concerto", "notturno",
          "reel", "tango", "napoletana",
          "ragtime", "klezmer", "gospel", "flamenco", "rumba", "salsa")

MOODS = ("allegra", "malinconica", "tesa", "epica", "calma", "sognante", "misteriosa", "romantica", "nostalgica",
         "festosa", "oscura", "giocosa", "solenne", "drammatica", "serena", "energica", "sensuale", "avventurosa", "ipnotica",
         "intima", "grintosa", "elegante")

DURATIONS = (15, 30, 45, 60, 90, 120, 180, 240, 300, 360, 420, 480, 540, 600)

FORMS = ("loop", "canzone", "aaba", "blues", "ponte", "binaria")

ENSEMBLES = ("piano", "acustica", "elettrica", "elettronica", "orchestra")

MELODIES = ("nessuna", "cantabile", "vivace", "ballata", "aaba")

ENERGY_CURVES = ("sale", "picco", "cala")

ENDINGS = ("cadenza", "rallentando", "sfumato")

PARTS = ("progression", "comp", "comp2", "horn", "pad", "bass", "drums", "melody", "harm")

_MELODY_STYLE = {"cantabile": "melody_period", "vivace": "melody_lively", "ballata": "melody_ballad", "aaba": "melody_aaba"}

# i parametri di ogni atmosfera: modo, fattore del tempo, intensita' (strofa, ritornello), giro armonico
# (strofa, ritornello, ponte), come stanno fra loro (energia 1-4)
MOODS_DATA = {
    "allegra": ("major", 1.10, ("normal", "full"), ("pop", "royal_road", "borrowed_flat6"), 3),
    "malinconica": ("minor", 0.88, ("light", "normal"), ("minor_pop", "andalusian", "minor_circle"), 1),
    "tesa": ("minor", 1.00, ("normal", "full"), ("minor_rock", "minor_cadence", "phrygian"), 3),
    "epica": ("minor", 1.05, ("normal", "full"), ("minor_epic", "minor_pop", "minor_deceptive"), 4),
    "calma": ("major", 0.82, ("light", "normal"), ("canon", "ballad", "plagal"), 1),
    "sognante": ("minor", 0.90, ("light", "normal"), ("dorian_vamp", "minor_pop", "dorian_vamp"), 1),
    "misteriosa": ("minor", 0.90, ("light", "normal"), ("phrygian", "minor_cadence", "phrygian"), 2),
    "romantica": ("major", 0.85, ("light", "normal"), ("ballad", "canon", "royal_road"), 1),
    "nostalgica": ("minor", 0.90, ("light", "normal"), ("line_cliche", "minor_pop", "line_cliche"), 1),
    "festosa": ("major", 1.10, ("normal", "full"), ("gospel", "pop", "mixolydian"), 4),
    "oscura": ("minor", 0.95, ("normal", "full"), ("phrygian", "minor_epic", "minor_three"), 3),
    "giocosa": ("major", 1.08, ("normal", "full"), ("doo_wop", "three_chord", "pop"), 3),
    "solenne": ("major", 0.85, ("light", "normal"), ("canon", "plagal", "ballad"), 2),
    "drammatica": ("minor", 1.0, ("normal", "full"), ("minor_epic", "minor_deceptive", "minor_cadence"), 4),
    "serena": ("major", 0.92, ("light", "normal"), ("ballad", "borrowed_iv", "canon"), 1),
    "energica": ("major", 1.15, ("normal", "full"), ("rock", "mixolydian", "borrowed_flat6"), 4),
    "sensuale": ("minor", 0.86, ("light", "normal"), ("line_cliche", "dorian_vamp", "minor_plagal"), 1),
    "avventurosa": ("major", 1.06, ("normal", "full"), ("royal_road", "mixolydian", "borrowed_flat6"), 3),
    "ipnotica": ("minor", 0.95, ("light", "normal"), ("dorian_vamp", "phrygian", "dorian_vamp"), 2),
    "intima": ("major", 0.84, ("light", "normal"), ("canon", "borrowed_iv", "ballad"), 1),
    "grintosa": ("minor", 1.04, ("normal", "full"), ("minor_rock", "minor_three", "minor_epic"), 4),
    "elegante": ("major", 0.96, ("light", "normal"), ("turnaround", "jazz_251", "royal_road"), 2),
}

# il colore di ogni atmosfera (quarta revisione, punto 1): oltre al modo, al tempo e all'intensita' di MOODS_DATA, ogni atmosfera ha
# - tone: "warm" o "bright", il timbro della melodia fra gli strumenti che il genere ammette (non nei generi distorti);
# - fx: gli effetti di partenza, che sostituiscono quelli del genere dello stesso tipo e si aggiungono agli altri;
# - ending: il finale se non lo si sceglie (e il genere non ne ha uno suo); lo sfumato solo dai 45 secondi in su, mai in un loop;
# - modulation: l'ultimo ritornello sale di un tono (dai 60 secondi in su, se non lo si sceglie);
# - voice: la seconda voce in terze nei ritornelli (se il genere non ne ha una sua);
# - swing: i punti di swing in piu' o in meno, nei generi che lo hanno;
# - pedal_verse: nella strofa e nell'intro il basso tiene la tonica (la tensione che non si scioglie).
_MOOD_COLOR = {
    "allegra": {"melody_style": "vivace", "velocity": 1.03},
    "festosa": {"tone": "bright", "modulation": True, "melody_style": "vivace", "velocity": 1.05},
    "giocosa": {"tone": "bright", "swing": 2, "melody_style": "vivace", "velocity": 1.04, "fill": 2},
    "energica": {"fx": ("compressore: soglia=-20 rapporto=3 attacco=10 rilascio=120 guadagno=3",), "swing": -2,
                 "melody_style": "vivace", "velocity": 1.08, "fill": 2},
    "avventurosa": {"modulation": True, "melody_style": "vivace", "add_horn": "Trumpet", "velocity": 1.04, "fill": 2, "fx": ("delay: suddivisione=1/8 tempo=375 ripetizioni=20 mix=10",)},
    "epica": {"modulation": True, "ending": "rallentando", "add_horn": "French_Horn", "velocity": 1.08, "fx": ("riverbero: stanza=70 smorzamento=40 ampiezza=100 mix=24",)},
    "drammatica": {"ending": "rallentando", "add_horn": "French_Horn", "chords": "tension", "velocity": 1.06, "fx": ("riverbero: stanza=55 smorzamento=45 ampiezza=100 mix=18",)},
    "tesa": {"pedal_verse": True, "fill": 8, "tone": "bright", "chords": "tension", "velocity": 1.04, "fx": ("riverbero: stanza=15 smorzamento=60 ampiezza=100 mix=6",)},
    "oscura": {"tone": "warm", "melody_style": "cantabile", "add_pad": "Pad_2_warm", "chords": "tension", "velocity": 0.96, "fill": 8, "fx": ("passa_basso: frequenza=4500 pendenza=12", "riverbero: stanza=60 smorzamento=50 ampiezza=100 mix=18")},
    "misteriosa": {"tone": "warm", "add_pad": "Pad_1_new_age", "chords": "tension", "velocity": 0.9, "fill": 8, "fx": ("riverbero: stanza=85 smorzamento=30 ampiezza=100 mix=28",)},
    "sognante": {"ending": "sfumato", "add_pad": "Pad_2_warm", "chords": "seventh", "melody_style": "ballata", "drums": "halftime", "velocity": 0.9, "fill": 8,
                 "fx": ("delay: suddivisione=1/8p tempo=375 ripetizioni=30 mix=12", "riverbero: stanza=80 smorzamento=35 ampiezza=100 mix=25")},
    "ipnotica": {"ending": "sfumato", "add_pad": "Pad_2_warm", "drums": "halftime", "velocity": 0.92, "fill": 8, "fx": ("delay: suddivisione=1/4 tempo=375 ripetizioni=40 mix=16",)},
    "malinconica": {"tone": "warm", "chords": "seventh", "ending": "rallentando", "melody_style": "ballata", "drums": "halftime", "velocity": 0.93,
                    "fx": ("riverbero: stanza=55 smorzamento=45 ampiezza=100 mix=18",)},
    "nostalgica": {"tone": "warm", "chords": "seventh", "voice": "thirds", "velocity": 0.94, "fx": ("passa_basso: frequenza=5500 pendenza=12", "eq: bassi=2 medi=0 alti=-2")},
    "sensuale": {"tone": "warm", "chords": "seventh", "swing": 3, "velocity": 0.94, "fx": ("riverbero: stanza=40 smorzamento=45 ampiezza=100 mix=14",)},
    "romantica": {"tone": "warm", "chords": "seventh", "voice": "thirds", "ending": "rallentando", "melody_style": "ballata", "velocity": 0.94,
                  "fx": ("riverbero: stanza=55 smorzamento=40 ampiezza=100 mix=18",)},
    "solenne": {"ending": "rallentando", "add_pad": "Strings", "velocity": 0.96, "fill": 8, "fx": ("riverbero: stanza=75 smorzamento=40 ampiezza=100 mix=26",)},
    "serena": {"voice": "thirds", "melody_style": "cantabile", "velocity": 0.94, "fill": 8, "fx": ("riverbero: stanza=50 smorzamento=40 ampiezza=100 mix=14",)},
    "calma": {"ending": "rallentando", "melody_style": "ballata", "drums": "halftime", "velocity": 0.92, "fill": 8,
              "fx": ("riverbero: stanza=50 smorzamento=40 ampiezza=100 mix=14",)},
    # le atmosfere nuove (quarta revisione, punto 4)
    "intima": {"tone": "warm", "chords": "seventh", "sparse": True, "ending": "rallentando", "melody_style": "ballata", "drums": "halftime", "velocity": 0.88, "fill": 8,
               "fx": ("riverbero: stanza=25 smorzamento=50 ampiezza=100 mix=8",)},
    "grintosa": {"tone": "bright", "swing": -1, "velocity": 1.07, "fill": 2,
                 "fx": ("compressore: soglia=-22 rapporto=4 attacco=8 rilascio=100 guadagno=3",)},
    "elegante": {"tone": "warm", "chords": "seventh", "voice": "thirds", "swing": 1, "velocity": 0.96,
                 "fx": ("riverbero: stanza=30 smorzamento=50 ampiezza=100 mix=10",)},
}

# I giri che ogni atmosfera preferisce, fra quelli che i generi usano gia' (_PROG_POOLS e gli altri): si scelgono piu' spesso, non
# sempre. Contano solo quelli del modo del brano: un'atmosfera maggiore ne ha qualcuno minore per i generi che la suonano in minore.
_MOOD_PROGS = {
    # maggiori, accese
    "allegra": ("pop", "three_chord", "rock", "funk_walk", "soul_turn", "jazz_251", "rhythm_changes", "standard_turn", "liscio_long", "reggae_sun",
                "fusion_sunny", "guitar_morning", "hip_sun", "balkan_brass", "guajira", "psych_climb", "minor_pop", "hip_street", "minor_cadence",
                    "liscio_fourth", "half_cadence", "wave_fall"),
    "festosa": ("gospel", "doo_wop", "pop", "liscio_fourth", "half_cadence", "reggae_turn", "reggae_roots", "standard_chain", "son_vamp", "balkan_brass",
                "minor_rock", "wave_dark", "hip_street", "liscio_minor_fourth",
                    "sus_rock", "three_chord", "circle", "turnaround"),
    "giocosa": ("doo_wop", "three_chord", "half_cadence", "rhythm_changes", "turnaround", "liscio_short", "funk_vamp", "reggae_two", "guitar_serenade", "fusion_groove",
                "balkan_hijaz", "minor_three", "hip_street",
                    "gospel", "liscio_second", "andalusian"),
    "energica": ("rock", "mixolydian", "borrowed_flat6", "funk_walk", "fusion_climb", "standard_chain", "circle", "psych_climb", "grunge_chromatic", "reggae_turn", "son_vamp",
                 "minor_rock", "minor_epic", "wave_dark", "hip_dark", "metal_fall",
                    "deceptive", "half_cadence", "liscio_fourth", "three_chord", "balkan_fall", "minor_cadence"),
    "avventurosa": ("royal_road", "mixolydian", "borrowed_flat6", "circle", "fusion_climb", "psych_climb", "psych_flat3", "deceptive", "liscio_fourth", "standard_chain",
                    "minor_epic", "metal_neoclassic", "minor_pop",
                    "half_cadence", "balkan_hijaz"),
    # maggiori, raccolte
    "calma": ("canon", "plagal", "turnaround", "standard_turn", "hip_warm", "soul_plagal", "reggae_ii", "fusion_float", "guitar_descent", "liscio_long", "hip_gold", "hip_night"),
    "romantica": ("ballad", "royal_road", "doo_wop", "circle", "soul_turn", "standard_fourth", "guitar_serenade", "fusion_sunny", "liscio_second", "hip_gold", "guajira", "hip_fall"),
    "serena": ("borrowed_iv", "plagal", "pop", "jazz_251", "hip_sun", "soul_plagal", "reggae_sun", "guitar_morning", "liscio_fourth", "standard_turn", "three_chord", "fusion_float", "hip_night"),
    "intima": ("borrowed_iv", "soul_plagal", "canon", "standard_fourth", "jazz_251", "hip_warm", "guitar_descent", "liscio_second", "mixolydian", "minor_plagal", "hip_night",
                    "plagal"),
    "solenne": ("canon", "plagal", "ballad", "liscio_second", "half_cadence", "guitar_descent", "borrowed_flat6", "gospel"),
    "elegante": ("turnaround", "circle", "royal_road", "standard_fourth", "jazz_251", "soul_turn", "hip_gold", "guajira", "deceptive", "fusion_float"),
    # minori, accese
    "tesa": ("phrygian", "minor_cadence", "minor_rock", "metal_tritone", "metal_phrygian", "fusion_steps", "hip_tense", "minor_grunge", "grunge_crawl", "funk_minor", "soul_minor",
             "standard_minor", "minor_251", "balkan_sirba", "son_vamp_minor", "reggae_minor_seven", "guitar_nocturne", "half_cadence",
                    "liscio_minor"),
    "epica": ("minor_epic", "minor_pop", "metal_fall", "andalusian", "fusion_flight", "wave_dark", "liscio_minor_fourth", "minor_circle", "grunge_drop", "guitar_farewell", "rock_climb", "psych_dorian",
                    "minor_rock", "balkan_sirba"),
    "drammatica": ("minor_deceptive", "minor_cadence", "andalusian", "minor_circle", "metal_neoclassic", "fusion_flight", "standard_descent", "guitar_lament", "balkan_kolo", "soul_minor",
                    "rock_climb", "minor_rock", "grunge_drop"),
    "oscura": ("phrygian", "metal_doom", "metal_tritone", "metal_crawl", "minor_three", "minor_deceptive", "fusion_steps", "hip_dark", "grunge_crawl", "reggae_minor_roots", "wave_dark", "minor_251",
               "standard_descent", "rock_stay",
                    "minor_epic"),
    "grintosa": ("minor_rock", "minor_three", "metal_phrygian", "metal_crawl", "funk_minor", "grunge_crawl", "hip_tense", "dorian_vamp", "reggae_minor_seven", "soul_minor", "rock_stay",
                    "minor_cadence", "mixolydian"),
    # minori, raccolte
    "malinconica": ("minor_pop", "minor_circle", "minor_plagal", "standard_minor", "soul_minor", "fusion_night", "guitar_lament", "hip_fall", "reggae_minor_fall", "liscio_minor", "son_minor",
                    "balkan_dance", "minor_grunge", "wave_fall", "andalusian",
                    "rock_descent", "canon"),
    "nostalgica": ("minor_circle", "minor_plagal", "minor_pop", "standard_descent", "guitar_farewell", "hip_fall", "fusion_night", "reggae_minor_fall", "liscio_minor_fourth", "son_minor", "balkan_dance",
                   "minor_cadence", "wave_fall",
                    "canon", "doo_wop"),
    "sognante": ("dorian_vamp", "minor_plagal", "minor_pop", "standard_descent", "fusion_dorian", "guitar_nocturne", "hip_night", "psych_dorian", "wave_fall", "grunge_drop", "minor_251"),
    "misteriosa": ("phrygian", "minor_cadence", "minor_deceptive", "fusion_steps", "standard_descent", "hip_dark", "psych_dorian", "minor_251", "guitar_nocturne", "balkan_kolo", "wave_fall", "son_vamp_minor",
                   "reggae_minor_two",
                    "minor_three", "metal_tritone", "minor_plagal", "andalusian"),
    "ipnotica": ("dorian_vamp", "phrygian", "funk_minor", "minor_plagal", "fusion_dorian", "hip_night", "psych_dorian", "minor_rock", "reggae_minor_two", "minor_three",
                    "balkan_sirba"),
    "sensuale": ("dorian_vamp", "minor_plagal", "soul_minor", "minor_251", "standard_minor", "funk_minor", "fusion_night", "hip_night", "son_vamp_minor", "guitar_nocturne", "reggae_minor_roots", "minor_circle"),
}
# il blues acustico: il giro veloce per chi ride, quello fermo per chi rimugina, le otto battute per chi racconta (core.blues_delta)
for _mood, _progs in {"allegra": ("delta_quick",), "giocosa": ("delta_quick", "delta_eight"), "serena": ("delta_eight",), "sensuale": ("delta_still", "delta_minor_eight"),
                      "malinconica": ("delta_twelve", "delta_minor_twelve"), "nostalgica": ("delta_eight", "delta_minor_eight"), "calma": ("delta_twelve",),
                      "intima": ("delta_eight", "delta_minor_eight"), "oscura": ("delta_still", "delta_minor_twelve"), "tesa": ("delta_still", "delta_minor_eight")}.items():
    _MOOD_PROGS[_mood] = (*_MOOD_PROGS[_mood], *_progs)

# ragtime, klezmer, gospel, flamenco, rumba, salsa: i giri per le atmosfere accese, quelli per le raccolte, quelli per le scure
for _moods, _names in (
        (("allegra", "festosa", "giocosa", "energica", "avventurosa", "grintosa", "epica"),
         ("rag_home", "rag_bright", "rag_turn", "rag_trio", "rag_minor", "rag_answer", "rag_stroll", "klez_bright_dance", "klez_home", "klez_dance", "klez_turns", "gospel_circle", "gospel_home", "gospel_shout",
          "gospel_minor_river", "flam_joy_song", "flam_home", "flam_fall", "rumba_sun", "rumba_fall", "rumba_song", "salsa_garden", "salsa_street")),
        (("calma", "romantica", "serena", "intima", "solenne", "elegante", "nostalgica", "sognante", "sensuale"),
         ("rag_circle", "rag_dim", "rag_trio_soft", "rag_trio_song", "rag_minor_down", "gospel_plea", "gospel_minor_walk", "klez_bright", "klez_sway", "klez_minor", "klez_light", "gospel_river", "gospel_lift",
          "gospel_minor", "flam_joy", "flam_song", "rumba_walk", "rumba_night", "rumba_open", "salsa_sun", "salsa_harbor")),
        (("malinconica", "tesa", "drammatica", "misteriosa", "oscura", "ipnotica"),
         ("rag_minor_down", "rag_trio_soft", "klez_sway", "klez_minor", "gospel_minor", "flam_home", "flam_deep", "rumba_fall", "rumba_open", "salsa_harbor"))):
    for _mood in _moods:
        _MOOD_PROGS[_mood] += _names


# il timbro degli strumenti della melodia (gli altri sono neutri)
_TONE = {"warm": ("Oboe", "Clarinet", "Cello", "Violin", "Fiddle", "Tenor_Sax", "Alto_Sax", "Harmonica", "Nylon_Guitar", "Acoustic_Guitar_Steel"),
         "bright": ("Flute", "Trumpet", "Lead", "Clean_Guitar", "Marimba", "Trombone")}

_NO_TONE_GENRES = ("rock", "punk", "metal")

# i generi dove un'atmosfera puo' aggiungere un tappeto o i fiati (non nelle bande, nel rock e nei generi di danza)
_ADD_PART_GENRES = ("pop", "ballata", "ballata68", "valzer", "bossa", "soul", "lofi", "elettronica", "orchestrale", "disco", "funk", "jazz", "swing")

_MOOD_DRUM_GENRES = ("pop", "rock", "country")

# gli strumenti di ogni organico (nomi che st-language riconosce, con il trattino basso)
_ENSEMBLE_PARTS = {
    "piano": {"comp": "Piano"},
    "acustica": {"comp": "Piano", "comp2": "Nylon_Guitar", "bass": "Bass", "drums": "Drums", "melody": "Flute"},
    "elettrica": {"comp": "Clean_Guitar", "comp2": "Electric_Piano_1", "bass": "Bass", "drums": "Drums", "melody": "Lead"},
    "elettronica": {"comp": "Pad", "comp2": "Electric_Piano_1", "bass": "Synth_Bass_1", "drums": "Drums", "melody": "Lead"},
    "orchestra": {"comp": "Strings", "comp2": "Harp", "horn": "French_Horn", "bass": "Cello", "melody": "Oboe"},
}

# Il genere: metrica, tempo, stile di batteria, di basso, di accompagnamento (e un secondo), stile di melodia,
# organico di partenza, forma, atmosfere ammesse e, se serve, i giri armonici che lo caratterizzano
# {"major": (strofa, ritornello, ponte), "minor": (...)}. «dist»: chitarre distorte.
GENRES_DATA = {
    "pop": dict(meter="4/4", bpm=104, drums="rock", bass="root_fifth", comp="arpeggio_up", comp2="block_chords", melody="cantabile",
                ens="acustica", form="canzone", moods=("allegra", "malinconica", "tesa", "epica", "calma", "romantica", "nostalgica", "festosa", "sognante", "giocosa", "serena", "energica", "avventurosa")),
    "rock": dict(meter="4/4", bpm=122, drums="rock", bass="eighths", comp="power_chords", comp2="block_chords", melody="vivace",
                 ens="elettrica", form="canzone", dist=True, moods=("allegra", "tesa", "epica", "oscura", "festosa", "malinconica", "drammatica", "energica", "avventurosa")),
    "ballata": dict(meter="4/4", bpm=72, drums="halftime", bass="root", comp="arpeggio_up", comp2="sustained", melody="ballata",
                    ens="acustica", form="ponte", moods=("malinconica", "calma", "romantica", "nostalgica", "epica", "sognante", "solenne", "serena", "sensuale")),
    "bossa": dict(meter="4/4", bpm=128, drums="bossa", bass="bossa", comp="bossa_comp", comp2="block_chords", melody="cantabile",
                  ens="acustica", form="canzone", moods=("allegra", "calma", "romantica", "nostalgica", "malinconica", "sognante", "serena", "sensuale", "giocosa"),
                  prog={"major": ("jazz_251", "turnaround", "circle"), "minor": ("minor_251", "minor_circle", "minor_251")}),
    "jazz": dict(meter="4/4", bpm=140, drums="swing", bass="walking", comp="quarter_chords", comp2="block_chords", melody="aaba",
                 ens="acustica", form="aaba", moods=("allegra", "malinconica", "calma", "romantica", "nostalgica", "misteriosa", "sognante", "serena", "sensuale", "giocosa"),
                 prog={"major": ("jazz_251", "rhythm_changes", "jazz_251"), "minor": ("minor_251", "minor_251", "minor_circle")}),
    "swing": dict(meter="4/4", bpm=160, drums="swing", bass="walking", comp="quarter_chords", comp2="block_chords", melody="vivace",
                  ens="acustica", form="aaba", moods=("allegra", "festosa", "romantica", "nostalgica", "malinconica", "giocosa", "energica"),
                  prog={"major": ("rhythm_changes", "jazz_251", "turnaround"), "minor": ("minor_251", "minor_circle", "minor_251")}),
    "funk": dict(meter="4/4", bpm=108, drums="funk", bass="funk16", comp="funk_stab", comp2="scratch", melody="vivace",
                 ens="elettrica", form="canzone", moods=("allegra", "tesa", "festosa", "oscura", "misteriosa", "giocosa", "energica", "sensuale"),
                 prog={"major": ("funk_vamp", "funk_walk", "gospel"), "minor": ("dorian_vamp", "funk_minor", "dorian_vamp")}),
    "soul": dict(meter="4/4", bpm=92, drums="soul", bass="motown", comp="soul_comp", comp2="sustained", melody="ballata",
                 ens="acustica", form="canzone", moods=("allegra", "malinconica", "romantica", "nostalgica", "calma", "festosa", "solenne", "sensuale", "serena"),
                 prog={"major": ("soul_turn", "gospel", "soul_plagal"), "minor": ("soul_minor", "minor_cadence", "minor_circle")}),
    "disco": dict(meter="4/4", bpm=118, drums="disco", bass="octaves", comp="funk_stab", comp2="quarter_chords", melody="vivace",
                  ens="elettrica", form="canzone", moods=("allegra", "festosa", "romantica", "malinconica", "giocosa", "energica", "sensuale"),
                  prog={"major": ("circle", "pop", "royal_road"), "minor": ("minor_circle", "minor_pop", "minor_cadence")}),
    "lofi": dict(meter="4/4", bpm=80, drums="hiphop", bass="root", comp="broken_chord", comp2="sustained", melody="ballata",
                 ens="elettronica", form="canzone", moods=("calma", "malinconica", "nostalgica", "sognante", "romantica", "misteriosa", "serena", "sensuale", "ipnotica"),
                 prog={"major": ("jazz_251", "gospel", "turnaround"), "minor": ("minor_251", "dorian_vamp", "minor_pop")}),
    "elettronica": dict(meter="4/4", prog={"major": ("pop", "deceptive", "deceptive"), "minor": ("minor_pop", "minor_rock", "minor_rock")},
                       bpm=124, drums="disco", bass="octaves", comp="sustained", comp2="arpeggio_up", melody="vivace",
                        ens="elettronica", form="canzone", moods=("allegra", "tesa", "epica", "oscura", "sognante", "misteriosa", "festosa", "drammatica", "energica", "avventurosa", "ipnotica")),
    "orchestrale": dict(meter="4/4", prog={"major": ("canon", "deceptive", "deceptive"), "minor": ("minor_cadence", "minor_circle", "minor_circle")},
                       bpm=92, drums=None, bass="root", comp="sustained", comp2="arpeggio_up", melody="cantabile",
                        ens="orchestra", form="ponte", moods=MOODS),
    "blues": dict(meter="4/4", bpm=96, drums="shuffle", bass="blues", comp="quarter_chords", comp2="block_chords", melody="vivace",
                  ens="elettrica", form="blues", moods=("allegra", "malinconica", "tesa", "oscura", "calma", "nostalgica", "sensuale", "drammatica"),
                  prog={"major": ("blues_12", "blues_12", "blues_12"), "minor": ("minor_blues_12", "minor_blues_12", "minor_blues_12")}),
    "reggae": dict(meter="4/4", bpm=76, drums="reggae", bass="reggae", comp="skank_chords", comp2="organ_bubble", melody="cantabile",
                   ens="elettrica", form="canzone", moods=("allegra", "calma", "festosa", "nostalgica", "sognante", "serena", "giocosa", "ipnotica", "sensuale"),
                   prog={"major": ("three_chord", "pop", "mixolydian"), "minor": ("minor_three", "minor_pop", "minor_cadence")}),
    "country": dict(meter="4/4", bpm=108, drums="country", bass="walk_up", comp="boom_chick", comp2="banjo_roll", melody="cantabile",
                    ens="acustica", form="canzone", moods=("allegra", "festosa", "malinconica", "nostalgica", "calma", "romantica", "giocosa", "serena", "avventurosa"),
                    prog={"major": ("three_chord", "pop", "canon"), "minor": ("minor_pop", "minor_three", "minor_cadence")}),
    "punk": dict(meter="4/4", bpm=170, drums="punk", bass="eighths", comp="power_chords", comp2="block_chords", melody="vivace",
                 ens="elettrica", form="canzone", dist=True, moods=("tesa", "allegra", "epica", "oscura", "festosa", "energica", "giocosa", "drammatica"),
                 prog={"major": ("three_chord", "rock", "mixolydian"), "minor": ("minor_three", "minor_rock", "minor_three")}),
    "metal": dict(meter="4/4", bpm=150, drums="metal", bass="eighths", comp="metal_gallop", comp2="block_chords", melody="vivace",
                  ens="elettrica", form="canzone", dist=True, moods=("tesa", "epica", "oscura", "misteriosa", "drammatica", "energica", "avventurosa"),
                  prog={"major": ("mixolydian", "rock", "mixolydian"), "minor": ("metal_phrygian", "minor_epic", "metal_fall")}),
    "rocknroll": dict(meter="4/4", bpm=150, drums="rocknroll", bass="boogie", comp="boogie_piano", comp2="chuck_guitar", melody="vivace",
                      ens="elettrica", form="canzone", moods=("allegra", "festosa", "nostalgica", "tesa", "giocosa", "energica"),
                      prog={"major": ("blues_12", "blues_12", "blues_12"), "minor": ("minor_blues_12", "minor_blues_12", "minor_blues_12")}),
    "samba": dict(meter="4/4", bpm=100, drums="samba", bass="bossa", comp="bossa_comp", comp2="montuno", melody="vivace",
                  ens="acustica", form="canzone", moods=("allegra", "festosa", "romantica", "calma", "giocosa", "energica", "sensuale"),
                  prog={"major": ("jazz_251", "pop", "circle"), "minor": ("minor_251", "minor_circle", "minor_251")}),
    "chacha": dict(meter="4/4", bpm=112, drums="cha_cha", bass="tumbao", comp="montuno", comp2="block_chords", melody="cantabile",
                   ens="acustica", form="canzone", moods=("allegra", "festosa", "romantica", "nostalgica", "giocosa", "sensuale", "energica"),
                   prog={"major": ("liscio_short", "guajira", "son_vamp"), "minor": ("son_minor", "son_vamp_minor", "son_minor")}),
    "valzer": dict(meter="3/4", bpm=96, drums="waltz", bass="waltz", comp="waltz_comp", comp2="sustained", melody="cantabile",
                   ens="acustica", form="canzone", moods=("allegra", "romantica", "nostalgica", "malinconica", "festosa", "epica", "solenne", "giocosa", "serena")),
    "marcia": dict(meter="4/4", prog={"major": ("liscio_second", "liscio_fourth", "liscio_long"), "minor": ("liscio_minor", "liscio_minor_fourth", "liscio_long")},
                  bpm=112, drums="march", bass="two_feel", comp="quarter_chords", comp2="block_chords", melody="vivace",
                   ens="orchestra", form="canzone", moods=("allegra", "epica", "festosa", "tesa", "solenne", "giocosa", "energica", "avventurosa"), drums_in_orchestra=True),
    "ballata68": dict(meter="6/8", bpm=66, drums="ballad_68", bass="root", comp="arpeggio_68", comp2="sustained", melody="ballata",
                      ens="acustica", form="ponte", moods=("malinconica", "romantica", "nostalgica", "calma", "sognante", "epica", "solenne", "serena", "sensuale")),
    "afro68": dict(meter="6/8", bpm=96, drums="afro_68", bass="two_feel", comp="arpeggio_68", comp2="block_chords", melody="cantabile",
                   ens="acustica", form="canzone", moods=("allegra", "festosa", "sognante", "misteriosa", "calma", "giocosa", "energica", "ipnotica", "avventurosa")),
    "balcanico78": dict(meter="7/8", bpm=140, drums="balkan_78", bass="eighths", comp="block_chords", comp2="quarter_chords", melody="vivace",
                        ens="acustica", form="canzone", moods=("allegra", "festosa", "tesa", "misteriosa", "epica", "giocosa", "energica", "drammatica", "avventurosa", "ipnotica"),
                        prog={"major": ("balkan_hijaz", "balkan_brass", "balkan_brass"), "minor": ("balkan_sirba", "balkan_kolo", "balkan_kolo")}),
    # --- quinta revisione: generi nuovi ---
    "ska": dict(meter="4/4", bpm=160, drums="ska", bass="walking", comp="skank_chords", comp2="skank_chords", melody="vivace",
                ens="elettrica", form="canzone", moods=("allegra", "festosa", "giocosa", "energica", "tesa", "grintosa"),
                prog={"major": ("three_chord", "half_cadence", "doo_wop"), "minor": ("minor_three", "minor_cadence", "andalusian")}),
    # grunge: la strofa pulita e piano (la chitarra pulita in arpeggio), il ritornello distorto e forte
    # il grunge con i power chord che scivolano (I-IV-bIII-bVI), la strofa pulita e il ritornello
    # distorto, il basso che martella a ottavi
    "grunge": dict(meter="4/4", bpm=112, drums="rock", bass="eighths", comp="power_chords", comp2="arpeggio_up", melody="vivace",
                   ens="elettrica", form="canzone", dist=True, moods=("tesa", "malinconica", "oscura", "drammatica", "epica", "grintosa"),
                   tracks={"pad": "Chitarra2"},
                   prog={"major": ("grunge_chromatic", "grunge_chromatic", "borrowed_flat6"), "minor": ("minor_grunge", "minor_grunge", "grunge_crawl")}),
    "hiphop": dict(meter="4/4", bpm=90, drums="hiphop", bass="root", comp="broken_chord", comp2="sustained", melody="vivace",
                   ens="elettronica", form="canzone", moods=("tesa", "oscura", "malinconica", "calma", "misteriosa", "energica", "allegra", "sensuale", "grintosa"),
                   prog={"major": ("jazz_251", "gospel", "pop"), "minor": ("dorian_vamp", "minor_pop", "minor_three")}),
    # il liscio: la fisarmonica canta, il clarinetto le fa la seconda voce in terze, chitarra e basso fanno l'«um-pa»
    "polka": dict(meter="4/4", bpm=124, drums="polka", bass="polka", comp="boom_chick", comp2="sustained", melody="vivace",
                  ens="acustica", form="ponte", moods=("allegra", "festosa", "giocosa", "nostalgica", "romantica", "serena"),
                  prog={"major": ("liscio_long", "liscio_fourth", "liscio_long"),
                        "minor": ("liscio_minor", "liscio_minor_fourth", "liscio_long")}),
    "mazurka": dict(meter="3/4", bpm=150, drums="mazurka", bass="waltz", comp="waltz_comp", comp2="sustained", melody="cantabile",
                    ens="acustica", form="canzone", moods=("allegra", "romantica", "nostalgica", "malinconica", "festosa", "serena", "giocosa"),
                    prog={"major": ("liscio_long", "liscio_fourth", "liscio_second"), "minor": ("liscio_minor", "liscio_minor_fourth", "liscio_long")}),
    "tarantella": dict(meter="6/8", bpm=170, drums="tarantella", bass="two_feel", comp="arpeggio_68", comp2="sustained", melody="vivace",
                       ens="acustica", form="canzone", moods=("allegra", "festosa", "giocosa", "energica", "tesa", "drammatica"),
                       prog={"major": ("liscio_fourth", "liscio_long", "liscio_long"), "minor": ("minor_cadence", "andalusian", "liscio_long")}),
    # strumento solo: la melodia (la mano destra) e l'accompagnamento (la sinistra) sullo stesso strumento, in due tracce
    "pianosolo": dict(meter="4/4", bpm=84, drums=None, bass="root", comp="arpeggio_up", comp2="sustained", melody="cantabile",
                      ens="piano", form="ponte", tracks={"melody": "right", "comp": "left"},
                      moods=("calma", "romantica", "malinconica", "nostalgica", "serena", "sognante", "intima", "allegra", "giocosa")),
    "chitarrasola": dict(meter="4/4", bpm=92, drums=None, bass="root", comp="travis", comp2="sustained", melody="cantabile",
                         ens="acustica", form="ponte", tracks={"melody": "melody", "comp": "accomp"},
                         moods=("calma", "romantica", "malinconica", "nostalgica", "serena", "sognante", "intima", "allegra", "giocosa"),
                         prog={"major": ("guitar_descent", "guitar_serenade", "guitar_shadow"),
                               "minor": ("guitar_lament", "guitar_farewell", "guitar_descent")}),
    # classica: le forme
    "minuetto": dict(meter="3/4", bpm=116, drums=None, bass="waltz", comp="waltz_comp", comp2="sustained", melody="cantabile",
                     ens="orchestra", form="binaria", moods=("allegra", "solenne", "serena", "romantica", "giocosa", "nostalgica", "malinconica"),
                     prog={"major": ("three_chord", "circle", "half_cadence"), "minor": ("minor_cadence", "minor_circle", "minor_three")}),
    "preludio": dict(meter="4/4", bpm=72, drums=None, bass="root", comp="prelude_arpeggio", comp2="sustained", melody="nessuna",
                     ens="piano", form="ponte",
                     moods=("calma", "serena", "malinconica", "sognante", "solenne", "nostalgica", "misteriosa", "romantica"),
                     prog={"major": ("circle", "canon", "royal_road"), "minor": ("minor_circle", "andalusian", "minor_cadence")}),
    "corale": dict(meter="4/4", bpm=66, drums=None, bass="root", comp="chorale", comp2="sustained", melody="ballata",
                   ens="orchestra", form="binaria", tracks={"melody": "soprano", "comp": "inner", "bass": "pedal"},
                   moods=("solenne", "serena", "calma", "malinconica", "epica", "intima", "romantica"),
                   prog={"major": ("canon", "plagal", "ballad"), "minor": ("minor_cadence", "minor_plagal", "minor_circle")}),
    # big band: il tema a riff (core.melody_bigband) con la sezione dei sassofoni a blocchi sotto, gli ottoni che rispondono nei
    # buchi del riff, la chitarra a quattro colpi, il pianoforte rado in levare (core.bigband)
    "bigband": dict(meter="4/4", bpm=150, drums="swing", bass="walking", comp="quarter_chords", comp2="piano_fills", melody="aaba",
                    ens="acustica", form="aaba", moods=("allegra", "festosa", "romantica", "nostalgica", "energica", "giocosa", "sensuale"),
                    prog={"major": ("rhythm_changes", "jazz_251", "turnaround"), "minor": ("minor_251", "minor_circle", "minor_251")}),
    # fusion: il groove funk, accordi con le none e le tredicesime, il lead synth, la scala modale
    "fusion": dict(meter="4/4", bpm=108, drums="funk", bass="funk16", comp="rootless", comp2="sustained", melody="vivace",
                   ens="elettrica", form="canzone", moods=("allegra", "energica", "misteriosa", "sognante", "tesa", "sensuale", "avventurosa", "ipnotica"),
                   prog={"major": ("fusion_groove", "fusion_sunny", "fusion_climb"), "minor": ("fusion_dorian", "fusion_flight", "fusion_night")}),
    # new wave: il basso synth a ottavi, la chitarra pulita col chorus in arpeggio, il tappeto del polysynth, la batteria elettronica
    "newwave": dict(meter="4/4", bpm=128, drums="rock", bass="eighths", comp="arpeggio_up", comp2="sustained", melody="cantabile",
                    ens="elettronica", form="canzone", moods=("malinconica", "tesa", "oscura", "sognante", "energica", "allegra", "misteriosa", "nostalgica"),
                    prog={"major": ("pop", "royal_road", "borrowed_flat6"), "minor": ("minor_pop", "minor_epic", "dorian_vamp")}),
    # rock psichedelico: l'organo, la chitarra arpeggiata, il fuzz o il sitar, i giri modali, delay e riverbero lunghi
    "psichedelico": dict(meter="4/4", bpm=104, drums="rock", bass="root_fifth", comp="block_chords", comp2="arpeggio_up", melody="vivace",
                         ens="elettrica", form="ponte", moods=("sognante", "misteriosa", "ipnotica", "oscura", "tesa", "epica", "allegra", "avventurosa"),
                         prog={"major": ("mixolydian", "psych_flat3", "psych_climb"), "minor": ("dorian_vamp", "psych_dorian", "phrygian")}),
    # il jazz modale: un accordo fermo per otto battute, il ponte in un'altra tonalita' (core.modale)
    "modale": dict(meter="4/4", bpm=132, drums="swing", bass="walking", comp="quarter_chords", comp2="block_chords", melody="cantabile",
                   ens="acustica", form="canzone",
                   moods=("misteriosa", "calma", "sognante", "ipnotica", "malinconica", "nostalgica", "tesa", "sensuale", "elegante", "intima", "energica", "serena"),
                   prog={"major": ("modal_lydian", "modal_lydian", "modal_lydian"), "minor": ("modal_dorian", "modal_dorian", "modal_dorian")}),
    # il blues acustico: l'armonica, una chitarra che risponde, il piede sulle assi (core.blues_delta)
    "bluesacustico": dict(meter="4/4", bpm=88, drums="shuffle", bass="root_fifth", comp="travis", comp2="block_chords", melody="cantabile",
                          ens="acustica", form="canzone",
                          moods=("malinconica", "nostalgica", "calma", "allegra", "intima", "oscura", "serena", "giocosa", "sensuale", "tesa"),
                          prog={"major": ("delta_twelve",) * 3, "minor": ("delta_minor_twelve",) * 3}),
    # il folk rurale: la chitarra a dita e una voce cantabile sugli stessi giri, il blues prima del blues (core.blues_acustico)
    "rurale": dict(meter="4/4", bpm=88, drums="shuffle", bass="root_fifth", comp="travis", comp2="block_chords", melody="cantabile",
                   ens="acustica", form="canzone",
                   moods=("malinconica", "nostalgica", "calma", "allegra", "intima", "oscura", "serena", "giocosa", "sensuale", "tesa"),
                   prog={"major": ("country_twelve",) * 3, "minor": ("minor_twelve",) * 3}),
    # il folk d'autore: la ballata raccontata, la chitarra a pizzico, l'armonica (core.folk)
    "folk": dict(meter="4/4", bpm=100, drums="rock", bass="root_fifth", comp="travis", comp2="sustained", melody="cantabile",
                 ens="acustica", form="canzone",
                 moods=("nostalgica", "malinconica", "calma", "serena", "intima", "romantica", "sognante", "allegra", "avventurosa", "solenne", "festosa", "drammatica"),
                 prog={"major": ("folk_ballad", "folk_refrain", "folk_ballad"), "minor": ("folk_dorian", "folk_dark_refrain", "folk_dorian")}),
    # la sinfonica classica: la forma sonata, i due temi e lo sviluppo (core.sinfonica). Il secondo tema e' sempre in maggiore,
    # lo sviluppo sempre in minore
    "sinfonica": dict(meter="4/4", bpm=120, drums=None, bass="root", comp="block_chords", comp2="sustained", melody="cantabile",
                      ens="orchestra", form="canzone",
                      moods=("allegra", "solenne", "drammatica", "giocosa", "serena", "elegante", "romantica", "malinconica", "tesa", "festosa", "energica", "epica", "calma"),
                      prog={"major": ("symph_period", "symph_song", "symph_sequence"), "minor": ("symph_storm", "symph_song", "symph_sequence")}),
    # il quartetto d'archi: due temi e una conversazione a quattro voci (core.quartetto). Le tonalita' sono quelle della sinfonica
    "quartetto": dict(meter="4/4", bpm=112, drums=None, bass="root", comp="block_chords", comp2="sustained", melody="cantabile",
                      ens="orchestra", form="canzone", tracks={"melody": "violin1", "comp": "violin2"},
                      moods=("elegante", "serena", "giocosa", "allegra", "malinconica", "nostalgica", "drammatica", "tesa", "calma", "romantica", "intima", "solenne", "energica"),
                      prog={"major": ("quartet_period", "quartet_song", "quartet_talk"), "minor": ("quartet_shade", "quartet_song", "quartet_talk")}),
    # il concerto barocco: il ritornello dell'orchestra e gli episodi del solista (core.concerto)
    "concerto": dict(meter="4/4", bpm=98, drums=None, bass="walking", comp="block_chords", comp2="broken_chord", melody="vivace",
                     ens="orchestra", form="canzone",
                     moods=("allegra", "energica", "festosa", "giocosa", "solenne", "elegante", "avventurosa", "drammatica", "tesa", "serena", "malinconica"),
                     prog={"major": ("concerto_solo", "concerto_tutti", "concerto_dark"), "minor": ("concerto_minor_solo", "concerto_minor_tutti", "concerto_light")}),
    # il notturno: la sinistra che si apre e la destra che canta e fiorisce (core.notturno), in due tracce come il pianoforte solo
    "notturno": dict(meter="4/4", bpm=68, drums=None, bass="root", comp="arpeggio_up", comp2="sustained", melody="cantabile",
                     ens="piano", form="ponte", tracks={"melody": "right", "comp": "left"},
                     moods=("malinconica", "sognante", "calma", "romantica", "nostalgica", "intima", "serena", "misteriosa", "drammatica"),
                     prog={"major": ("nocturne_song", "nocturne_song", "nocturne_veil"), "minor": ("nocturne_night", "nocturne_night", "nocturne_dawn")}),
    # il reel irlandese: crome senza fermarsi, due parti ripetute, poi un altro reel (core.reel)
    "reel": dict(meter="4/4", bpm=208, drums="rock", bass="root_fifth", comp="boom_chick", comp2="sustained", melody="vivace",
                 ens="acustica", form="canzone",
                 moods=("allegra", "festosa", "energica", "giocosa", "avventurosa", "nostalgica", "malinconica", "misteriosa", "serena"),
                 prog={"major": ("reel_home", "reel_high", "reel_home"), "minor": ("reel_dorian", "reel_minor_high", "reel_dorian")}),
    # il tango: il marcato, la sincope, il trio in maggiore, i due colpi (core.tango)
    "tango": dict(meter="4/4", bpm=122, drums=None, bass="root_fifth", comp="quarter_chords", comp2="sustained", melody="cantabile",
                  ens="acustica", form="canzone",
                  moods=("drammatica", "malinconica", "sensuale", "tesa", "romantica", "nostalgica", "oscura", "elegante", "misteriosa", "grintosa", "allegra", "energica"),
                  prog={"major": ("tango_bright", "tango_bright_song", "tango_trio"), "minor": ("tango_first", "tango_song", "tango_trio")}),
    # la canzone napoletana: la strofa in minore, il ritornello in maggiore, il mandolino (core.napoletana)
    "napoletana": dict(meter="4/4", bpm=84, drums=None, bass="root_fifth", comp="travis", comp2="sustained", melody="cantabile",
                       ens="acustica", form="canzone", tracks={"melody": "mandolin", "comp2": "mandolin"},
                       moods=("romantica", "nostalgica", "malinconica", "serena", "allegra", "drammatica", "intima", "festosa", "solenne", "sognante"),
                       prog={"major": ("naples_sea", "naples_refrain", "naples_sea"), "minor": ("naples_verse", "naples_refrain", "naples_verse")}),
    # il ragtime: il pianoforte da solo, le quattro parti col trio alla quarta (core.ragtime)
    "ragtime": dict(meter="4/4", bpm=88, drums=None, bass="root", comp="stride", comp2="sustained", melody="vivace",
                    ens="piano", form="canzone", tracks={"melody": "right", "comp": "left"},
                    moods=("allegra", "giocosa", "festosa", "energica", "nostalgica", "elegante", "serena", "malinconica"),
                    prog={"major": ("rag_home", "rag_turn", "rag_trio"), "minor": ("rag_minor", "rag_minor_turn", "rag_trio")}),
    # il klezmer: il modo frigio di dominante, il tamburo del bulgar, i tre colpi (core.klezmer)
    "klezmer": dict(meter="4/4", bpm=126, drums="rock", bass="root_fifth", comp="boom_chick", comp2="sustained", melody="vivace",
                    ens="acustica", form="canzone",
                    moods=("festosa", "allegra", "energica", "giocosa", "malinconica", "nostalgica", "misteriosa", "drammatica", "avventurosa"),
                    prog={"major": ("klez_bright", "klez_bright_dance", "klez_bright_third"), "minor": ("klez_home", "klez_dance", "klez_light")}),
    # il gospel: il solista e il coro che risponde, le mani, l'ultimo ritornello un semitono sopra (core.gospel)
    "gospel": dict(meter="4/4", bpm=92, drums="shuffle", bass="root_fifth", comp="quarter_chords", comp2="sustained", melody="cantabile",
                   ens="elettrica", form="canzone",
                   moods=("festosa", "solenne", "allegra", "energica", "serena", "intima", "epica", "malinconica", "nostalgica"),
                   prog={"major": ("gospel_walk", "gospel_lift", "gospel_walk"), "minor": ("gospel_minor", "gospel_minor_lift", "gospel_minor")}),
    # il flamenco: dodici tempi in quattro battute di tre quarti, la cadenza andalusa, le mani (core.flamenco)
    "flamenco": dict(meter="3/4", bpm=176, drums="mazurka", bass="waltz", comp="waltz_comp", comp2="sustained", melody="vivace",
                     ens="acustica", form="canzone", tracks={"comp": "guitar2"},
                     moods=("drammatica", "energica", "sensuale", "tesa", "malinconica", "oscura", "festosa", "allegra", "misteriosa", "grintosa"),
                     prog={"major": ("flam_joy", "flam_joy_song", "flam_joy"), "minor": ("flam_home", "flam_fall", "flam_song")}),
    # la rumba gitana: il ventaglio della chitarra, le mani in contrattempo (core.flamenco)
    "rumba": dict(meter="4/4", bpm=108, drums="rock", bass="root_fifth", comp="quarter_chords", comp2="sustained", melody="vivace",
                  ens="acustica", form="canzone", tracks={"comp": "guitar2"},
                  moods=("festosa", "allegra", "energica", "sensuale", "giocosa", "romantica", "nostalgica", "malinconica", "grintosa"),
                  prog={"major": ("rumba_sun", "rumba_party", "rumba_sun"), "minor": ("rumba_fall", "rumba_song", "rumba_fall")}),
    # la salsa: la clave, il montuno, il mambo degli ottoni (core.salsa)
    "salsa": dict(meter="4/4", bpm=184, drums="cha_cha", bass="tumbao", comp="montuno", comp2="block_chords", melody="vivace",
                  ens="acustica", form="canzone",
                  moods=("festosa", "energica", "allegra", "sensuale", "romantica", "giocosa", "nostalgica", "grintosa", "elegante"),
                  prog={"major": ("salsa_sun", "salsa_coro", "guajira"), "minor": ("salsa_street", "salsa_minor_coro", "salsa_minor_vamp")}),
}

# i generi a strumento solo e quelli della classica: niente seconda voce, tappeto o fiati aggiunti dall'atmosfera
_SOLO_GENRES = ("pianosolo", "chitarrasola", "preludio", "corale", "minuetto", "modale", "bluesacustico", "rurale", "sinfonica", "quartetto", "concerto", "notturno", "reel", "tango", "napoletana", "ragtime", "klezmer", "gospel", "flamenco", "rumba", "salsa")

# la melodia di un genere in ogni sezione: l'hip hop ha il «campione», un riff breve che si ripete e lascia spazio
_GENRE_MAIN_MELODY = {"hiphop": "melody_riff"}

# dove l'atmosfera non aggiunge settime: gli accordi sono parte dello stile (la settima maggiore sulla tonica minore ne farebbe altro)
_OWN_CHORD_GENRES = ("tango", "napoletana", "flamenco", "rumba", "salsa")
_GENRE_CHORD_COLOR = {"fusion": "extended", "bigband": "seventh"}     # gli accordi del genere: none e tredicesime, le settime

_SLAP_BASS_STYLES = ("funk16",)

_LOW_COMP_STYLES = ("power_chords", "metal_gallop")

_GENRE_HORN_OCTAVE = {"bigband": 3}

# il basso che martella la fondamentale a ottavi, senza pause, rivolti o note di passaggio: il punk; e l'«um-pa» della polka
# (fondamentale sull'1, quinta sul 3), che la variazione casuale rompeva con pause e note tolte
_STEADY_BASS_GENRES = ("chacha", "punk", "grunge", "polka")
# la chitarra a crome tutte uguali, senza pause ne' legature a caso
_STEADY_COMP_GENRES = ("punk",)

_ACOUSTIC_BASSES = ("Contrabass", "Acoustic_Bass")

_ALWAYS_NORMAL = ("pianosolo", "chitarrasola", "preludio", "corale", "minuetto", "notturno", "ragtime")

# le parti che non si diradano nelle sezioni leggere: l'arpeggio pulito della strofa del grunge (leggero diventava note lunghe,
# e la strofa e' proprio la chitarra pulita che arpeggia)
# (e l'ostinato dell'organo, l'arpeggio della chitarra: l'arpeggio leggero diventava note lunghe)
_PART_ALWAYS_NORMAL = {("grunge", "comp2"), ("psichedelico", "comp"), ("newwave", "comp")}

# lo spostamento del centro delle frasi per sezione, in semitoni
# (la strofa resta dov'e': piu' in basso finirebbe dentro l'arpeggio della chitarra pulita)
_SECTION_LIFT: dict = {}

# il grunge, misurato coi suoni veri: la strofa (chitarra pulita) sta sotto, il ritornello 5 dB sopra, col muro di chitarre
# (prima la pulita copriva tutto e il ritornello era piu' piano della strofa)
# la new wave: gli archi sintetici e il riff del synth stavano dieci e tre dB sotto la band
_GENRE_PART_VELOCITY = {("modale", "bass"): 0.92, ("bluesacustico", "comp"): 1.14, ("rurale", "comp"): 1.14, ("bluesacustico", "drums"): 0.8, ("rurale", "drums"): 0.8,
                         ("folk", "comp"): 1.1, ("folk", "melody"): 1.12, ("bluesacustico", "melody"): 1.1, ("rurale", "melody"): 1.1, ("sinfonica", "melody"): 1.06, ("folk", "comp2"): 1.3, ("folk", "horn"): 1.42, ("folk", "bass"): 0.86, ("folk", "drums"): 0.82,
                         ("sinfonica", "comp"): 1.08, ("sinfonica", "reed"): 0.8, ("sinfonica", "low_reed"): 0.82, ("sinfonica", "trumpet"): 0.74, ("sinfonica", "comp2"): 0.74, ("sinfonica", "horn"): 0.76, ("sinfonica", "bass"): 0.92, ("sinfonica", "pad"): 1.28,
                         ("quartetto", "comp2"): 1.1, ("quartetto", "comp"): 1.03, ("quartetto", "bass"): 0.95, ("concerto", "comp2"): 1.25, ("notturno", "comp"): 1.3,
                         ("reel", "melody"): 1.35, ("reel", "bass"): 0.7, ("reel", "comp"): 0.84, ("reel", "comp2"): 1.1, ("reel", "horn"): 0.92, ("reel", "drums"): 0.8,
                         ("tango", "comp"): 0.86, ("tango", "bass"): 0.86, ("tango", "melody"): 1.2, ("tango", "comp2"): 0.98,
                         ("klezmer", "comp"): 0.95, ("klezmer", "comp2"): 0.84, ("klezmer", "bass"): 1.06, ("klezmer", "drums"): 0.92, ("klezmer", "horn"): 0.7,
                         ("gospel", "comp2"): 0.9, ("gospel", "pad"): 0.93, ("gospel", "bass"): 0.8, ("gospel", "melody"): 1.05,
                         ("flamenco", "bass"): 0.76, ("flamenco", "melody"): 1.24, ("flamenco", "comp"): 0.74, ("rumba", "comp"): 0.73, ("rumba", "melody"): 1.32, ("rumba", "bass"): 0.8, ("rumba", "comp2"): 1.07,
                         ("salsa", "bass"): 0.78, ("salsa", "melody"): 1.0, ("salsa", "horn"): 0.9, ("salsa", "comp"): 1.05,
                         ("napoletana", "comp"): 1.02, ("napoletana", "comp2"): 1.0, ("napoletana", "melody"): 1.1, ("napoletana", "bass"): 0.8, ("napoletana", "horn"): 1.15,
                         ("grunge", "comp2"): 0.72, ("grunge", "comp"): 1.02, ("grunge", "pad"): 0.8, ("grunge", "melody"): 1.5,
                         ("rock", "comp"): 1.0, ("rock", "comp2"): 1.1, ("rock", "melody"): 1.45, ("rock", "pad"): 0.95,
                         ("metal", "comp"): 1.02, ("metal", "bass"): 0.9, ("metal", "melody"): 1.45,        # la chitarra ritmica stava 13 dB sotto la batteria
                         ("fusion", "bass"): 0.86, ("fusion", "comp2"): 1.25, ("fusion", "melody"): 1.1, ("balcanico78", "bass"): 0.74, ("balcanico78", "drums"): 0.78, ("balcanico78", "comp"): 0.88, ("balcanico78", "comp2"): 0.58,
                         ("balcanico78", "horn"): 0.8, ("balcanico78", "melody"): 1.08, ("balcanico78", "harm"): 0.75, ("chitarrasola", "comp"): 0.76, ("chitarrasola", "melody"): 1.14,
                         ("reggae", "melody"): 0.86, ("reggae", "comp"): 0.72, ("reggae", "comp2"): 1.15, ("reggae", "bass"): 0.94, ("reggae", "horn"): 0.95, ("hiphop", "comp2"): 1.1,
                         ("soul", "comp2"): 0.9, ("soul", "melody"): 1.2, ("soul", "drums"): 1.05,
                         ("newwave", "pad"): 0.66, ("newwave", "comp2"): 0.7, ("newwave", "drums"): 0.9, ("newwave", "melody"): 1.24,      # il synth che canta stava 6-8 dB sotto il resto
                         ("marcia", "horn"): 1.2, ("marcia", "comp"): 1.05, ("marcia", "comp2"): 1.05, ("marcia", "bass"): 0.88, ("marcia", "melody"): 0.96,
                         ("orchestrale", "pad"): 1.3, ("orchestrale", "comp2"): 1.2, ("orchestrale", "comp"): 0.97, ("orchestrale", "drums"): 0.9,
                         ("elettronica", "comp"): 0.86, ("elettronica", "comp2"): 0.86, ("elettronica", "drums"): 0.82, ("elettronica", "bass"): 0.8, ("elettronica", "melody"): 1.2,      # il tema stava 7-11 dB sotto il resto
                         ("mazurka", "melody"): 1.5, ("mazurka", "bass"): 0.84, ("mazurka", "drums"): 0.84, ("mazurka", "comp"): 0.9, ("mazurka", "harm"): 1.1,
                         ("tarantella", "melody"): 1.42, ("tarantella", "bass"): 0.86, ("tarantella", "drums"): 0.77, ("tarantella", "comp"): 0.95, ("tarantella", "comp2"): 1.15,
                         ("afro68", "pad"): 1.2, ("afro68", "comp"): 1.14, ("afro68", "comp2"): 1.2, ("afro68", "bass"): 0.86, ("afro68", "drums"): 0.86,
                         ("lofi", "comp"): 1.1, ("lofi", "comp2"): 1.1, ("lofi", "bass"): 0.93, ("lofi", "melody"): 1.3,
                         ("punk", "comp"): 0.92, ("punk", "bass"): 0.95, ("punk", "drums"): 0.77, ("punk", "melody"): 1.3,      # la ritmica copriva il canto di 5-7 dB
                         ("disco", "comp2"): 1.05, ("disco", "pad"): 1.3, ("disco", "horn"): 1.04, ("disco", "bass"): 0.9, ("disco", "drums"): 0.88, ("disco", "melody"): 1.08,
                         ("funk", "comp"): 1.0, ("funk", "comp2"): 1.06, ("funk", "horn"): 1.0, ("funk", "melody"): 1.14,
                         ("ballata68", "comp"): 1.3, ("ballata68", "comp2"): 1.45, ("ballata68", "pad"): 1.2, ("ballata68", "bass"): 0.92, ("ballata68", "drums"): 0.85, ("ballata68", "melody"): 1.15,
                         ("samba", "comp"): 0.95, ("samba", "comp2"): 1.16, ("samba", "bass"): 0.88, ("samba", "melody"): 1.15,
                         ("country", "comp"): 1.22, ("country", "comp2"): 1.2, ("country", "bass"): 0.88, ("country", "drums"): 0.92, ("country", "melody"): 1.3, ("country", "harm"): 1.1,
                         ("pop", "comp"): 1.2, ("pop", "comp2"): 1.3, ("pop", "pad"): 1.16, ("pop", "bass"): 0.9, ("pop", "drums"): 0.93, ("pop", "melody"): 1.05,
                         ("ballata", "comp"): 1.28, ("ballata", "comp2"): 1.45, ("ballata", "pad"): 1.1, ("ballata", "bass"): 0.92, ("ballata", "drums"): 0.86, ("ballata", "melody"): 1.08,
                         ("bigband", "comp"): 1.04, ("swing", "comp"): 1.12, ("swing", "horn"): 0.92, ("bossa", "comp"): 1.08, ("bossa", "comp2"): 1.25, ("bigband", "comp2"): 1.05, ("bigband", "bass"): 0.95, ("minuetto", "comp"): 1.4, ("minuetto", "melody"): 1.08, ("minuetto", "bass"): 1.05,
                         ("jazz", "comp"): 1.14, ("valzer", "comp"): 1.3, ("valzer", "comp2"): 1.5, ("valzer", "bass"): 0.9, ("valzer", "melody"): 1.1, ("valzer", "drums"): 0.9,
                         ("pianosolo", "comp"): 1.08, ("pianosolo", "melody"): 1.12, ("preludio", "comp"): 1.12, ("corale", "comp"): 1.05, ("rocknroll", "comp2"): 1.06, ("blues", "comp"): 0.88, ("blues", "comp2"): 0.8, ("blues", "melody"): 1.1}

# l'ottava di partenza della melodia (la mano destra del pianoforte sta sopra la sinistra) e dell'accompagnamento
# l'hip hop: il «campione» sopra il pianoforte; lo ska: il fiato sopra lo skank della chitarra e dell'organo (all'ottava 4
# il sax tenore cantava dentro gli accordi)
_GENRE_MELODY_OCTAVE = {"ragtime": 5, "pianosolo": 5, "notturno": 5, "chitarrasola": 5, "hiphop": 5, "ska": 5}

# il basso che segue la cassa, con le note tenute fino al colpo dopo (l'808 dell'hip hop)
_BASS_ON_KICK = ("hiphop",)

# per la mappa dei registri (rhythm_generate.part_registers) la melodia e il basso si segnano con uno strumento della loro
# famiglia: la melodia di un pianoforte elettrico, di un pianoforte solo o di un organo (strumenti polifonici) si contava come
# accompagnamento, e l'accompagnamento non le lasciava il posto sopra
_REGISTER_STAND_IN = {"melody": "Flute", "bass": "Bass"}

_GENRE_COMP_OCTAVE = {"ragtime": 3, "pianosolo": 3, "notturno": 3, "chitarrasola": 3, "preludio": 3, "corale": 3}

# le atmosfere nuove, nei generi dove stanno bene
_NEW_MOODS = {"intima": ("pop", "ballata", "jazz", "bossa", "country", "soul", "lofi", "ballata68", "valzer", "orchestrale", "swing", "afro68"),
              "grintosa": ("rock", "punk", "metal", "funk", "blues", "rocknroll", "soul", "country", "reggae", "disco"),
              "elegante": ("jazz", "swing", "bossa", "soul", "pop", "lofi", "valzer", "orchestrale", "chacha", "ballata", "samba", "disco")}

# la scala della melodia per genere (8.8.3): pentatonica, blues o minore armonica (vedi core.melody_generate.SCALE_KINDS)
# Il carattere della melodia di ogni genere (vedi core.melody_generate.MELODY_CHARACTERS): come si sviluppa il motivo (frase,
# periodo, sequenza, botta e risposta), le figure ritmiche, quanto salta o ripete, il respiro e la nota finale.
_GENRE_CHARACTER = {
    "pop": "pop", "rock": "rock", "ballata": "evening", "ballata68": "cradle", "bossa": "bossa", "samba": "samba", "chacha": "chacha",
    "jazz": "standard", "swing": "standard", "bigband": "bigband", "fusion": "fusion", "funk": "funk", "soul": "soul", "disco": "disco",
    "lofi": "lazy", "elettronica": "club", "newwave": "newwave", "psichedelico": "psychedelic",
    "orchestrale": "concert", "blues": "blues", "rocknroll": "rocknroll", "reggae": "reggae", "ska": "ska",
    "country": "country", "punk": "punk", "metal": "metal", "grunge": "grunge", "hiphop": "hook",
    "valzer": "waltzer", "mazurka": "folkdance", "marcia": "marching", "polka": "polka", "tarantella": "folkdance", "balcanico78": "balkan",
    "afro68": "village", "minuetto": "minuet", "preludio": "baroque", "pianosolo": "recital", "chitarrasola": "guitar",
    "corale": "hymn",
    "modale": "modal", "bluesacustico": "delta", "rurale": "rustic", "folk": "songwriter", "sinfonica": "symphony", "quartetto": "quartet", "concerto": "concerto", "notturno": "nocturne", "reel": "reel", "tango": "tango", "napoletana": "naples", "ragtime": "ragtime", "klezmer": "klezmer", "gospel": "gospel", "flamenco": "flamenco", "rumba": "rumba", "salsa": "salsa",
}
# lo stesso, per uno strumento solo: il valore del genere e' tarato sul pianoforte, e la chitarra jazz a quarti (tre note
# strette per battito) con quello stava 2-3 dB(A) sopra la melodia, il pianoforte 5-10 sotto
_GENRE_INSTRUMENT_VELOCITY = {
    ("afro68", "pad", "Pan_Flute"): 0.9, ("afro68", "pad", "Ocarina"): 0.75, ("afro68", "pad", "Shakuhachi"): 0.88,
    ("afro68", "pad", "Kalimba"): 1.07, ("afro68", "pad", "Koto"): 1.15, ("afro68", "pad", "Dulcimer"): 1.3,
    ("salsa", "melody", "Trombone"): 0.78, ("salsa", "melody", "Flute"): 0.88, ("napoletana", "comp2", "Mandolin"): 1.25, ("napoletana", "melody", "Mandolin"): 1.25,
    ("bluesacustico", "comp", "Nylon_Guitar"): 0.8, ("rurale", "comp", "Nylon_Guitar"): 0.8, ("sinfonica", "comp2", "Bassoon"): 0.64, ("sinfonica", "low_reed", "Flute"): 0.62, ("folk", "comp2", "Accordion"): 0.95,
    ("jazz", "comp", "Jazz_Guitar"): 0.88, ("swing", "comp", "Jazz_Guitar"): 0.88,
}

_GENRE_SCALE = {"blues": "blues", "rocknroll": "blues", "country": "pentatonic", "pop": "pentatonic", "punk": "pentatonic",
                "rock": "rock", "metal": "metal", "balcanico78": "phrygian_dominant",
                "funk": "groove", "soul": "groove", "lofi": "groove", "reggae": "groove",
                "jazz": "bebop", "swing": "bebop",
                "bossa": "classical", "samba": "latin", "chacha": "classical", "disco": "groove", "afro68": "pentatonic",
                "valzer": "classical", "ballata": "classical", "ballata68": "classical", "marcia": "classical",
                "elettronica": "modal", "orchestrale": "classical", "hiphop": "groove", "polka": "classical",
                "mazurka": "classical", "tarantella": "classical", "pianosolo": "classical", "chitarrasola": "classical",
                "minuetto": "classical", "corale": "classical", "bigband": "bebop", "fusion": "modal", "psichedelico": "groove",
                "modale": "modal", "bluesacustico": "blues", "rurale": "blues", "sinfonica": "classical", "quartetto": "classical", "concerto": "classical", "notturno": "classical", "reel": "classical", "tango": "classical", "napoletana": "classical", "ragtime": "classical", "klezmer": "classical", "gospel": "classical", "flamenco": "classical", "rumba": "classical", "salsa": "classical"}

# le figure della melodia per genere (8.9): note di avvicinamento cromatiche sul levare, prima di una nota sul tempo
# (core.melody_generate._add_approaches): sopra o sotto nel jazz, anche come accerchiamento («enclosure»: la nota sopra e il
# semitono sotto), sotto nel blues e nei generi che lo prendono
_GENRE_FIGURE = {"bluesacustico": "blue_slide", "jazz": "enclosure", "swing": "enclosure", "blues": "approach_below,blue_bend", "rocknroll": "approach_below,blue_bend",
                 "funk": "approach_below", "soul": "approach_below,blue_bend", "disco": "approach_below",
                 "bossa": "approach", "samba": "approach,grace_above", "chacha": "approach", "country": "approach_below,grace_below",
                 "rock": "approach_below,blue_bend", "balcanico78": "grace_above", "valzer": "grace_above",
                 "ballata": "grace_above", "ballata68": "grace_above",
                 "orchestrale": "grace_above", "marcia": "grace_above", "afro68": "grace_above", "pop": "grace_below",
                 "metal": "approach_below,blue_bend", "reggae": "grace_below", "punk": "approach_below", "ska": "approach",
                 "grunge": "approach_below,blue_bend", "hiphop": "grace_below", "polka": "grace_above", "mazurka": "grace_above",
                 "tarantella": "grace_above", "pianosolo": "grace_above", "notturno": "grace_above", "napoletana": "grace_above", "reel": "grace_above", "tango": "grace_below", "klezmer": "grace_above", "flamenco": "grace_above", "chitarrasola": "grace_below", "minuetto": "grace_above",
                 "bigband": "enclosure", "fusion": "enclosure", "psichedelico": "approach_below,blue_bend"}

# i generi dove il tritono fra melodia e basso e' di casa (accordi di settima di dominante, blue note, boogie)
TRITONE_GENRES = ("blues", "rocknroll", "jazz", "swing", "soul", "funk", "bigband", "fusion", "modale", "bluesacustico", "rurale")

# quanto la melodia del genere sincopa (0-1, core.melody_generate._SYNCOPATED_SIMPLE) e quanto usa le appoggiature sul terzo
# tempo (core.melody_generate._appoggiature); i generi che mancano: i valori di sempre (DEFAULT_SYNCOPATION, DEFAULT_APPOGGIATURA)
_GENRE_SYNCOPATION = {"funk": 0.9, "soul": 0.7, "disco": 0.7, "reggae": 0.6, "bossa": 0.7, "samba": 0.8, "chacha": 0.6,
                      "pop": 0.5, "lofi": 0.5, "elettronica": 0.5, "rock": 0.4, "rocknroll": 0.5, "blues": 0.4, "jazz": 0.5,
                      "swing": 0.5, "country": 0.3, "afro68": 0.4, "punk": 0.2, "metal": 0.2, "ballata": 0.15,
                      "valzer": 0.0, "marcia": 0.0, "orchestrale": 0.1, "ska": 0.5, "grunge": 0.3, "hiphop": 0.6, "polka": 0.0,
                      "mazurka": 0.0, "tarantella": 0.0, "pianosolo": 0.2, "notturno": 0.2, "reel": 0.0, "tango": 0.1, "napoletana": 0.2, "ragtime": 0.0, "klezmer": 0.0, "gospel": 0.0, "flamenco": 0.0, "rumba": 0.0, "salsa": 0.0, "quartetto": 0.0, "concerto": 0.0, "chitarrasola": 0.2, "minuetto": 0.0, "corale": 0.0,
                      "bigband": 0.5, "fusion": 0.8, "newwave": 0.3, "psichedelico": 0.3}

_GENRE_APPOGGIATURA = {"ballata": 0.45, "ballata68": 0.4, "orchestrale": 0.45, "valzer": 0.35, "soul": 0.35, "bossa": 0.4,
                       "jazz": 0.35, "lofi": 0.3, "pop": 0.25, "punk": 0.05, "metal": 0.1, "rock": 0.15, "marcia": 0.15,
                       "pianosolo": 0.45, "chitarrasola": 0.4, "minuetto": 0.45, "corale": 0.3, "mazurka": 0.3, "grunge": 0.1}

# gli strumenti che piegano la nota (il bend alla blues, 2b): chitarre, sax, armonica, archi, voce, synth; non il pianoforte
BENDABLE = ("Overdriven_Guitar", "Distortion_Guitar", "Clean_Guitar", "Electric_Guitar_Jazz", "Nylon_Guitar", "Acoustic_Guitar_Steel",
            "Tenor_Sax", "Alto_Sax", "Soprano_Sax", "Baritone_Sax", "Harmonica", "Trumpet", "Trombone", "Violin", "Fiddle", "Cello",
            "Lead", "Lead_2_sawtooth", "Voice_Oohs", "Choir_Aahs")

# gli strumenti che ogni genere sceglie per le sue parti (8.8.1): valgono quando si suona l'organico di partenza del genere
# (se si sceglie un altro organico, vale quello); None toglie la parte; "horn" aggiunge i fiati, che suonano lo stile "horn_style"
_GENRE_INSTRUMENTS = {
    "pop": {"comp": "Acoustic_Guitar_Steel", "comp2": "Piano", "melody": "Flute", "pad": "Strings"},
    "ballata": {"comp": "Piano", "comp2": "Acoustic_Guitar_Steel", "melody": "Oboe", "pad": "Strings"},
    "ballata68": {"comp": "Piano", "comp2": "Acoustic_Guitar_Steel", "melody": "Clarinet", "pad": "Strings"},
    "bossa": {"comp": "Nylon_Guitar", "comp2": "Electric_Piano_1", "bass": "Acoustic_Bass"},
    "samba": {"comp": "Nylon_Guitar", "comp2": "Acoustic_Guitar_Steel", "melody": "Trumpet", "bass": "Acoustic_Bass"},
    "valzer": {"comp": "Accordion", "comp2": "Pizzicato_Strings", "melody": "Clarinet", "bass": "Acoustic_Bass"},
    "afro68": {"comp": "Marimba", "comp2": "Nylon_Guitar", "melody": "Pan_Flute"},
    "jazz": {"bass": "Acoustic_Bass", "melody": "Tenor_Sax", "comp2": None},
    "swing": {"bass": "Acoustic_Bass", "melody": "Trumpet", "comp2": None, "horn": "Brass_Section"},
    "country": {"comp": "Acoustic_Guitar_Steel", "comp2": "Banjo", "melody": "Fiddle"},
    "soul": {"comp": "Electric_Piano_1", "comp2": "Drawbar_Organ", "melody": "Tenor_Sax", "horn": "Brass_Section", "pad": "Strings"},
    "chacha": {"bass": "Acoustic_Bass", "horn": "Brass_Section"},
    "lofi": {"comp": "Electric_Piano_1", "comp2": "Pad_2_warm", "bass": "Fretless_Bass", "melody": "Vibraphone"},       # Rhodes, vibrafono, basso morbido
    "elettronica": {"comp": "Pad_1_new_age", "bass": "Synth_Bass_1", "melody": "Lead_2_sawtooth"},
    "orchestrale": {"comp": "Strings", "comp2": "Harp", "bass": "Cello", "horn": "French_Horn", "melody": "Oboe"},
    "funk": {"comp": "Clavinet", "comp2": "Electric_Guitar_Muted", "bass": "Slap_Bass_1", "melody": "Tenor_Sax", "horn": "Brass_Section"},
    "blues": {"comp": "Overdriven_Guitar", "comp2": "Drawbar_Organ", "melody": "Harmonica"},
    "balcanico78": {"comp": "Accordion", "melody": "Clarinet", "horn": "Brass_Section", "bass": "Tuba"},      # la banda di ottoni: il basso e' la tuba
    "reggae": {"comp": "Clean_Guitar", "comp2": "Drawbar_Organ", "melody": "Harmonica", "horn": "Brass_Section"},
    "disco": {"melody": "Tenor_Sax", "horn": "Brass_Section", "pad": "Strings"},
    "rock": {"melody": "Overdriven_Guitar", "comp2": "Clean_Guitar"},
    "punk": {"melody": "Overdriven_Guitar", "comp2": None},          # chitarre, basso e batteria: niente organo
    "metal": {"melody": "Overdriven_Guitar", "comp2": None},
    "marcia": {"melody": "Trumpet", "bass": "Tuba", "comp": "Brass_Section", "comp2": "Accordion"},      # una banda: ottoni e fisarmonica, non archi e arpa
    "rocknroll": {"comp": "Piano", "comp2": "Clean_Guitar", "melody": "Tenor_Sax"},
    "ska": {"comp": "Clean_Guitar", "comp2": "Rock_Organ", "melody": "Trumpet", "horn": "Brass_Section"},
    "grunge": {"comp": "Distortion_Guitar", "comp2": "Clean_Guitar", "pad": "Distortion_Guitar", "melody": "Overdriven_Guitar"},
    "hiphop": {"comp": "Electric_Piano_1", "comp2": "Strings", "bass": "Synth_Bass_2", "melody": "Flute"},
    "polka": {"comp": "Clean_Guitar", "comp2": None, "melody": "Accordion", "bass": "Bass"},
    "mazurka": {"comp": "Clean_Guitar", "comp2": None, "melody": "Accordion", "bass": "Bass"},
    "tarantella": {"comp": "Nylon_Guitar", "comp2": "Accordion", "melody": "Violin", "bass": "Acoustic_Bass"},
    "pianosolo": {"comp": "Piano", "melody": "Piano", "comp2": None, "bass": None, "drums": None},
    "chitarrasola": {"comp": "Nylon_Guitar", "melody": "Nylon_Guitar", "comp2": None, "bass": None, "drums": None},
    "minuetto": {"comp": "Harpsichord", "comp2": None, "horn": None, "bass": "Cello", "melody": "Violin"},
    "preludio": {"comp": "Piano"},
    "corale": {"comp": "Church_Organ", "melody": "Church_Organ", "bass": "Church_Organ", "comp2": None, "horn": None},
    "bigband": {"comp": "Jazz_Guitar", "comp2": "Piano", "bass": "Acoustic_Bass", "melody": "Trumpet", "horn": "Brass_Section"},
    "fusion": {"comp": "Electric_Piano_1", "comp2": "Pad_3_polysynth", "bass": "Fretless_Bass", "melody": "Lead_2_sawtooth"},
    "newwave": {"comp": "Clean_Guitar", "comp2": "Pad_3_polysynth", "bass": "Synth_Bass_1", "melody": "Lead_1_square"},
    "psichedelico": {"comp": "Rock_Organ", "comp2": "Clean_Guitar", "bass": "Bass", "melody": "Overdriven_Guitar"},
    "modale": {"comp": "Piano", "comp2": None, "bass": "Acoustic_Bass", "melody": "Muted_Trumpet"},
    "bluesacustico": {"comp": "Acoustic_Guitar_Steel", "comp2": None, "bass": None, "melody": "Harmonica"},
    "rurale": {"comp": "Acoustic_Guitar_Steel", "comp2": None, "bass": None, "melody": "Harmonica"},
    "folk": {"comp": "Acoustic_Guitar_Steel", "comp2": "Nylon_Guitar", "bass": "Acoustic_Bass", "melody": "Harmonica", "horn": "Fiddle"},
    "sinfonica": {"comp": "Strings", "comp2": "Flute", "bass": "Cello", "horn": "French_Horn", "melody": "Violin"},
    "quartetto": {"comp": "Violin", "comp2": "Viola", "bass": "Cello", "horn": None, "drums": None, "melody": "Violin"},
    "concerto": {"comp": "Strings", "comp2": "Harpsichord", "bass": "Cello", "horn": None, "drums": None, "melody": "Violin"},
    "notturno": {"comp": "Piano", "melody": "Piano", "comp2": None, "bass": None, "drums": None},
    "reel": {"comp": "Acoustic_Guitar_Steel", "comp2": "Accordion", "bass": "Acoustic_Bass", "melody": "Fiddle", "horn": "Flute"},
    "tango": {"comp": "Piano", "comp2": "Violin", "bass": "Contrabass", "melody": "Accordion", "horn": None, "drums": None},
    "napoletana": {"comp": "Nylon_Guitar", "comp2": "Violin", "bass": "Acoustic_Bass", "melody": "Mandolin", "horn": "Accordion", "drums": None},
    "ragtime": {"comp": "Piano", "melody": "Piano", "comp2": None, "bass": None, "drums": None},
    "klezmer": {"comp": "Accordion", "comp2": "Violin", "bass": "Contrabass", "melody": "Clarinet", "horn": "Trombone"},
    "gospel": {"comp": "Piano", "comp2": "Drawbar_Organ", "bass": "Bass", "melody": "Alto_Sax", "pad": "Choir_Aahs", "horn": None},
    "flamenco": {"comp": "Nylon_Guitar", "comp2": None, "bass": "Acoustic_Bass", "melody": "Nylon_Guitar", "horn": None},
    "rumba": {"comp": "Nylon_Guitar", "comp2": "Acoustic_Guitar_Steel", "bass": "Acoustic_Bass", "melody": "Nylon_Guitar", "horn": None},
    "salsa": {"comp": "Piano", "comp2": None, "bass": "Bass", "melody": "Trumpet", "horn": "Brass_Section"},
}

_HORN_STYLE = {"swing": "horn_stabs", "soul": "horn_stabs", "funk": "horn_stabs", "disco": "horn_stabs", "chacha": "horn_stabs",
               "ska": "horn_stabs", "reggae": "horn_stabs", "bigband": "sustained"}      # la big band: i «background», accordi tenuti dietro il tema

# lo strumento della seconda voce (il tema in terze dell'ultimo ritornello), nella famiglia della melodia: la formazione di un
# genere non cambia da sola, la seconda voce c'e' solo se la si chiede (opzione second_voice)
# la seconda voce del genere, se lo strumento e' libero (prima di quella che segue lo strumento della melodia)
# l'etnico 6/8: chi canta il tema (nelle atmosfere accese e in quelle raccolte) e chi gli risponde, uno strumento dell'altra famiglia. Mai le voci
_VILLAGE_LEADS = {True: ("Pan_Flute", "Ocarina", "Shanai", "Steel_Drums", "Dulcimer", "Sitar", "Kalimba"),
                  False: ("Pan_Flute", "Shakuhachi", "Ocarina", "Koto", "Sitar", "Kalimba", "Dulcimer")}
# chi ha poca voce anche suonato forte: gli altri strumenti gli lasciano spazio (il fattore della loro velocity)
_VILLAGE_SOFT, _VILLAGE_ROOM = ("Sitar", "Dulcimer", "Koto", "Kalimba", "Steel_Drums"), 0.78
_VILLAGE_WINDS = ("Pan_Flute", "Ocarina", "Shakuhachi", "Shanai", "Flute", "Clarinet", "Violin")
_VILLAGE_REPLIES = {"winds": ("Kalimba", "Marimba", "Dulcimer", "Steel_Drums", "Koto"), "strings": ("Pan_Flute", "Ocarina", "Shakuhachi")}

_GENRE_HARM = {"country": "Fiddle", "polka": "Clarinet", "mazurka": "Clarinet", "bigband": "Alto_Sax"}

# i generi che restano in maggiore anche nelle atmosfere in minore (se la tonalita' non e' scelta): i giri da usare (strofa,
# ritornello, ponte), con il bVII misolidio al posto del minore
_MAJOR_GENRES = {"country": ("three_chord", "mixolydian", "rock"), "rocknroll": ("blues_12", "blues_12", "blues_12")}

_HARM_FOR = {"Flute": "Clarinet", "Oboe": "Clarinet", "Clarinet": "Flute", "Lead": "Lead_2_sawtooth", "Tenor_Sax": "Alto_Sax",
             "Alto_Sax": "Tenor_Sax", "Trumpet": "Trombone", "Harmonica": "Clarinet", "Fiddle": "Violin", "Violin": "Flute",
             "Overdriven_Guitar": "Rock_Organ", "Cello": "Violin", "Electric_Piano_1": "Flute", "Accordion": "Clarinet",
             "Pan_Flute": "Ocarina", "Ocarina": "Pan_Flute", "Shakuhachi": "Pan_Flute", "Shanai": "Pan_Flute", "Sitar": "Dulcimer", "Koto": "Dulcimer",
             "Kalimba": "Dulcimer", "Dulcimer": "Koto", "Steel_Drums": "Dulcimer"}

# il metal: i giri della strofa (cupa, o eroica nelle atmosfere accese) e quelli del ritornello
_METAL_PROGS = {"cupo": (("metal_phrygian", "metal_tritone", "metal_doom", "metal_crawl"), ("metal_fall", "metal_neoclassic", "metal_doom")),
                "eroico": (("metal_phrygian", "metal_doom", "minor_epic"), ("minor_epic", "metal_fall", "metal_neoclassic"))}

# la fusion: i giri della strofa (quasi fermi) e quelli del ritornello (che si muovono)
_FUSION_PROGS = {"major": (("fusion_groove", "fusion_float"), ("fusion_sunny", "fusion_climb")),
                 "minor": (("fusion_dorian", "fusion_steps"), ("fusion_flight", "fusion_night"))}

# il balcanico: in maggiore la scala e' la frigia di dominante, coi suoi accordi (I, bII, iv, bvii); in minore la minore armonica
_REGGAE_PROGS = {"major": (("reggae_two", "reggae_sun", "reggae_ii"), ("reggae_roots", "reggae_turn", "reggae_sun")),
                 "minor": (("reggae_minor_two", "reggae_minor_seven"), ("reggae_minor_roots", "reggae_minor_fall"))}
# l'hip hop: (i campioni di due accordi, i giri del ritornello)
_HIPHOP_PROGS = {"major": (("hip_warm", "hip_gold"), ("hip_gold", "hip_sun")),
                 "minor": (("hip_night", "hip_dark", "hip_tense"), ("hip_fall", "hip_dark", "hip_street"))}
# l'orchestrale e l'elettronica: (i giri del primo tema o della strofa, quelli del secondo tema o del drop)
_CONCERT_PROGS = {"major": (("canon", "liscio_second", "plagal", "half_cadence"), ("canon", "deceptive", "ballad", "liscio_fourth")),
                  "minor": (("minor_cadence", "minor_circle", "minor_plagal", "minor_deceptive"), ("andalusian", "minor_circle", "minor_epic", "minor_pop"))}
_CLUB_PROGS = {"major": (("pop", "deceptive", "ballad"), ("pop", "deceptive", "royal_road")),
               "minor": (("minor_pop", "minor_rock", "minor_epic"), ("minor_pop", "minor_rock", "andalusian", "minor_epic"))}
# l'etnico 6/8 e il lo-fi: i giri della strofa e del ritornello
_VILLAGE_PROGS = {"major": ("plagal", "three_chord", "half_cadence", "pop"), "minor": ("minor_plagal", "minor_three", "minor_epic", "minor_pop")}
_ROOM_PROGS = {"major": ("jazz_251", "turnaround", "hip_gold", "hip_sun", "circle"), "minor": ("minor_251", "minor_circle", "dorian_vamp", "minor_deceptive")}
_BALKAN_PROGS = {"major": ("balkan_hijaz", "balkan_brass", "balkan_fall"), "minor": ("balkan_sirba", "balkan_kolo", "balkan_dance")}

# la chitarra sola: la strofa sul basso che scende, il ritornello, il ponte (in maggiore se il brano e' in minore)
_GUITAR_PROGS = {"minor": (("guitar_lament", "guitar_nocturne"), ("guitar_farewell", "minor_circle", "guitar_nocturne"), ("guitar_descent", "guitar_morning")),
                 "major": (("guitar_descent", "guitar_morning"), ("guitar_serenade", "guitar_descent"), ("guitar_shadow",))}

# La variabilita' fra un brano e il successivo («Un'altra»): con lo stesso genere e la stessa atmosfera, il seme sceglie fra
# alternative che stanno bene nel genere (giri armonici, stili del basso e della batteria, stile della melodia, forma, un po' di
# tempo in piu' o in meno). Quello che l'utente sceglie nei dettagli non si tocca, e con variety=0 vale la ricetta pura.
_PROG_POOLS = {
    "default": {"major": ("pop", "doo_wop", "canon", "ballad", "royal_road", "three_chord", "borrowed_iv", "plagal", "deceptive"),
                "minor": ("minor_pop", "andalusian", "minor_rock", "minor_cadence", "minor_epic", "minor_three", "minor_deceptive", "minor_plagal")},
    "jazz": {"major": ("jazz_251", "turnaround", "circle", "rhythm_changes", "royal_road"),
             "minor": ("minor_251", "minor_circle", "minor_cadence", "dorian_vamp")},
    # la polka da liscio: tonica e dominante
    "liscio": {"major": ("liscio_long", "liscio_fourth", "liscio_second"), "minor": ("liscio_minor", "liscio_minor_fourth")},
    # jazz e swing: le A degli standard (il ponte ha i suoi giri: _STANDARD_BRIDGES)
    "standard": {"major": ("standard_chain", "standard_turn", "standard_fourth", "circle", "rhythm_changes"),
                 "minor": ("minor_circle", "standard_descent", "standard_minor")},
    "groove": {"major": ("mixolydian", "gospel", "pop", "circle", "royal_road"),
               "minor": ("dorian_vamp", "minor_three", "minor_pop", "minor_circle")},
    "funk": {"major": ("funk_vamp", "funk_walk", "mixolydian", "gospel"), "minor": ("dorian_vamp", "funk_minor", "minor_three")},
    "soul": {"major": ("soul_turn", "gospel", "soul_plagal", "pop", "circle"),
             "minor": ("soul_minor", "minor_cadence", "minor_circle", "minor_pop")},
    "folk": {"major": ("three_chord", "pop", "canon", "mixolydian", "doo_wop"),
             "minor": ("minor_three", "minor_pop", "minor_cadence", "andalusian")},
    "rock": {"major": ("rock", "mixolydian", "three_chord", "pop", "borrowed_flat6"),
             "minor": ("minor_rock", "minor_three", "phrygian", "minor_epic", "minor_pop")},
    # lo ska: I-IV-V, I-vi-ii-V e in minore i-iv-V; niente I-V-vi-IV, che e' del pop
    "ska": {"major": ("three_chord", "rock", "half_cadence", "doo_wop"), "minor": ("minor_three", "minor_cadence", "andalusian")},
    # il metal: la seconda bemolle, la quinta diminuita, la caduta sulla dominante maggiore
    "metal": {"major": ("mixolydian", "borrowed_flat6", "psych_flat3"),
              "minor": ("metal_phrygian", "metal_tritone", "metal_doom", "metal_crawl", "metal_fall", "metal_neoclassic", "minor_epic")},
    "fusion": {"major": ("fusion_groove", "fusion_float", "fusion_sunny", "fusion_climb"),
               "minor": ("fusion_dorian", "fusion_steps", "fusion_flight", "fusion_night")},
    "guitar": {"major": ("guitar_descent", "guitar_serenade", "guitar_morning"),
               "minor": ("guitar_lament", "guitar_nocturne", "guitar_farewell", "minor_circle")},
    "balkan": {"major": ("balkan_hijaz", "balkan_brass", "balkan_fall"), "minor": ("balkan_sirba", "balkan_kolo", "balkan_dance")},
    # il rock psichedelico: solo giri modali (misolidio, dorico, frigio), niente I-V-vi-IV
    "psych": {"major": ("mixolydian", "psych_climb", "psych_flat3", "borrowed_flat6"),
              "minor": ("dorian_vamp", "psych_dorian", "phrygian", "andalusian")},
    # il grunge: i power chord che scivolano e il semitono che striscia
    "grunge": {"major": ("grunge_chromatic", "borrowed_flat6", "psych_flat3"), "minor": ("minor_grunge", "grunge_crawl", "grunge_drop")},
    # il cha-cha-cha: i giri del son, tonica, sottodominante e settima di dominante
    "son": {"major": ("liscio_short", "guajira", "son_vamp", "half_cadence"),
            "minor": ("son_minor", "son_vamp_minor", "liscio_minor_short", "andalusian")},
    # il punk: tre accordi; niente I-V-vi-IV ne' bVI, che sono di dopo
    "punk": {"major": ("three_chord", "rock", "three_chord", "mixolydian"), "minor": ("minor_three", "minor_rock")},
}

# il ponte dell'AABA porta altrove: al IV, alle dominanti in fila, alla relativa maggiore
_STANDARD_BRIDGES = {"major": ("bridge_fourth", "bridge_dominants"), "minor": ("bridge_relative",)}
_PROG_POOL_OF = {"jazz": "standard", "swing": "standard", "bossa": "jazz", "samba": "jazz", "chacha": "son", "lofi": "jazz",
                 "funk": "funk", "soul": "soul", "disco": "groove", "reggae": "folk", "country": "folk",
                 "rock": "rock", "punk": "punk", "metal": "metal", "rocknroll": None, "blues": None, "ska": "ska", "grunge": "grunge",
                 "hiphop": "groove", "polka": "liscio", "mazurka": "folk", "tarantella": "folk", "corale": None, "minuetto": None,
                 "preludio": None, "bigband": "jazz", "fusion": "fusion", "newwave": "rock", "psichedelico": "psych", "chitarrasola": "guitar", "balcanico78": "balkan",
                 "modale": None, "bluesacustico": None, "rurale": None, "folk": None, "sinfonica": None, "quartetto": None, "concerto": None, "notturno": None, "reel": None, "tango": None, "napoletana": None, "ragtime": None, "klezmer": None, "flamenco": None, "rumba": None, "salsa": None}

_BASS_ALTS = {"pop": ("root_fifth", "root", "eighths"), "ballata": ("root", "root_fifth"), "country": ("walk_up", "root_fifth", "root"),
              "rock": ("eighths", "root_fifth", "octaves"), "rocknroll": ("boogie", "walking"), "chacha": ("tumbao", "bossa"), "blues": ("blues", "boogie", "walking"), "soul": ("motown", "motown", "root_fifth"),
              "disco": ("octaves", "octaves", "eighths"), "funk": ("funk16", "octaves", "eighths"), "samba": ("bossa", "two_feel", "root_fifth"), "bossa": ("bossa", "root", "two_feel"), "marcia": ("two_feel", "root"), "metal": ("eighths", "root"), "reggae": ("reggae", "root", "root_fifth"),
              "punk": ("eighths", "root_fifth"), "lofi": ("root", "root_fifth"),
              "elettronica": ("octaves", "eighths", "root"), "ska": ("walking",), "hiphop": ("root", "octaves"),
              "grunge": ("eighths",), "polka": ("polka",), "mazurka": ("waltz",), "tarantella": ("two_feel",),
              "bigband": ("walking",), "fusion": ("funk16", "octaves"), "newwave": ("eighths",), "psichedelico": ("root_fifth", "eighths", "octaves")}

_DRUM_ALTS = {"pop": ("rock", "halftime"), "ballata": ("halftime", "slow_rock_128"), "lofi": ("hiphop", "halftime"),
              "soul": ("soul", "halftime")}

# i generi i cui due accompagnamenti sono stili generici (si possono scambiare); gli altri (power chord, boom-chick, skank...) no
_SWAP_COMP = ("pop", "ballata", "jazz", "swing", "lofi", "elettronica", "ballata68", "afro68", "balcanico78", "marcia", "orchestrale")

# gli strumenti alternativi di ogni parte: il primo e' quello della ricetta; il seme puo' sceglierne un altro (stessa famiglia e,
# dove si puo', gli stessi pacchetti di suoni del genere). Per genere se il genere ha il suo suono, se no per organico.
_INSTRUMENT_ALTS_GENRE = {
    "jazz": {"melody": ("Tenor_Sax", "Alto_Sax", "Trumpet", "Clarinet", "Flute"), "comp": ("Piano", "Jazz_Guitar")},
    "swing": {"melody": ("Trumpet", "Tenor_Sax", "Clarinet", "Alto_Sax"), "comp": ("Piano", "Jazz_Guitar")},
    "pop": {"comp": ("Acoustic_Guitar_Steel", "Piano", "Nylon_Guitar"), "comp2": ("Piano", "Nylon_Guitar", "Electric_Piano_1"),
            "melody": ("Flute", "Clarinet", "Piano", "Electric_Piano_1")},
    "ballata": {"comp": ("Piano", "Acoustic_Guitar_Steel"), "comp2": ("Acoustic_Guitar_Steel", "Nylon_Guitar"),
                "melody": ("Oboe", "Clarinet", "Flute")},
    "ballata68": {"comp": ("Piano", "Nylon_Guitar"), "comp2": ("Acoustic_Guitar_Steel", "Nylon_Guitar"),
                  "melody": ("Clarinet", "Oboe", "Flute")},
    "bossa": {"comp": ("Nylon_Guitar", "Piano"), "comp2": ("Electric_Piano_1", "Piano"), "melody": ("Flute", "Tenor_Sax", "Alto_Sax")},
    "samba": {"comp": ("Nylon_Guitar", "Acoustic_Guitar_Steel"), "comp2": ("Acoustic_Guitar_Steel", "Nylon_Guitar"),
              "melody": ("Trumpet", "Flute", "Clarinet")},
    "valzer": {"comp": ("Accordion", "Strings", "Piano"), "comp2": ("Pizzicato_Strings", "Nylon_Guitar"), "melody": ("Clarinet", "Flute", "Oboe")},
    "afro68": {"comp": ("Marimba", "Kalimba", "Nylon_Guitar"), "comp2": ("Nylon_Guitar", "Acoustic_Guitar_Steel"),
               "melody": ("Pan_Flute", "Ocarina", "Shakuhachi", "Shanai", "Sitar", "Koto", "Kalimba", "Dulcimer", "Steel_Drums")},
    "country": {"melody": ("Fiddle", "Acoustic_Guitar_Steel", "Harmonica"), "comp": ("Acoustic_Guitar_Steel", "Piano")},
    "soul": {"melody": ("Tenor_Sax", "Alto_Sax", "Trumpet"), "comp": ("Electric_Piano_1", "Electric_Piano_2", "Clean_Guitar"),
             "comp2": ("Drawbar_Organ", "Clean_Guitar")},
    "blues": {"melody": ("Harmonica", "Overdriven_Guitar", "Tenor_Sax")},
    "balcanico78": {"melody": ("Clarinet", "Accordion", "Violin")},
    "rock": {"melody": ("Overdriven_Guitar", "Rock_Organ"), "comp2": ("Clean_Guitar", "Rock_Organ")},
    "punk": {"melody": ("Overdriven_Guitar",)},
    "rocknroll": {"melody": ("Tenor_Sax", "Harmonica", "Trumpet"), "comp2": ("Clean_Guitar", "Rock_Organ")},
    "reggae": {"melody": ("Harmonica", "Trombone", "Tenor_Sax"), "comp": ("Clean_Guitar",), "comp2": ("Drawbar_Organ",)},
    "funk": {"melody": ("Tenor_Sax", "Trumpet", "Overdriven_Guitar"), "bass": ("Slap_Bass_1", "Bass")},
    "lofi": {"melody": ("Vibraphone", "Flute", "Electric_Piano_2"), "comp": ("Electric_Piano_1", "Electric_Piano_2", "Piano"),
             "bass": ("Fretless_Bass", "Acoustic_Bass")},
    "elettronica": {"melody": ("Lead_2_sawtooth", "Lead", "Lead_1_square"), "comp": ("Pad_1_new_age", "Pad_2_warm", "Pad_3_polysynth"),
                    "comp2": ("Electric_Piano_1", "Electric_Piano_2", "Synth_Strings_1"), "bass": ("Synth_Bass_1", "Synth_Bass_2")},
    "orchestrale": {"melody": ("Oboe", "Flute", "Clarinet", "Trumpet", "French_Horn"), "comp2": ("Harp", "Pizzicato_Strings"),
                    "bass": ("Cello", "Contrabass")},
    "marcia": {"melody": ("Trumpet", "Clarinet", "Flute")},
    "chacha": {"melody": ("Flute", "Trumpet", "Clarinet"), "comp": ("Piano", "Electric_Piano_1"), "bass": ("Acoustic_Bass", "Bass")},
    "disco": {"melody": ("Tenor_Sax", "Trumpet", "Clean_Guitar")},
    "ska": {"melody": ("Trumpet", "Tenor_Sax", "Trombone"), "comp": ("Clean_Guitar", "Piano"), "comp2": ("Rock_Organ", "Piano")},
    "grunge": {"melody": ("Overdriven_Guitar",), "comp2": ("Clean_Guitar",)},     # la strofa e' la chitarra pulita, mai un piano
    "hiphop": {"melody": ("Flute", "Electric_Piano_1", "Vibraphone"), "comp": ("Electric_Piano_1", "Piano")},
    "polka": {"melody": ("Accordion", "Clarinet")},
    "mazurka": {"melody": ("Accordion", "Clarinet")},
    "tarantella": {"melody": ("Violin", "Accordion", "Clarinet")},
    "pianosolo": {"melody": ("Piano",), "comp": ("Piano",)},
    "chitarrasola": {"melody": ("Nylon_Guitar",), "comp": ("Nylon_Guitar",)},
    "minuetto": {"melody": ("Violin", "Flute", "Oboe"), "comp": ("Harpsichord", "Strings")},
    "preludio": {"comp": ("Piano", "Harpsichord")},
    "corale": {"melody": ("Church_Organ",), "comp": ("Church_Organ",), "bass": ("Church_Organ",)},
    "bigband": {"melody": ("Trumpet", "Alto_Sax", "Tenor_Sax", "Trombone"), "comp": ("Jazz_Guitar",), "comp2": ("Piano",)},
    "fusion": {"melody": ("Lead_2_sawtooth", "Alto_Sax", "Overdriven_Guitar", "Lead_1_square"), "comp": ("Electric_Piano_1", "Electric_Piano_2"),
               "comp2": ("Pad_3_polysynth", "Synth_Strings_1"), "bass": ("Fretless_Bass", "Slap_Bass_1")},
    "newwave": {"melody": ("Lead_1_square", "Pad_3_polysynth", "Clean_Guitar"), "comp": ("Clean_Guitar",), "comp2": ("Pad_3_polysynth", "Synth_Strings_1"),
                "bass": ("Synth_Bass_1", "Bass")},
    "psichedelico": {"melody": ("Overdriven_Guitar", "Sitar", "Rock_Organ"), "comp": ("Rock_Organ",), "comp2": ("Clean_Guitar", "Sitar")},
    "modale": {"melody": ("Muted_Trumpet", "Tenor_Sax", "Soprano_Sax", "Alto_Sax"), "comp": ("Piano",)},
    "bluesacustico": {"melody": ("Harmonica",), "comp": ("Acoustic_Guitar_Steel",)},
    "rurale": {"melody": ("Harmonica", "Fiddle", "Clarinet"), "comp": ("Acoustic_Guitar_Steel", "Nylon_Guitar")},
    "folk": {"melody": ("Harmonica", "Flute", "Clarinet"), "comp": ("Acoustic_Guitar_Steel",), "comp2": ("Nylon_Guitar", "Accordion")},
    "sinfonica": {"melody": ("Violin", "Oboe", "Clarinet"), "comp2": ("Flute", "Bassoon"), "bass": ("Cello", "Contrabass")},
    "quartetto": {"melody": ("Violin",), "comp": ("Violin",)},
    "concerto": {"melody": ("Violin", "Flute", "Oboe"), "comp": ("Strings",), "comp2": ("Harpsichord",)},
    "notturno": {"melody": ("Piano",), "comp": ("Piano",)},
    "reel": {"melody": ("Fiddle", "Flute"), "comp": ("Acoustic_Guitar_Steel",), "comp2": ("Accordion",)},
    "tango": {"melody": ("Accordion", "Violin"), "comp": ("Piano",), "comp2": ("Violin", "Accordion")},
    "napoletana": {"melody": ("Mandolin",), "comp": ("Nylon_Guitar",), "comp2": ("Violin",)},
    "ragtime": {"melody": ("Piano",), "comp": ("Piano",)},
    "klezmer": {"melody": ("Clarinet", "Violin", "Accordion"), "comp": ("Accordion",), "comp2": ("Violin", "Flute")},
    "gospel": {"melody": ("Alto_Sax", "Tenor_Sax", "Trumpet"), "comp": ("Piano",), "comp2": ("Drawbar_Organ",)},
    "flamenco": {"melody": ("Nylon_Guitar",), "comp": ("Nylon_Guitar",)},
    "rumba": {"melody": ("Nylon_Guitar",), "comp": ("Nylon_Guitar",), "comp2": ("Acoustic_Guitar_Steel",)},
    "salsa": {"melody": ("Trumpet", "Flute", "Trombone"), "comp": ("Piano",)},
}

_INSTRUMENT_ALTS = {
    "acustica": {"melody": ("Flute", "Clarinet", "Violin", "Piano", "Acoustic_Guitar_Steel", "Alto_Sax"),
                 "comp": ("Piano", "Acoustic_Guitar_Steel", "Nylon_Guitar"), "comp2": ("Nylon_Guitar", "Piano", "Acoustic_Guitar_Steel")},
    "elettrica": {"melody": ("Lead", "Clean_Guitar", "Overdriven_Guitar", "Electric_Piano_1", "Rock_Organ"),
                  "comp": ("Clean_Guitar", "Electric_Piano_1", "Drawbar_Organ"), "comp2": ("Electric_Piano_1", "Clean_Guitar", "Drawbar_Organ", "Electric_Piano_2")},
    "elettronica": {"melody": ("Lead", "Lead_2_sawtooth", "Lead_1_square", "Pad_3_polysynth"), "comp": ("Pad", "Pad_3_polysynth"),
                    "comp2": ("Electric_Piano_1", "Electric_Piano_2", "Pad"), "bass": ("Synth_Bass_1", "Synth_Bass_2")},
    "orchestra": {"melody": ("Oboe", "Flute", "Clarinet", "Violin", "Trumpet", "French_Horn"), "comp2": ("Harp", "Pizzicato_Strings")},
}

# gli accompagnamenti alternativi dei generi che non hanno uno stile caratteristico (4/4)
_COMP_ALTS = {"pop": ("arpeggio_up", "broken_chord", "block_chords", "quarter_chords"), "ballata": ("arpeggio_up", "broken_chord", "sustained"),
              "lofi": ("broken_chord", "sustained", "arpeggio_up"), "elettronica": ("sustained", "arpeggio_up", "broken_chord"),
              "soul": ("soul_comp", "soul_comp", "broken_chord"), "jazz": ("quarter_chords", "block_chords", "broken_chord"),
              "swing": ("quarter_chords", "block_chords", "broken_chord", "boogie_piano"),
              "blues": ("quarter_chords", "boogie_piano"), "rocknroll": ("boogie_piano", "quarter_chords"),
              "samba": ("bossa_comp", "quarter_chords"), "bossa": ("bossa_comp", "broken_chord", "arpeggio_up"), "marcia": ("quarter_chords", "boom_chick"),
              "metal": ("metal_gallop", "power_chords"), "chacha": ("montuno",), "punk": ("power_chords", "block_chords"),
              "reggae": ("skank_chords", "organ_bubble"), "country": ("boom_chick", "block_chords"), "disco": ("funk_stab", "quarter_chords", "block_chords"),
              "pianosolo": ("arpeggio_up", "alberti", "stride", "broken_chord"), "chitarrasola": ("travis", "arpeggio_up"),
              "grunge": ("power_chords",), "hiphop": ("broken_chord", "sustained")}

_BUSY_DRUM_GENRES = ("rock", "funk", "metal", "rocknroll", "punk", "elettronica", "disco")

_MELODY_ALTS = {"cantabile": ("cantabile", "vivace", "ballata"), "vivace": ("vivace", "cantabile"), "ballata": ("ballata", "cantabile"),
                "aaba": ("aaba", "cantabile", "vivace")}

# lo swing dei generi in terzine (8.8): la batteria e' gia' scritta in terzine; melodia, accompagnamenti, basso e fiati si scrivono
# a ottavi dritti e una parola (swing=N, o swing16=N sulle semicrome) dice come suonarli. (parola, valore, bpm di riferimento):
# nel jazz e nello swing, piu' il tempo e' veloce piu' il valore scende verso 56
_GENRE_SWING = {"gospel": ("swing", 66, None), "modale": ("swing", 62, 140), "bluesacustico": ("swing", 66, None), "rurale": ("swing", 64, None), "jazz": ("swing", 64, 140), "swing": ("swing", 60, 160), "blues": ("swing", 66, None), "rocknroll": ("swing", 62, None),
                "bigband": ("swing", 60, 150),
                "hiphop": ("swing16", 57, None),
                "samba": ("swing16", 54, None), "soul": ("swing16", 54, None), "funk": ("swing16", 54, None), "lofi": ("swing16", 57, None)}

_SWING_PARTS = ("comp", "comp2", "horn", "bass", "melody", "harm", "bari")

# gli effetti con cui parte ogni genere (8.8.4): la catena master (riga per effetto), perche' e' quella che si sente sia sul
# computer sia sul telefono, dove le tracce escono da un solo sintetizzatore. Si cambiano o si tolgono come gli altri;
# con l'opzione effects=False non si scrivono.
_GENRE_FX = {
    "modale": ("riverbero: stanza=50 smorzamento=45 ampiezza=100 mix=18",),
    "bluesacustico": ("riverbero: stanza=28 smorzamento=40 ampiezza=100 mix=14",), "rurale": ("riverbero: stanza=28 smorzamento=40 ampiezza=100 mix=14",),     # una stanza piccola
    "folk": ("riverbero: stanza=45 smorzamento=40 ampiezza=100 mix=16",),
    "sinfonica": ("riverbero: stanza=62 smorzamento=40 ampiezza=100 mix=22",),
    "quartetto": ("riverbero: stanza=48 smorzamento=42 ampiezza=100 mix=18",),        # una sala da camera
    "concerto": ("riverbero: stanza=58 smorzamento=38 ampiezza=100 mix=20",),
    "notturno": ("riverbero: stanza=60 smorzamento=45 ampiezza=100 mix=20",),
    "reel": ("riverbero: stanza=32 smorzamento=45 ampiezza=100 mix=12",),
    "tango": ("riverbero: stanza=40 smorzamento=45 ampiezza=100 mix=14",),
    "napoletana": ("riverbero: stanza=45 smorzamento=40 ampiezza=100 mix=16",),
    "ragtime": ("riverbero: stanza=35 smorzamento=50 ampiezza=100 mix=10",),
    "klezmer": ("riverbero: stanza=35 smorzamento=45 ampiezza=100 mix=12",),
    "gospel": ("riverbero: stanza=62 smorzamento=40 ampiezza=100 mix=18",),
    "flamenco": ("riverbero: stanza=40 smorzamento=40 ampiezza=100 mix=16",),
    "rumba": ("riverbero: stanza=35 smorzamento=45 ampiezza=100 mix=12",),
    "salsa": ("riverbero: stanza=38 smorzamento=45 ampiezza=100 mix=12",),
    "rocknroll": ("riverbero: stanza=35 smorzamento=30 ampiezza=100 mix=20",),          # riverbero a molla
    "blues": ("riverbero: stanza=35 smorzamento=30 ampiezza=100 mix=20",),
    "reggae": ("riverbero: stanza=45 smorzamento=45 ampiezza=100 mix=14",),            # gli echi del dub sono scritti (core.reggae): il delay impastava il basso
    "lofi": ("passa_basso: frequenza=5000 pendenza=12", "eq: bassi=2 medi=0 alti=-2"),  # caldo e senza brillantezza
    "orchestrale": ("riverbero: stanza=60 smorzamento=40 ampiezza=100 mix=22",),        # riverbero di sala
    "ballata": ("riverbero: stanza=60 smorzamento=40 ampiezza=100 mix=18",),
    "funk": ("compressore: soglia=-20 rapporto=4 attacco=10 rilascio=120 guadagno=3",),  # compressione piu' marcata
    "disco": ("compressore: soglia=-20 rapporto=4 attacco=10 rilascio=120 guadagno=3",),
    "jazz": ("riverbero: stanza=25 smorzamento=50 ampiezza=100 mix=10",),                                                          # un club: asciutto ma non secco
    "swing": ("riverbero: stanza=25 smorzamento=50 ampiezza=100 mix=10",),
    "bossa": ("riverbero: stanza=25 smorzamento=50 ampiezza=100 mix=10",),
    "elettronica": ("delay: suddivisione=1/8p tempo=375 ripetizioni=30 mix=14", "riverbero: stanza=80 smorzamento=35 ampiezza=100 mix=25"),
    "pop": ("compressore: soglia=-18 rapporto=2.5 attacco=15 rilascio=150 guadagno=2", "riverbero: stanza=45 smorzamento=40 ampiezza=100 mix=14"),         # compatto e radiofonico
    "rock": ("compressore: soglia=-20 rapporto=2.5 attacco=15 rilascio=120 guadagno=0", "riverbero: stanza=20 smorzamento=50 ampiezza=100 mix=8"),       # potenza, niente coda
    "punk": ("compressore: soglia=-20 rapporto=3 attacco=12 rilascio=120 guadagno=3", "riverbero: stanza=20 smorzamento=50 ampiezza=100 mix=8"),
    "metal": ("compressore: soglia=-20 rapporto=3 attacco=12 rilascio=120 guadagno=1", "passa_alto: frequenza=40 pendenza=12"),                       # cassa e chitarre piu' definite
    "soul": ("riverbero: stanza=45 smorzamento=40 ampiezza=100 mix=16",),               # calore
    "country": ("riverbero: stanza=45 smorzamento=40 ampiezza=100 mix=16",),
    "valzer": ("riverbero: stanza=70 smorzamento=40 ampiezza=100 mix=22",),                                                          # spazio
    "ballata68": ("riverbero: stanza=70 smorzamento=40 ampiezza=100 mix=22",),
    "samba": ("compressore: soglia=-18 rapporto=2.5 attacco=15 rilascio=150 guadagno=2", "riverbero: stanza=20 smorzamento=50 ampiezza=100 mix=8"),        # percussioni in primo piano
    "chacha": ("compressore: soglia=-18 rapporto=2.5 attacco=15 rilascio=150 guadagno=2", "riverbero: stanza=20 smorzamento=50 ampiezza=100 mix=8"),
    "marcia": ("riverbero: stanza=55 smorzamento=45 ampiezza=100 mix=16",),               # una piazza: aria, senza coda lunga
    "balcanico78": ("riverbero: stanza=30 smorzamento=50 ampiezza=100 mix=10",),
    "afro68": ("compressore: soglia=-18 rapporto=2.5 attacco=15 rilascio=150 guadagno=2", "riverbero: stanza=20 smorzamento=50 ampiezza=100 mix=8"),
    "ska": ("riverbero: stanza=25 smorzamento=50 ampiezza=100 mix=10",),
    "grunge": ("compressore: soglia=-12 rapporto=2 attacco=20 rilascio=150 guadagno=0", "riverbero: stanza=30 smorzamento=50 ampiezza=100 mix=10"),
    "hiphop": ("compressore: soglia=-20 rapporto=4 attacco=10 rilascio=120 guadagno=3", "passa_basso: frequenza=7000 pendenza=12"),
    "polka": ("riverbero: stanza=45 smorzamento=40 ampiezza=100 mix=14",),
    "mazurka": ("riverbero: stanza=45 smorzamento=40 ampiezza=100 mix=14",),
    "tarantella": ("riverbero: stanza=30 smorzamento=50 ampiezza=100 mix=10",),
    "pianosolo": ("riverbero: stanza=60 smorzamento=40 ampiezza=100 mix=18",),
    "chitarrasola": ("riverbero: stanza=45 smorzamento=40 ampiezza=100 mix=14",),
    "minuetto": ("riverbero: stanza=60 smorzamento=40 ampiezza=100 mix=20",),
    "preludio": ("riverbero: stanza=65 smorzamento=40 ampiezza=100 mix=20",),
    "corale": ("riverbero: stanza=90 smorzamento=30 ampiezza=100 mix=32",),                                         # una chiesa
    "bigband": ("riverbero: stanza=40 smorzamento=45 ampiezza=100 mix=14",),                                         # una sala da ballo
    "fusion": ("compressore: soglia=-16 rapporto=2 attacco=15 rilascio=120 guadagno=0", "chorus: velocita=0.6 profondita=20 mix=25"),
    "newwave": ("chorus: velocita=0.5 profondita=40 mix=40", "delay: suddivisione=1/8p tempo=375 ripetizioni=30 mix=10",
                "riverbero: stanza=80 smorzamento=45 ampiezza=100 mix=26"),
    "psichedelico": ("delay: suddivisione=1/8p tempo=375 ripetizioni=35 mix=22", "chorus: velocita=0.4 profondita=45 mix=40",
                     "riverbero: stanza=75 smorzamento=35 ampiezza=100 mix=24"),
}

# il kit di batteria per genere (programma GM2 sul canale 10): nel testo un blocco «Strumento <Nome>: program=N percussione=si» e la
# traccia «Traccia Drums [<Nome>]:», che resta Drums per il mixer, la cassa da seguire e la lettura. Il nome va tradotto ma resta
# un identificatore (\w+). Funk e soul restano sul kit standard.
_GENRE_KIT = {
    "jazz": ("brush", 40), "swing": ("jazz", 32), "bossa": ("brush", 40), "ballata": ("room", 8), "ballata68": ("room", 8),
    "valzer": ("room", 8), "lofi": ("electronic", 24), "elettronica": ("electronic", 24), "disco": ("electronic", 24),
    "rock": ("power", 16), "metal": ("power", 16), "punk": ("power", 16), "marcia": ("orchestra", 48), "orchestrale": ("orchestra", 48),
    "chacha": ("jazz", 32), "reggae": ("room", 8), "balcanico78": ("room", 8),
    "blues": ("room", 8), "rocknroll": ("room", 8), "afro68": ("room", 8),
    "ska": ("room", 8), "grunge": ("power", 16), "hiphop": ("electronic", 24), "polka": ("room", 8), "mazurka": ("room", 8),
    "tarantella": ("room", 8), "bigband": ("jazz", 32), "newwave": ("electronic", 24), "psichedelico": ("room", 8),
    "modale": ("jazz", 32), "bluesacustico": ("room", 8), "rurale": ("room", 8), "folk": ("brush", 40),
}

_PLAIN_CHORD = re.compile(r"^(\d*)([A-G][#b]?)(m?)$")

_ROOT_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# in quali sezioni suona ogni parte
_ENTER = {
    "progression": (), "comp": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop", "fade"),
    "comp2": ("chorus", "bridge", "solo", "end", "loop"), "horn": ("chorus", "solo", "end"), "pad": ("chorus", "bridge", "end"), "harm": (), "bari": (), "reed": (), "low_reed": (), "trumpet": (),
    "bass": ("verse", "chorus", "bridge", "solo", "end", "loop"), "drums": ("verse", "chorus", "bridge", "solo", "end", "loop"),
    "melody": ("chorus", "solo", "end", "loop"),
}

_ENTER_FADE = ("comp",)

# lo sfumato: tutta la band ripete il groove del ritornello mentre il volume scende (prima restava solo l'accompagnamento,
# a volume fisso: sembrava la band che se ne va); la melodia tace
_FADE_PARTS = ("comp", "comp2", "bass", "drums")

# i fiati che rispondono alla melodia in ogni sezione, non solo nella strofa: il soul; lo ska, dove gli accordi pieni dei
# fiati sui tempi forti coprivano il fiato solista che canta nello stesso registro
_HORN_ANSWER_GENRES = ("soul", "ska")

# le eccezioni per genere (terza revisione, 3b): {genere: {parte: ruoli in cui suona}}, al posto di quelli di _ENTER
_GENRE_ENTER = {
    "modale": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "bass", "drums")}},
    "bluesacustico": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "drums")}},
    "rurale": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "drums")}},
    "folk": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "comp2", "horn", "bass", "drums")}},
    "sinfonica": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "comp2", "horn", "bass", "pad")}},
    "quartetto": {part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("melody", "comp", "comp2", "bass")},
    "concerto": {part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("melody", "comp", "comp2", "bass")},
    "notturno": {part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("melody", "comp")},
    "reel": {part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("melody", "comp", "comp2", "horn", "bass", "drums")},
    "tango": {part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("melody", "comp", "comp2", "bass")},
    "napoletana": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "comp2", "horn", "bass")}},
    "ragtime": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp",)}},
    "klezmer": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "comp2", "horn", "bass", "drums")}},
    "gospel": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "comp2", "pad", "bass", "drums")}},
    "flamenco": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "bass", "drums")}},
    "rumba": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "comp2", "bass", "drums")}},
    "salsa": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "horn", "bass", "drums")}},
    "chitarrasola": {"melody": ("chorus", "bridge", "solo", "end", "loop")},                # il ponte ha il suo tema
    "jazz": {"comp": ("intro", "verse", "chorus", "bridge", "end", "loop", "fade"),       # nell'assolo del fiato: solo basso e batteria
             "bass": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop")},       # l'intro: pianoforte e contrabbasso
    "swing": {"comp": ("intro", "verse", "chorus", "bridge", "end", "loop", "fade"),
              "bass": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop")},
    "reggae": {"comp2": ("verse", "chorus", "bridge", "solo", "end", "loop"),             # l'organo bubble anche nella strofa
               **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("bass", "drums", "horn")}},
    # l'hip hop: nella strofa c'e' lo spazio per la voce, il gancio sta nel ritornello
    "hiphop": {"melody": ("intro", "chorus", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("bass", "drums")},
               "comp2": ("verse", "chorus", "bridge", "solo", "end", "loop")},
    "funk": {part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("melody", "comp", "comp2", "bass", "drums", "horn") if part != "melody"},
    "disco": {part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "bass", "drums", "pad", "horn")},
    "soul": {"horn": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop"),         # i fiati rispondono gia' dalla strofa
             "comp2": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop"), "pad": ("chorus", "bridge", "end"),
             "drums": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop"),
             "bass": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop")},   # l'intro col basso: la chitarra suona le triadi sopra
    # orchestrale: il richiamo dei corni sugli archi, poi i due temi e lo sviluppo
    "orchestrale": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"),
                    **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "comp2", "horn", "bass", "pad", "drums")}},
    # marcia: la fanfara di tutta la banda
    "marcia": {part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("melody", "comp", "comp2", "horn", "bass", "drums")},
    # l'etnico 6/8: le percussioni entrano una alla volta, poi la marimba e le voci
    "afro68": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "comp2", "bass", "pad", "drums")}},
    "mazurka": {"melody": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop"), "bass": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop"), "drums": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop")},
    "polka": {"melody": ("chorus", "bridge", "solo", "end", "loop")},                    # il trio ha il suo tema
    "ska": {"horn": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop")},                    # i fiati: riff e risposte
    "metal": {"drums": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop")},                # l'attacco: batteria e riff insieme
    "punk": {part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "bass", "drums")},                 # il conto e l'attacco
    "lofi": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"),                         # il Rhodes da solo, poi il pad
             **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "comp2", "bass", "drums")}},
    "bossa": {"comp2": ("verse", "chorus", "bridge", "solo", "end", "loop")},                         # la chitarra apre, il pianoforte elettrico entra dopo
    "blues": {"melody": ("verse", "chorus", "solo", "end", "loop")},                                  # l'armonica canta gia' il primo giro
    "rocknroll": {"drums": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop"),             # il conto e il boogie insieme:
                  "bass": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop")},             # pianoforte, basso e batteria
    "samba": {"comp": ("verse", "chorus", "bridge", "solo", "end", "loop", "fade"), "comp2": ("verse", "chorus", "bridge", "solo", "end", "loop"),                 # l'intro e' la batucada, le percussioni sole
              "drums": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop")},
    "newwave": {part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop", "fade") for part in ("comp2", "bass", "drums", "pad")},
    "psichedelico": {part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop", "fade") for part in ("comp2", "bass", "drums")},
    "chacha": {**{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("drums", "horn", "bass")},
               "comp2": ("chorus", "solo", "end", "loop")},               # il cowbell e le percussioni aprono col montuno
    "balcanico78": {"melody": ("intro", "chorus", "solo", "end", "loop"), "horn": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop"),
                    "bass": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop")},                          # il clarinetto apre da solo, sopra gli accordi                                 # colpi di fiati anche nella strofa
    # la ballata: il basso da meta' della prima strofa, la batteria e la chitarra dalla seconda (core.ballata)
    "ballata": {part: ("verse", "chorus", "bridge", "solo", "end", "loop") for part in ("drums", "bass", "comp2")},
    "pop": {"comp2": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop"), "drums": ("intro", "verse", "chorus", "bridge", "solo", "end", "loop")},
    "country": {part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "comp2", "bass", "drums")},
    "ballata68": {part: ("verse", "chorus", "bridge", "solo", "end", "loop") for part in ("drums", "bass", "comp2")},
    # big band: la sezione dei fiati suona gia' nelle prime A (risponde alla melodia, poi spinge)
    "bigband": {"horn": ("intro", "verse", "chorus", "bridge", "solo", "end")},            # l'intro e' degli ottoni
    # grunge: la strofa con la chitarra pulita, il riff con le due distorte (core.grunge)
    "grunge": {"comp": ("intro", "chorus", "bridge", "solo", "end", "loop"), "pad": ("intro", "chorus", "solo", "end", "loop"),
               "comp2": ("verse", "bridge", "fade"),
               **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop", "fade") for part in ("bass", "drums")}},
    # tarantella: il tamburello e la chitarra, poi il basso
    "tarantella": {"melody": ("verse", "chorus", "bridge", "solo", "end", "loop"), **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("comp", "comp2", "bass", "drums")}},
    "elettronica": {"comp": ("verse", "chorus", "bridge", "solo", "end", "loop", "fade"),   # l'intro e' cassa, piatti e arpeggio
                    **{part: ("intro", "verse", "chorus", "bridge", "solo", "end", "loop") for part in ("drums", "comp2", "bass")},
                    "melody": ("verse", "chorus", "bridge", "solo", "end", "loop")},     # nella salita la nota che martella
}

# l'intro di groove: nei generi da ballo e da band la sezione ritmica attacca subito, a intensita' normale (l'accompagnamento da
# solo e leggero lasciava un accordo per battuta e il silenzio); il valzer ha bisogno del basso sul primo tempo («um-pa-pa»)
_GROOVE_INTRO = ("pop", "rock", "funk", "disco", "reggae", "country", "ska", "hiphop", "polka", "mazurka", "fusion", "newwave", "bigband")

# lo stacco per genere (3c): (dove, come, battute). "hit": colpo d'insieme sul primo tempo e silenzio; "drop": restano gli
# accordi in levare, basso e batteria tacciono; "fill": suona solo la batteria, un fill
_GENRE_BREAK = {
    "funk": ("before_last_chorus", "hit", 1), "soul": ("before_last_chorus", "hit", 1), "rock": ("before_last_chorus", "hit", 1),
    "punk": ("before_last_chorus", "hit", 1), "reggae": ("before_last_chorus", "drop", 2),
    "jazz": ("before_solo", "fill", 1), "swing": ("before_solo", "fill", 1),
    "metal": ("before_last_chorus", "hit", 1), "orchestrale": ("before_last_chorus", "hit", 1),          # il colpo d'insieme e il silenzio
    "pop": ("before_last_chorus", "drop", 1),                                                             # restano gli accordi, poi rientra tutto
    "marcia": ("before_last_chorus", "fill", 1), "afro68": ("before_last_chorus", "fill", 1),
    "elettronica": ("before_last_chorus", "drop", 1), "bossa": ("before_last_chorus", "hit", 1), "valzer": ("before_last_chorus", "hit", 1),
    "rocknroll": ("before_last_chorus", "hit", 1), "blues": ("before_solo", "hit", 1),                      # il blues: lo stacco prima del primo assolo
    "country": ("before_last_chorus", "hit", 1), "disco": ("before_last_chorus", "fill", 1),
    "ska": ("before_last_chorus", "hit", 1), "grunge": ("before_last_chorus", "hit", 1), "tarantella": ("before_last_chorus", "fill", 1),
    "bigband": ("before_solo", "fill", 1), "fusion": ("before_last_chorus", "hit", 2), "newwave": ("before_last_chorus", "drop", 1),
    "psichedelico": ("before_last_chorus", "fill", 1),
    "samba": ("before_last_chorus", "fill", 1), "chacha": ("before_last_chorus", "fill", 1), "balcanico78": ("before_last_chorus", "hit", 1),            # il rullo e le percussioni da soli
}

_BREAK_PARTS = {"hit": ("comp", "comp2", "horn", "bass", "drums"), "drop": ("comp", "comp2"), "fill": ("drums",)}

# i finali per genere (3d): quello di partenza (se non lo si sceglie), il colore dell'ultimo accordo e i colpi finali
_GENRE_ENDING = {"modale": "rallentando", "bluesacustico": "cadenza", "rurale": "cadenza", "folk": "rallentando", "sinfonica": "cadenza", "quartetto": "cadenza", "concerto": "rallentando", "notturno": "rallentando", "reel": "cadenza", "tango": "cadenza", "napoletana": "rallentando", "ragtime": "cadenza", "klezmer": "cadenza", "gospel": "rallentando", "flamenco": "cadenza", "rumba": "cadenza", "salsa": "cadenza",
                 "balcanico78": "cadenza",                # i tre colpi sul 3+2+2 (core.balcanico)
                 "chacha": "cadenza",                     # a tempo, «cha-cha-cha» (core.chacha)
                 "blues": "cadenza",                      # lo stop, l'ultima frase e tutti insieme (core.blues)
                 "polka": "cadenza",                      # il liscio chiude a tempo, col «ta-ta» (core.polka)
                 "bigband": "cadenza",                    # la big band chiude col colpo d'insieme, non sfuma
                 "funk": "sfumato", "disco": "sfumato", "reggae": "sfumato", "samba": "sfumato", "country": "rallentando",
                 "rock": "rallentando", "metal": "rallentando", "jazz": "rallentando", "orchestrale": "rallentando",
                 "afro68": "sfumato", "soul": "sfumato", "valzer": "rallentando", "ballata": "rallentando", "ballata68": "rallentando",
                 "bossa": "sfumato", "lofi": "sfumato", "elettronica": "sfumato", "hiphop": "sfumato", "pianosolo": "rallentando",
                 "chitarrasola": "rallentando", "preludio": "rallentando", "corale": "rallentando", "minuetto": "rallentando",
                 "psichedelico": "sfumato", "fusion": "cadenza",      # la fusion chiude con due colpi netti (core.fusion)
                 "grunge": "cadenza"}                     # a tempo, l'accordo lasciato suonare (core.grunge)

_FINAL_CHORD = {"bluesacustico": "7", "rurale": "7", "jazz": "6", "swing": "6", "blues": "7", "rocknroll": "7", "bossa": "maj9", "country": "6", "soul": "6"}

_FINAL_HITS = ("marcia", "punk", "rocknroll", "swing")

_LAST_CHORD = re.compile(r"(\d*)([A-G][#b]?)([^\s|]*)(\s*\|?\s*)$")

_FINAL_INTERVAL = {"6": 9, "7": 10, "maj9": 2}

_NOTE_IN_CHORD = re.compile(r"([a-g][#b]?)\*(\d)")

_FINAL_SYMBOL = re.compile(r"^(\d*)([A-G][#b]?)(|maj7|7|6|9|maj9)(\*\d+)?$")

_CHORD_TOKEN = re.compile(r"(?<![\w\]\[=])(\d*\[[^\[\]]+\]|\d*[A-G][#b]?[A-Za-z0-9]*(?:\*\d+)?)(?![\w\]\[=@:])")

# la seconda voce del genere (2c): terze o seste parallele sotto la melodia, nei ritornelli (con lo sviluppo del tema)
_GENRE_SECOND_VOICE = {"folk": "thirds", "napoletana": "thirds", "bigband": "thirds", "polka": "thirds", "mazurka": "thirds", "marcia": "thirds", "afro68": "thirds", "pop": "thirds", "country": "thirds", "soul": "thirds", "orchestrale": "thirds", "ballata": "thirds", "bossa": "thirds", "chacha": "thirds", "balcanico78": "thirds",
                       "metal": "thirds",                                    # le due chitarre soliste in terza
                       "valzer": "sixths", "ballata68": "sixths"}

# la melodia della strofa (3a): piu' rada del ritornello, che resta il culmine; non nei brani brevissimi
_VERSE_MELODY_STYLE = {"melody_lively": "melody_period", "melody_period": "melody_ballad", "melody_aaba": "melody_period",
                       "melody_ballad": "melody_ballad"}

# ...ma nei generi del sax che risponde la strofa e' un riff a botta e risposta, non una melodia lenta
_GENRE_VERSE_MELODY = {"rocknroll": "melody_riff", "blues": "melody_riff", "swing": "melody_riff"}

# ...e nei balli la strofa non scende al livello leggero (quarti e minime): resta a ottavi come il ritornello
_DANCE_VERSE_GENRES = ("polka", "tarantella")

# il blues: nei giri del tema (non nell'assolo) la melodia e' il verso A A B di dodici battute (vedi melody_blues)
_BLUES_HEAD_ROLES = ("verse", "chorus", "end", "loop")

# l'intro del genere con la sua intensita' (di solito leggera): il rock'n'roll attacca col boogie pieno, pianoforte e basso
_GENRE_INTRO_INTENSITY = {"rocknroll": "normal", **{g: "normal" for g in ("pop", "rock", "funk", "disco", "reggae", "country", "ska", "punk",
                                                                              "hiphop", "polka", "mazurka", "fusion", "newwave")}}

# dove il fiato suona pieno: sopra si va solo nel ritornello piu' intenso, come grido voluto (MIDI, suoni reali)
# il flauto sopra il do6 (84) diventa stridulo: la melodia resta nella sua ottava piena (il ritornello sale al massimo di una terza minore)
# gli altri strumenti della melodia, misurati in ogni genere (tools/misura_melodie.py, test_every_melody_instrument_stays_below_its_ceiling):
# dove cominciano a stridere (chitarre a nylon e acciaio sopra il do6, il violino sopra il mi6, l'oboe sopra il mi6 scarso, la tromba
# sopra il do6, il trombone sopra il re5, il corno sopra il sol5, l'armonica sopra il do6...)
_COMFORT_HIGH = {"Tenor_Sax": 75, "Alto_Sax": 80, "Baritone_Sax": 68, "Soprano_Sax": 87, "Flute": 84,
                 "Trumpet": 84, "Clarinet": 86, "Oboe": 88, "Harmonica": 84, "Accordion": 86, "Trombone": 72, "French_Horn": 79,
                 "Fiddle": 86, "Violin": 91, "Sitar": 84, "Vibraphone": 89, "Pan_Flute": 86, "Ocarina": 84, "Shakuhachi": 84, "Shanai": 82, "Koto": 84,
                 "Kalimba": 84, "Dulcimer": 88, "Mandolin": 88, "Steel_Drums": 84,
                 "Nylon_Guitar": 84, "Clean_Guitar": 84, "Acoustic_Guitar_Steel": 84, "Overdriven_Guitar": 88, "Distortion_Guitar": 88,
                 "Lead_1_square": 88, "Lead_2_sawtooth": 88, "Muted_Trumpet": 82, "Bassoon": 69}

# senza tetto: tastiere e organi, che suonano pieni su tutta la tastiera
_NO_COMFORT_HIGH = ("Piano", "Electric_Piano_1", "Electric_Piano_2", "Church_Organ", "Rock_Organ", "Pad_3_polysynth", "Polysynth", "Lead")

# fin dove sale l'ultimo ritornello spostato all'ottava sopra (MIDI), per gli strumenti che sopra diventano stridenti
_OCTAVE_LIFT_HIGH = {"Harmonica": 86, "Trumpet": 86, "Clarinet": 89, "Oboe": 89, "Accordion": 88, "Trombone": 74,
                     "Lead_1_square": 91, "Lead_2_sawtooth": 91}

_SCREAM = 3

# ------------------------------------------------------------ chiavi e atmosfere

_NAMES_SHARP = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

_NAMES_FLAT = ("C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B")

_KEYS = {"major": ("C", "G", "D", "F", "A", "Bb"), "minor": ("Am", "Em", "Dm", "Gm", "Bm", "Cm")}

# Le tonalita' per famiglia di generi, con i pesi: i generi da chitarra stanno dove la chitarra suona piena (Mi, La, Re, Sol, Mim,
# Lam), quelli dei fiati dove suonano sax e tromba (Si bemolle, Mi bemolle, Fa, Do, Solm, Dom); gli altri tutte. Il seme della
# tonalita' tiene conto del genere: lo stesso seme non da' la stessa tonalita' in ogni genere.
_KEY_WEIGHTS = {
    "guitar": {"major": {"E": 3, "A": 3, "D": 3, "G": 3, "C": 1, "F": 0.7, "Bb": 0.2},
               "minor": {"Em": 3, "Am": 3, "Dm": 2, "Bm": 1.5, "F#m": 1, "Gm": 0.5, "Cm": 0.2}},
    # il blues acustico: gli accordi della prima posizione, i bassi a vuoto
    "delta": {"major": {"E": 4, "A": 4, "G": 2, "D": 1.5, "C": 1}, "minor": {"Em": 4, "Am": 4, "Dm": 2, "Bm": 0.5}},
    # la chitarra sola: le tonalita' con tante corde a vuoto
    "nylon": {"major": {"C": 3, "G": 3, "D": 3, "A": 3, "E": 2}, "minor": {"Am": 4, "Em": 4, "Dm": 3, "Bm": 1}},
    # il metal: la tonica sulle corde piu' basse, dove il palmo stoppa
    "metal": {"major": {"E": 3, "F": 1, "F#": 1, "G": 1}, "minor": {"Em": 4, "F#m": 2, "Fm": 1.5, "Gm": 1}},
    "horn": {"major": {"Bb": 3, "Eb": 3, "F": 3, "C": 2, "G": 1, "Ab": 0.8, "D": 0.4},
             "minor": {"Gm": 3, "Cm": 3, "Dm": 2.5, "Am": 2, "Fm": 0.8, "Em": 0.6, "Bm": 0.2}},
    "any": {"major": {"C": 3, "G": 3, "D": 3, "F": 3, "A": 3, "Bb": 3, "E": 1.5, "Eb": 1.5, "Ab": 0.7},
            "minor": {"Am": 3, "Em": 3, "Dm": 3, "Gm": 3, "Bm": 3, "Cm": 3, "F#m": 1.2, "Fm": 0.7}},
}

_KEY_FAMILY = {"metal": "metal", **{g: "guitar" for g in ("rock", "blues", "country", "punk", "rocknroll", "grunge", "newwave",
                                         "psichedelico")}, "chitarrasola": "nylon", "folk": "nylon", "bluesacustico": "delta", "rurale": "guitar", "modale": "horn",
               **{g: "horn" for g in ("jazz", "swing", "bigband", "soul", "funk", "ska", "fusion")}}

# i «sapori» di un genere, scelti dall'atmosfera: la new wave cupa (minore, il basso che porta il riff, la chitarra
# pulita che arpeggia col chorus, il tappeto di archi sintetici, il charleston a ottavi anche nel ritornello) e quella
# nervosa e ballabile (giri di uno o due accordi, la chitarra stoppata a sedicesimi, il basso sincopato)
_GENRE_FLAVORS = {
    "newwave": (
        {"moods": ("malinconica", "oscura", "sognante", "tesa", "misteriosa", "nostalgica"),
         "recipe": {"bpm": 132, "drums": "rock", "bass": "riff8", "comp": "arpeggio_up", "comp2": "sustained", "melody": "cantabile",
                    "prog": {"major": ("pop", "borrowed_flat6", "royal_road"), "minor": ("wave_dark", "wave_fall", "minor_plagal", "phrygian")},
                    "keep_hat": True},
         "instruments": {"comp": "Clean_Guitar", "comp2": "Pad_3_polysynth", "bass": "Bass", "melody": "Lead_2_sawtooth", "pad": "Synth_Strings_1"},
         "alts": {"melody": ("Lead_2_sawtooth", "Lead_1_square"), "comp": ("Clean_Guitar",), "comp2": ("Pad_3_polysynth",),
                  "bass": ("Bass",)},
         "bass_alts": ("riff8",)},
        {"moods": ("allegra", "energica"),
         "recipe": {"bpm": 116, "drums": "funk", "bass": "funk16", "comp": "scratch", "comp2": "sustained", "melody": "vivace",
                    "prog": {"major": ("funk_vamp", "mixolydian", "funk_vamp"), "minor": ("funk_minor", "dorian_vamp", "funk_minor")},
                    "keep_hat": True},
         "instruments": {"comp": "Clean_Guitar", "comp2": "Pad_3_polysynth", "bass": "Bass", "melody": "Lead_1_square", "pad": "Synth_Strings_1"},
         "alts": {"melody": ("Lead_1_square", "Lead_2_sawtooth"), "comp": ("Clean_Guitar",), "comp2": ("Pad_3_polysynth", "Rock_Organ"),
                  "bass": ("Bass", "Synth_Bass_1")},
         "bass_alts": ("funk16", "octaves")},
        # la dritta (senza atmosfere sue: la sceglie il seme della batteria, due brani accesi su tre): basso a crome, drum machine
        {"moods": (),
         "recipe": {"bpm": 128, "drums": "rock", "bass": "eighths", "comp": "arpeggio_up", "comp2": "sustained", "melody": "vivace",
                    "prog": {"major": ("mixolydian", "psych_climb", "borrowed_flat6"), "minor": ("wave_dark", "wave_fall", "minor_epic")},
                    "keep_hat": True},
         "instruments": {"comp": "Clean_Guitar", "comp2": "Pad_3_polysynth", "bass": "Synth_Bass_1", "melody": "Lead_2_sawtooth", "pad": "Synth_Strings_1"},
         "alts": {"melody": ("Lead_2_sawtooth", "Lead_1_square"), "comp": ("Clean_Guitar",),
                  "comp2": ("Pad_3_polysynth",), "bass": ("Synth_Bass_1", "Bass")},
         "bass_alts": ("eighths", "octaves")},
    ),
}

# l'arrangiamento della big band: intro degli ottoni (il ritmo del charleston), il tema (AABA) suonato dalla sezione con gli
# ottoni che rispondono, un giro di assolo con i fiati dietro, il tema di nuovo con l'ultima A suonata da tutti gli ottoni sopra
# la sezione (lo «shout») e il colpo finale (core.bigband)
_CHART_GENRES = ("bigband",)
# il ruolo della melodia nelle sezioni del tema (core.melody_bigband): il riff nelle A, le note guida nel ponte, la tonica alla fine
# il ruolo che la melodia del jazz riceve per ogni sezione (core.melody_jazz); quelle che mancano: il tema
_ROCKNROLL_MELODY_ROLE = {"chorus": "chorus", "loop": "chorus", "end": "end", "solo": "solo"}
# le atmosfere in cui il tema del jazz respira: note lunghe, poche crome (core.melody_jazz, LYRIC_CELLS)
_LYRIC_MOODS = ("nostalgica", "malinconica", "calma", "romantica", "sognante", "serena", "sensuale", "intima", "misteriosa")
_STANDARD_MELODY_ROLE = {"end": "end", "bridge": "bridge", "solo": "solo"}
# i generi che nell'ultimo giro di un'AABA fanno l'assolo sulle prime due A: il tema rientra dal ponte
_SOLO_CHORUS_GENRES = ("jazz", "swing")
_CHART_MELODY_ROLE = {"verse": "theme", "chorus": "theme", "end": "end", "bridge": "bridge"}
# lo strumento delle voci della sezione (core.bigband.sax_section) sotto quello del tema: un sassofono piu' grave
_CHART_SECTION = {"Trumpet": "Alto_Sax", "Alto_Sax": "Tenor_Sax", "Tenor_Sax": "Baritone_Sax", "Trombone": "Baritone_Sax"}

# ------------------------------------------------------------ il brano

_LEVELS = ("light", "normal", "full")

_ORGAN_VELOCITY = 0.68

# Misurato col pacchetto di suoni del telefono (FluidSynth, un brano per genere): a pari velocity questi strumenti, con gli accordi a
# 4-6 note, stanno 3-7 dB sopra il basso e la melodia e hanno picchi vicini al fondo scala. La velocity scritta si riduce di questo fattore.
_INSTRUMENT_VELOCITY = {"Jazz_Guitar": 0.78, "Electric_Piano_1": 0.8, "Overdriven_Guitar": 0.65}

# L'equilibrio fra le parti. Misurato con FluidSynth, il SoundFont incluso nel telefono (TimGM6mb) e il pacchetto acustico, un
# brano per genere, ogni parte da sola (RMS dove suona): la velocity scritta si moltiplica per un fattore che porta ogni parte al
# suo livello rispetto alla melodia, che sta davanti. Gli obiettivi (dB, a velocity 1:1 si va dove la parte suona naturalmente):
# melodia -30, batteria -31, basso -32, accompagnamento -34, secondo accompagnamento -36, fiati e seconda voce -35, tappeto -40.
# Prima il fattore era solo per strumento e valeva anche per la melodia: la chitarra distorta o l'organo che suonano la melodia
# scendevano come negli accordi, 11-17 dB sotto la band; gli archi del tappeto stavano 9-14 dB sopra la melodia.
_PART_VELOCITY = {"melody": 1.05, "bass": 0.97, "drums": 0.94, "comp": 0.76, "comp2": 0.7, "horn": 0.61, "pad": 0.51, "harm": 0.95}

_PART_INSTRUMENT_VELOCITY = {
    ("bass", "Acoustic_Bass"): 0.91,
    ("bass", "Bass"): 0.99,
    ("bass", "Cello"): 0.86,
    ("bass", "Fretless_Bass"): 1.2,
    ("bass", "Slap_Bass_1"): 1.0,
    ("bass", "Synth_Bass_1"): 0.95,
    ("bass", "Tuba"): 0.97,
    ("comp2", "Accordion"): 0.53,
    ("comp2", "Acoustic_Guitar_Steel"): 0.83,
    ("comp2", "Banjo"): 0.71,
    ("comp2", "Clean_Guitar"): 0.66,
    ("comp2", "Drawbar_Organ"): 0.69,
    ("comp2", "Electric_Guitar_Muted"): 0.66,
    ("comp2", "Electric_Piano_1"): 0.58,
    ("comp2", "Harp"): 0.83,
    ("comp2", "Nylon_Guitar"): 0.54,
    ("comp2", "Pad_2_warm"): 0.91,
    ("comp2", "Piano"): 0.77,
    ("comp2", "Pizzicato_Strings"): 0.76,
    ("comp", "Accordion"): 0.59,
    ("comp", "Brass_Section"): 0.9,
    ("comp", "Clavinet"): 0.71,
    ("comp", "Clean_Guitar"): 0.81,
    ("comp", "Distortion_Guitar"): 0.65,
    ("comp", "Drawbar_Organ"): 0.67,
    ("comp", "Electric_Piano_1"): 0.68,
    ("comp", "Jazz_Guitar"): 0.6,
    ("comp", "Kalimba"): 0.84,
    ("comp", "Nylon_Guitar"): 0.66,
    ("comp", "Overdriven_Guitar"): 0.85,
    ("comp", "Pad_3_polysynth"): 0.86,
    ("comp", "Piano"): 0.86,
    ("comp", "Strings"): 0.83,
    ("drums", "Drums"): 0.94,
    ("harm", "Clarinet"): 0.97,
    ("harm", "Flute"): 0.92,
    ("horn", "Brass_Section"): 0.69,
    ("horn", "French_Horn"): 0.53,
    ("melody", "Alto_Sax"): 1.0,
    ("melody", "Clarinet"): 0.99,
    ("melody", "Clean_Guitar"): 1.3,
    ("melody", "Electric_Piano_1"): 1.03,
    ("melody", "Electric_Piano_2"): 1.3,
    ("melody", "Flute"): 1.15,
    ("melody", "Harmonica"): 1.07,
    ("melody", "Lead_1_square"): 1.04,
    ("melody", "Oboe"): 1.09,
    ("melody", "Overdriven_Guitar"): 1.2,
    ("melody", "Rock_Organ"): 1.21,
    ("melody", "Tenor_Sax"): 1.02,
    ("melody", "Trumpet"): 1.19,
    ("melody", "Violin"): 0.96,
    ("pad", "Strings"): 0.51,
    # gli strumenti dell'etnico 6/8, misurati da soli (TimGM6mb e FluidR3): il tema al livello del flauto (la risposta: _GENRE_INSTRUMENT_VELOCITY)
    ("melody", "Pan_Flute"): 1.2, ("melody", "Ocarina"): 0.93, ("melody", "Shakuhachi"): 1.13, ("melody", "Shanai"): 1.25, ("melody", "Sitar"): 1.35,
    ("melody", "Koto"): 1.35, ("melody", "Kalimba"): 1.3, ("melody", "Dulcimer"): 1.35, ("melody", "Steel_Drums"): 1.35,
    ("harm", "Pan_Flute"): 0.9, ("harm", "Ocarina"): 0.7, ("harm", "Dulcimer"): 1.2, ("harm", "Koto"): 1.1,
}

# i colori degli accordi che il genere non usa e cosa diventano: la variabilita' e l'atmosfera colorano allo stesso modo ogni
# genere, ma una marcia o un valzer non hanno la settima maggiore, il balcanico nemmeno, il rock'n'roll usa la sesta
_CLASSICAL = {"maj9": "", "maj7": "", "add9": "", "sus2": "", "m9": "m", "m7": "m", "13": "7", "9": "7", "7sus4": "7", "6": "", "m6": "m"}

_GENRE_CHORD_STYLE = {"marcia": _CLASSICAL, "valzer": _CLASSICAL, "polka": _CLASSICAL, "mazurka": _CLASSICAL, "tarantella": _CLASSICAL,
                      "minuetto": _CLASSICAL, "corale": _CLASSICAL, "quartetto": _CLASSICAL, "concerto": _CLASSICAL, "reel": _CLASSICAL, "tango": _CLASSICAL, "napoletana": _CLASSICAL, "ragtime": _CLASSICAL, "klezmer": _CLASSICAL, "flamenco": _CLASSICAL, "rumba": _CLASSICAL, "gospel": {"maj9": "", "maj7": "", "6": "", "9": "7", "13": "7"}, "rock": {"maj9": "", "maj7": "", "6": "", "m7": "m", "m9": "m", "9": "7", "13": "7"},
                      "grunge": {"maj9": "", "maj7": "", "6": ""},
                      "ska": {"maj9": "", "maj7": ""},
                      "newwave": {"maj9": "add9", "maj7": "", "6": "", "13": "7", "9": "7", "m9": "m7"},
                      "psichedelico": {"maj9": "", "maj7": "", "6": ""},       # modale: niente sensibile
                      "chacha": {"maj9": "", "maj7": "", "add9": "", "sus2": "", "m9": "m7", "13": "7", "9": "7", "7sus4": "7"},
                      "balcanico78": {"maj9": "", "maj7": "", "add9": "", "sus2": "", "6": "", "m9": "m7"},
                      "rocknroll": {"maj9": "6", "maj7": "6"}}

_KEY_NAMES = ("C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")

_SYMBOL_NOTE = re.compile(r"([A-G][#b]?)")

_FILL_SECONDS = 4.0

# i generi col loro giro scelto da soli (core.modale, core.blues_acustico, core.folk, core.sinfonica): {genere: {modo: (strofa, ritornello,
# ponte)}}. Nel blues i tre giri sono lo stesso; nella sinfonica il secondo tema e' in maggiore e lo sviluppo in minore
_OWN_PROGS = {
    "modale": {"major": (("modal_lydian", "modal_lydian_still"),) * 3, "minor": (("modal_dorian", "modal_dorian_step", "modal_dorian_fall"),) * 3},
    "bluesacustico": {"major": (("delta_twelve", "delta_quick", "delta_still", "delta_eight"),), "minor": (("delta_minor_twelve", "delta_minor_eight"),)},
    "rurale": {"major": (("country_twelve", "ragtime_twelve", "country_eight", "ragtime_eight"),), "minor": (("minor_twelve", "minor_eight"),)},
    "folk": {"major": (("folk_ballad", "folk_walk", "folk_mixolydian"), ("folk_refrain", "folk_open_refrain"), ("folk_ballad",)),
             "minor": (("folk_dorian", "folk_lament", "folk_road"), ("folk_dark_refrain", "folk_light_refrain"), ("folk_dorian",))},
    "sinfonica": {"major": (("symph_period", "symph_gallant", "symph_hymn"), ("symph_song", "symph_answer"), ("symph_sequence", "symph_pedal")),
                  "minor": (("symph_storm", "symph_sigh"), ("symph_song", "symph_answer"), ("symph_sequence", "symph_pedal"))},
    "quartetto": {"major": (("quartet_period", "quartet_gallant", "quartet_hunt"), ("quartet_song", "quartet_grace"), ("quartet_talk", "symph_sequence")),
                  "minor": (("quartet_shade", "quartet_sigh"), ("quartet_song", "quartet_grace"), ("quartet_talk", "symph_sequence"))},
    "concerto": {"major": (("concerto_solo", "concerto_chain"), ("concerto_tutti", "concerto_steps"), ("concerto_dark", "concerto_dark_chain")),
                 "minor": (("concerto_minor_solo", "concerto_dark_chain"), ("concerto_minor_tutti", "concerto_dark"), ("concerto_light", "concerto_chain"))},
    "notturno": {"major": (("nocturne_song", "nocturne_moon", "nocturne_lake"), ("nocturne_song",), ("nocturne_veil", "nocturne_night")),
                 "minor": (("nocturne_night", "nocturne_shadow", "nocturne_veil"), ("nocturne_night",), ("nocturne_dawn", "nocturne_moon"))},
    "reel": {"major": (("reel_home", "reel_swing", "reel_down"), ("reel_high", "reel_lift"), ("reel_swing", "reel_home")),
             "minor": (("reel_dorian", "reel_dark"), ("reel_minor_high", "reel_dark"), ("reel_dark", "reel_dorian"))},
    "tango": {"major": (("tango_bright",), ("tango_bright_song",), ("tango_trio", "tango_trio_soft")),
              "minor": (("tango_first", "tango_descent"), ("tango_song", "tango_light"), ("tango_trio", "tango_trio_soft"))},
    "napoletana": {"major": (("naples_sea", "naples_boat"), ("naples_refrain", "naples_open"), ("naples_sea",)),
                   "minor": (("naples_verse", "naples_sigh"), ("naples_refrain", "naples_open"), ("naples_verse",))},
    "ragtime": {"major": (("rag_home", "rag_circle", "rag_bright", "rag_stroll"), ("rag_turn", "rag_dim", "rag_answer"), ("rag_trio", "rag_trio_soft", "rag_trio_song")),
                "minor": (("rag_minor", "rag_minor_down"), ("rag_minor_turn",), ("rag_trio", "rag_trio_soft", "rag_trio_song"))},
    "klezmer": {"major": (("klez_bright", "klez_bright_dance"), ("klez_bright_dance",), ("klez_bright_third",)),
                "minor": (("klez_home", "klez_sway"), ("klez_dance", "klez_minor", "klez_turns"), ("klez_light", "klez_minor"))},
    "gospel": {"major": (("gospel_walk", "gospel_river", "gospel_circle", "gospel_home"), ("gospel_lift", "gospel_shout", "gospel_plea"), ("gospel_walk", "gospel_home")),
               "minor": (("gospel_minor", "gospel_minor_river", "gospel_minor_walk"), ("gospel_minor_lift",), ("gospel_minor",))},
    "flamenco": {"major": (("flam_joy", "flam_joy_song"), ("flam_joy_song", "flam_joy"), ("flam_joy",)),
                 "minor": (("flam_home", "flam_song"), ("flam_fall", "flam_song", "flam_deep"), ("flam_fall",))},
    "rumba": {"major": (("rumba_sun", "rumba_walk"), ("rumba_party",), ("rumba_sun",)),
              "minor": (("rumba_fall", "rumba_night"), ("rumba_song", "rumba_open"), ("rumba_fall",))},
    "salsa": {"major": (("salsa_sun", "salsa_garden"), ("salsa_coro",), ("guajira",)),
              "minor": (("salsa_street", "salsa_harbor"), ("salsa_minor_coro",), ("salsa_minor_vamp",))},
}
# quante volte su uno un'atmosfera maggiore si suona in minore (il jazz modale) o una minore in maggiore (il blues)
_OTHER_MODE = {"klezmer": ("major", 0.9), "flamenco": ("major", 0.85), "rumba": ("major", 0.75), "tango": ("major", 0.6), "salsa": ("major", 0.5), "ragtime": ("minor", 0.6), "gospel": ("minor", 0.5),
               "modale": ("major", 0.55), "bluesacustico": ("minor", 0.6), "rurale": ("minor", 0.6)}
# i giri delle sezioni di quattro battute: l'introduzione e la coda
_OWN_SHORT = {"bluesacustico": {"major": ("delta_turn", None), "minor": ("delta_minor_turn", None)},
              "rurale": {"major": ("country_turn", None), "minor": ("minor_turn", None)},
              "sinfonica": {"major": ("symph_call", "symph_coda"), "minor": ("symph_call_minor", "symph_coda")},
              "quartetto": {"major": ("symph_call", "symph_coda"), "minor": ("symph_call_minor", "quartet_close")},
              "concerto": {"major": ("symph_call", "concerto_cadence"), "minor": ("symph_call_minor", "concerto_minor_cadence")},
              "notturno": {"major": ("symph_call", "nocturne_close"), "minor": ("symph_call_minor", "quartet_close")},
              "reel": {"major": ("reel_close", "reel_close"), "minor": ("reel_minor_close", "reel_minor_close")},
              "tango": {"major": ("tango_bright_close", "tango_bright_close"), "minor": ("tango_close", "tango_close")},
              "napoletana": {"major": ("naples_close", "naples_close"), "minor": ("naples_minor_call", "naples_close")},
              "ragtime": {"major": ("rag_close", "rag_close"), "minor": ("tango_close", "tango_close")},
              "klezmer": {"major": ("tango_bright_close", "tango_bright_close"), "minor": ("klez_close", "klez_close")},
              "gospel": {"major": ("gospel_amen", "gospel_amen"), "minor": ("gospel_minor_amen", "gospel_minor_amen")},
              "flamenco": {"major": ("flam_joy", "tango_bright_close"), "minor": ("flam_fall", "flam_close")},
              "rumba": {"major": ("tango_bright_close", "tango_bright_close"), "minor": ("andalusian", "flam_close")},
              "salsa": {"major": ("guajira", "salsa_close"), "minor": ("salsa_minor_vamp", "salsa_minor_close")}}
