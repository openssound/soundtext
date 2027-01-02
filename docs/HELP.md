# Guida utente — SoundText

## Indice

La guida è divisa in sei parti; un clic su un titolo porta alla sezione.

**Parte 1 — Primi passi**

- [1. Concetti di base](#1)
  - [1.1 La finestra](#1.1)
  - [1.2 Il primo brano](#1.2)
  - [1.3 Terminologia](#1.3)
  - [1.4 Cerca un comando (Ctrl+K) e scorciatoie](#1.4)
  - [1.5 Evidenziazione sintattica e scorciatoie](#1.5)
  - [1.6 Annulla/Ripeti](#1.6)
  - [1.7 Salvataggio automatico e recupero](#1.7)
  - [1.8 Lingua dell'interfaccia](#1.8)
- [2. Salvataggio progetto](#2)
- [3. Riproduzione](#3)
  - [3.1 Barra di avanzamento ed evidenziazione del token in esecuzione](#3.1)
  - [3.2 Modifiche al mixer durante la riproduzione](#3.2)
  - [3.3 Metronomo](#3.3)
  - [3.4 Umanizza](#3.4)
  - [3.5 Uscita audio su JACK](#3.5)

**Parte 2 — Scrivere la musica**

- [4. ST-Syntax (grammatica del SoundText Language)](#4)
  - [4.1 Stato Corrente](#4.1)
  - [4.2 Valori di nota espliciti (`'8.`)](#4.2)
  - [4.3 Controlli di battuta (`|`) e commenti (`//`)](#4.3)
  - [4.4 Gruppi di ripetizione](#4.4)
  - [4.5 Tuplet (terzine / quintine / settimine)](#4.5)
  - [4.6 Legature e swing](#4.6)
  - [4.7 Modificatori della nota (e dell'accordo)](#4.7)
  - [4.8 Più voci nella stessa traccia (`{ ; }`)](#4.8)
  - [4.9 Testo cantato (`"..."`)](#4.9)
  - [4.10 Ottave relative e tonalità](#4.10)
  - [4.11 Trasposizione (`transpose=`, `%Nome+N`)](#4.11)
- [5. Accordi](#5)
  - [5.1 Voicing esplicito sugli accordi (`.stile`)](#5.1)
  - [5.2 Basso alternativo sugli accordi (accordo "slash")](#5.2)
- [6. Congelare gli accordi](#6)
  - [6.1 Scegliere il voicing con un doppio click](#6.1)
  - [6.2 Autocompletamento durante la digitazione](#6.2)
- [7. Espressione: dinamiche, slide, pedale e automazioni](#7)
  - [7.1 Dinamiche classiche e rampe (crescendo/diminuendo)](#7.1)
  - [7.2 Slide (pitch bend / portamento)](#7.2)
  - [7.3 Pedale del sustain (SON / SOFF)](#7.3)
  - [7.4 Automazioni (volume, espressione, pan... che cambiano nel tempo)](#7.4)
- [8. Tempo, metrica e tonalità](#8)
  - [8.1 Cambi di tempo (accelerando/rallentando)](#8.1)
  - [8.2 Cambi di tempo e metrica per battuta](#8.2)
  - [8.3 Tonalità del brano](#8.3)
  - [8.4 Micro-tempo, accordatura, molte tracce, MTXT](#8.4)
- [9. Forma del brano: ritornelli, segni, levare](#9)
  - [9.1 Ritornelli, segni e indicazioni](#9.1)
  - [9.2 Accordi, abbellimenti, D.C./D.S., strofe e titolo (ST 2.7)](#9.2)
  - [9.3 Ancore di battuta (`bar=`)](#9.3)
  - [9.4 `reset:`, levare e versione del file (ST 2.6)](#9.4)
- [10. Pattern (%Nome)](#10)
  - [10.1 Ascoltare un pattern](#10.1)
  - [10.2 Riorganizzare la song con i pattern](#10.2)
  - [10.3 Menu contestuale su una selezione (tasto destro)](#10.3)
  - [10.4 Rinominare un pattern](#10.4)
  - [10.5 Trasformare i pattern](#10.5)
- [11. Libreria MIDI (&"Nome")](#11)
  - [11.1 Cartella dei brani (songs/)](#11.1)
- [12. Percussioni](#12)
- [13. La specifica e la libreria ST-language](#13)

**Parte 3 — Organizzare il brano**

- [14. Tracce e strumenti](#14)
  - [14.1 Caricamento automatico degli strumenti personalizzati](#14.1)
- [15. Struttura brano (vista a box)](#15)
- [16. Genera batteria/basso (senza IA)](#16)
  - [16.1 Stili personali: imparare dai tuoi brani](#16.1)
  - [16.2 Melodie a frasi](#16.2)

**Parte 4 — Il suono**

- [17. SoundFont](#17)
  - [17.1 Scegliere il SoundFont (es. FluidR3_GM.sf2)](#17.1)
  - [17.2 SoundFont diversi per singolo strumento](#17.2)
- [18. Mixer](#18)
  - [18.1 Volume: 0-200%, scala direttamente la velocity delle note](#18.1)
  - [18.2 Volume master](#18.2)
  - [18.3 Riverbero e chorus (FX)](#18.3)
- [19. Catena di effetti e pannello Effetti](#19)
  - [19.1 Dinamica e tono](#19.1)
  - [19.2 Amplificatore e distorsione](#19.2)
  - [19.3 Profili NAM](#19.3)
  - [19.4 Spazio: delay e riverbero](#19.4)
  - [19.5 Il pannello Effetti](#19.5)
  - [19.6 Da sapere](#19.6)
- [20. Effetti sul master (mastering)](#20)
- [21. Plugin esterni (VST3, AU e LV2)](#21)
- [22. Re-amping: un simulatore esterno](#22)

**Parte 5 — Suonare, registrare, importare ed esportare**

- [23. Suona con la tastiera (tastiera del computer o tastiera MIDI)](#23)
- [24. Tracce audio (voce, chitarra, tastiera registrate)](#24)
- [25. Importazione audio (voce/microfono/file)](#25)
- [26. Import/Export MIDI](#26)
- [27. Partiture: MusicXML, ABC e stampa](#27)
  - [27.1 Esportare la partitura (MusicXML)](#27.1)
  - [27.2 Vedere e stampare la partitura (Vista → Partitura)](#27.2)
  - [27.3 Importare una partitura (MusicXML)](#27.3)
  - [27.4 Notazione ABC (importare ed esportare)](#27.4)

**Parte 6 — Riferimento**

- [28. Informazioni su SoundText](#28)
  - [28.1 File di log](#28.1)
- [29. Tecnologie, ringraziamenti e licenze](#29)
  - [29.1 Le tecnologie usate](#29.1)
  - [29.2 Ringraziamenti](#29.2)
  - [29.3 Licenze e limiti alla distribuzione](#29.3)
- [30. Installazione su Linux](#30)
- [31. Installazione su Windows](#31)
- [32. Installazione su macOS](#32)
- [33. Uso con lo screen reader](#33)

---

# Parte 1 — Primi passi

## 1. Concetti di base

Il programma separa tre livelli: **intenzione astratta** (note e accordi
scritti in SoundText Language), **voicing concreto** (il SoundText Engine,
dipendente dallo strumento) e **playback** (motore MIDI). Ogni traccia è
associata a uno strumento e contiene una sequenza di *token* separati da
spazi, conformi alla ST-Syntax.

### 1.1 La finestra

- **Barra dei comandi**, da sinistra: il **trasporto** (torna all'inizio,
  Play/Pausa, Stop, **●** Registra nella traccia audio selezionata, loop
  A-B, metronomo, velocità d'ascolto), il **display del tempo** (tempo
  trascorso e durata, e sotto la battuta e il movimento: un clic scambia
  quale dei due è in grande), il blocco **Brano** (tempo, metrica, levare,
  tonalità) e la scelta della vista **Struttura / Testo**. Passando il
  mouse su un pulsante compare a cosa serve e la sua scorciatoia. Se la
  finestra è troppo stretta, il blocco Brano scende nella riga in fondo.
- **In fondo**, sotto le due viste: la riga del **Master**, larga quanto
  la colonna delle tracce, con il volume del mix, **FX** (gli effetti sul
  master) e il **livello del mix**, in due barre (sopra il canale sinistro,
  sotto il destro), con la spia rossa **CLIP** di
  saturazione (resta accesa finché non la si clicca); accanto la **barra
  di avanzamento**: un clic salta in quel punto.
- **Vista Struttura brano** (15): le tracce a box, con il mixer nelle
  testate delle righe (18); oppure **vista Testo**: le stesse testate in
  colonna a sinistra e la notazione della traccia selezionata, con i
  numeri di riga e, sotto, la riga della sintassi (un clic sugli avvisi
  delle battute porta al primo). Se la traccia è fatta di box, una banda
  in alto lo dice: il testo si modifica aprendo un box nella vista
  Struttura.
- **Brano vuoto**: al centro ci sono tre inviti: **Un brano in 60 secondi**,
  **Aggiungi una traccia** e **Apri un brano**.

**Le finestre** seguono tutte le stesse regole. In cima una frase dice a che
cosa servono; il pulsante blu conferma, e il suo nome dice che cosa succede
(anche nelle domande: «Elimina la traccia», non «Sì»). Le scelte di tutti i
giorni sono in vista, le altre in **Altre regolazioni**, che anche da chiusa
dice quante ne hai cambiate. Il pulsante di ascolto è uno solo: mentre suona
diventa **Ferma**. Le note si vedono disegnate, e **Modifica come testo**
apre la notazione. Una cosa andata bene si legge nella barra di stato, senza
una finestra da chiudere.

### 1.2 Il primo brano

Quattro battute, per vedere come funziona:

1. **Progetto → Nuovo** (Ctrl+N).
2. **Traccia → Aggiungi → Traccia...** (Ctrl+T): chiamala "Accordi" e
   scegli un pianoforte. Passa alla vista **Testo** (pulsante nella barra
   dei comandi) e scrivi:

   ```
   4: 4C | 4Am | 4F | 4G |
   ```

   Le lettere maiuscole sono accordi; `4:` fissa la durata di base a un
   quarto e `4C` dura quattro quarti, cioè tutta la battuta.
3. Aggiungi un'altra traccia, "Melodia", con lo stesso strumento, e
   scrivi:

   ```
   8: e g c*5 g e g c*5 g | a c*5 e*5 c*5 a c*5 e*5 c*5 | f a c*5 a f a c*5 a | g b d*5 b 4g |
   ```

   Le minuscole sono note; `8:` fa durare ogni nota un ottavo, `*5`
   sceglie l'ottava e `|` controlla che la battuta sia completa.
4. **F5** per ascoltare (nella vista Struttura anche Spazio); di nuovo per
   la pausa.
5. **Progetto → Salva** (Ctrl+S): il brano diventa un file `.st` di
   testo.

Per un brano già completo, senza scrivere niente: **Progetto → Nuovo brano in 60 secondi...**. Scegli un genere (57),
un'atmosfera e una durata, e se vuoi la **Formazione** (vedi sotto); **Componi e ascolta** scrive un brano intero, in sezioni (box) con accordi, basso, batteria,
accompagnamento e melodia. Premendolo di nuovo esce un brano nuovo con le stesse scelte; **Riascolta** suona ancora quello di prima.
**Cerca un genere** accorcia l'elenco, **Sorprendimi** sceglie a caso; con **Dettagli ▸** scegli anche
tonalità, tempo, forma, organico e un giro di accordi tuo. Mentre suona, la barra accanto ai pulsanti dice a che punto
è l'ascolto: tempo, sezione e battuta; trascinandola si riparte da lì. Con **Crea il brano** diventa il progetto, da modificare
come ogni altro (le sezioni si vedono nella vista Struttura). Lo stesso brano, con lo stesso seme, esce anche su
SoundText Mobile.

Il **seme** scritto in cima al testo può essere seguito da cinque numeri, per esempio `12345-2-0-3-1-4`: sono le varianti di
**forma** (l'ordine delle sezioni), **accompagnamento e basso**, **batteria**, **strumenti e giri di accordi**, **tema** (un'altra melodia sullo stesso brano). 0 vuol dire quella
che sceglie il seme: un seme da solo dà il brano di sempre. I brani nuovi prendono cinque numeri a caso; un codice di quattro numeri, come quelli delle versioni prima, ha il tema di sempre. Per rifare un brano
scrivi il suo codice in **Dettagli**, con lo stesso genere, atmosfera e durata; con **Riprendi dal brano** ci torna quello appena composto, e cambiando un numero solo
cambi, per esempio, la sola batteria o la sola melodia. Quante varianti ci sono dipende dal genere, e nei brani più corti la forma può non cambiare.

Cinque generi prendono a modello musica ormai di tutti (forme, giri, ritmi e modo di condurre la melodia; i temi sono sempre
nuovi): **Jazz modale** (pochi accordi tenuti a lungo, scala dorica o lidia), **Blues acustico** (l'armonica che canta con le
note tirate, la chitarra che risponde, il piede sulle assi, in 12 o 8 battute), **Folk rurale** (gli stessi giri, più cantabili, con la chitarra a dita), **Folk d'autore** (strofe e ritornello sull'arpeggio della chitarra) e **Sinfonica classica** (due temi in
tonalità diverse, sviluppo, ripresa e coda). Nell'**Orchestrale** le ultime cinque varianti di strumenti e accordi sono scene da
cinema muto: inseguimento, mistero, tempesta, amore, trionfo.

Altri sei generi seguono la stessa regola: **Quartetto d'archi** (quattro voci che si passano il tema), **Concerto barocco** (il
ritornello dell'orchestra e gli episodi del solista), **Notturno** (la mano sinistra larga, la destra che canta e fiorisce), **Reel irlandese**
(due parti di otto battute ripetute, poi un secondo reel), **Tango** (marcato, sincope, trio in maggiore e due colpi finali) e **Canzone
napoletana** (strofa in minore, ritornello in maggiore, mandolino). In bossa nova, samba, polka, valzer, mazurka, tarantella, marcia,
minuetto, balcanico e country il quinto numero del codice arriva a 36: dal 10 in su i temi sono composti con le proporzioni (ritmi, passi,
ritorni) contate su musica libera. Di quella musica SoundText non contiene melodie.

Gli ultimi sei generi: **Ragtime** (il pianoforte da solo: la sinistra marcia, la destra sincopa, il trio passa alla quarta), **Klezmer**
(clarinetto, fisarmonica in levare, il modo con la seconda abbassata, tre colpi finali), **Gospel** (il solista, il coro che risponde, le
mani, l'ultimo ritornello un semitono sopra), **Flamenco** (dodici tempi su quattro battute di 3/4, cadenza andalusa, falseta di chitarra),
**Rumba gitana** (il ventaglio della chitarra e le mani in 4/4) e **Salsa** (clave, montuno, coro e mambo degli ottoni). Anche qui il quinto
numero arriva a 36. Per ragtime, klezmer e gospel le proporzioni sono contate su musica libera. Anche gli accompagnamenti seguono quelli antichi: il basso cammina più spesso
per gradi e gli accordi possono cambiare a metà battuta. Quartetto, concerto e notturno hanno per questo due
accompagnamenti e un gruppo di giri in più, gli ultimi numeri del secondo e del quarto posto del codice.
Nella batteria (il terzo numero) le ultime varianti di pop, rock, funk, soul, hip hop, jazz, swing, disco, reggae, country, punk, samba,
grunge, fusion e rock psichedelico sono frasi che cambiano battuta dopo battuta, con i colpi leggeri di rullante, contate su batteristi veri.
Pianoforte solo e ballata hanno due accompagnamenti e un gruppo di giri in più, contati sui pezzi per pianoforte e sui canti dell'Ottocento:
il basso va alla nota dell'accordo più vicina e le altre voci si spostano il meno possibile.
Lo stesso vale per valzer, polka, mazurka, marcia, minuetto e country, con due accompagnamenti in più contati sui balli e sulle canzoni
tradizionali; valzer, marcia, minuetto e country hanno anche un gruppo di giri in più.
Balcanico e tarantella hanno due accompagnamenti e due gruppi di giri in più, contati sulle danze antiche con gli accordi scritti: nel
balcanico tornano il VII grado e il V minore, nella tarantella il basso batte i due tempi e gli accordi rispondono.

Tango, canzone napoletana, flamenco, rumba gitana e salsa compongono ogni tema con le figure del loro stile, e i numeri del codice scelgono
solo modi di suonare del genere: nel **tango** il marcato, la sincope, il tre-tre-due o l'habanera, con il basso che scivola dentro il battere;
nella **canzone napoletana** il mandolino in tremolo o la voce di violino e clarinetto sopra la chitarra; nel **flamenco** il compás di
dodici tempi con gli accenti su 1, 4, 7, 9 e 11 e i colpi a ventaglio; nella **rumba** la mano destra che non si ferma mai; nella **salsa**
il montuno del pianoforte e il basso che anticipa l'accordo.

**Formazione...** apre l'elenco di tutti gli strumenti disponibili (la batteria, i 128 General MIDI per famiglia e quelli di
Gestione strumenti), ognuno con una casella: spunti quelli che devono suonare e confermi con **Conferma formazione**. Ogni
strumento suona la parte del suo ruolo (accordi, basso, melodia, tappeto di archi o cori, fiati d'insieme, batteria): «solo
chitarra» scrive gli accordi per la chitarra, «chitarra, basso e batteria» tre tracce, «sax, piano, basso e batteria» quattro
con la melodia al sax, «solo basso» la linea di basso. Le parti che nessuno suona spariscono (senza uno strumento melodico non
c'è la melodia). Ci sono al massimo due strumenti per accordi più un tappeto, un basso, una batteria e due melodici; gli altri
restano fuori e la finestra lo dice. Senza nessuna spunta vale l'organico della ricetta (negli «Dettagli»).

I dettagli aggiungono anche: **Testo compatto** (il testo si scrive in battute, con un pattern per ogni battuta che si ripete: il suono resta identico), **Umano** (da 0, tutte le note sulla griglia, a 100, il micro-tempo dello stile: il rullante un po' indietro nel funk, la cassa avanti nel punk; si scrive nel testo come `shift=N`) e **Energia del brano** (sale, sale e poi cala, cala: sostituisce l'intensità ricavata dal nome della sezione). Ogni genere ha i suoi strumenti, le sue scale (pentatonica nel country, blues nel blues e nel rock, minore armonica nel balcanico), i suoi effetti di partenza sul master e, in pop, ballata, soul e disco, uno strato di archi nei ritornelli; con più ritornelli l'ultimo riprende il tema un'ottava sopra, tramite un pattern.

Per continuare: la grammatica completa è nel capitolo 4, la vista a
box nel capitolo 15; gli esempi pronti si aprono da **Progetto → Apri
esempio...**.

### 1.3 Terminologia

- **SoundText Language**: il linguaggio testuale con cui si scrive la
  partitura (note, accordi, percussioni, pattern, comandi di stato...).
- **ST-Syntax**: la grammatica formale del SoundText Language — le regole
  sintattiche descritte nella sezione 4.
- **SoundText Engine**: il motore che risolve un accordo astratto (es.
  `Cmaj7`) in note MIDI concrete, in base allo strumento della traccia
  (spesso chiamato anche "motore di voicing" in questa guida).
- **.st**: estensione dei file progetto.

### 1.4 Cerca un comando (Ctrl+K) e scorciatoie

**Cerca un comando**: **Ctrl+K**, oppure la casella "Cerca un comando…" in
alto a destra nella barra dei menu (anche **Aiuto → Cerca un comando...**).
Si scrive cosa si vuole fare ("esporta", "registra", "genera basso",
"metronomo", "tonalita"...), si sceglie con le frecce e si preme Invio. Si
trovano tutte le voci dei menu, comprese quelle di "+ Aggiungi traccia";
accanto a ognuna ci sono il menu in cui si trova e la sua scorciatoia.
Maiuscole e accenti non contano.

**Scorciatoie nella vista Struttura brano** (con il mouse o il fuoco sul
canvas; nell'editor di testo questi tasti servono a scrivere). Un
promemoria è in **? Come si usa**, in alto a sinistra nella vista.

| Tasto | Azione |
|---|---|
| Spazio | Play / Pausa del brano (ovunque: F5) |
| Shift+Spazio | ascolta solo il box selezionato |
| R | registra nella traccia audio selezionata (ovunque: Ctrl+R) |
| Canc | elimina il box selezionato |
| Ctrl+D | duplica il box selezionato |
| S | divide la clip audio selezionata nel punto della testina |
| Ctrl+rotellina | zoom orizzontale (resta fermo il punto sotto il mouse) |
| Ctrl+Maiusc+rotellina | altezza delle righe (anche Vista → Altezza delle tracce) |
| Ctrl+= / Ctrl+- / Ctrl+0 | ingrandisci / riduci / zoom normale (anche da menu Vista) |
| Ctrl+Z / Ctrl+Y | annulla / ripeti |

Le voci corrispondenti stanno anche nei menu **Modifica** (elimina,
duplica, dividi), **Vista** (zoom) e **Playback**.

### 1.5 Evidenziazione sintattica e scorciatoie

L'editor colora automaticamente ogni token secondo il suo tipo: note
(azzurro), accordi (ambra), percussioni (viola), comandi di stato `N:`/`N@`
(verde), riferimenti `%pattern` e `&"midi"` (corallo), blocchi `[...]`
(giallo), pause (grigio). I commenti `//` sono in grigio corsivo, i controlli di
battuta `|` in grigio (in rosso sottolineato se non cadono su una stanghetta,
vedi 4.3); i blocchi di voci `{ ; }` in turchese, il testo cantato in rosa
corsivo, e dentro gruppi e voci ogni token ha il suo colore. I colori riflettono esattamente come il motore
interpreta il testo, quindi sono anche un aiuto per individuare errori a
colpo d'occhio.

Le testate delle tracce hanno inoltre un bordo colorato per famiglia
strumentale (chitarre, bassi, ottoni...), utile per orientarsi rapidamente
con molte tracce.

Scorciatoie da tastiera principali: `Ctrl+N` nuovo progetto, `Ctrl+O` apri,
`Ctrl+S` salva, `Ctrl+Shift+S` salva con nome, `Ctrl+T` aggiungi traccia,
`Ctrl+E` modifica traccia, `Ctrl+Z`/`Ctrl+Y` annulla/ripeti, `F5` play/pausa, `F6` stop,
`Ctrl+[`/`Ctrl+]` inizio/fine loop, `Ctrl+L` loop on/off, `F1` questa guida.

### 1.6 Annulla/Ripeti

**Modifica → Annulla** (`Ctrl+Z`) e **Ripeti** (`Ctrl+Y` o
`Ctrl+Shift+Z`) valgono per **ogni modifica al progetto**, da qualunque
parte arrivi: testo scritto nell'editor, tracce aggiunte, rimosse o
rinominate, mixer (volume, pan, mute, solo, master), tempo, metrica e
tonalità, batteria/basso generati, import MIDI/audio o dalla tastiera in
una traccia, pattern, congelamento degli accordi, riorganizzazione, box
della vista Struttura brano. Annullando si torna anche a vedere la traccia
su cui si stava lavorando.

La digitazione continua nella stessa traccia, o il trascinamento di uno
slider, diventa un unico passo: basta una pausa di un secondo e mezzo per
iniziarne uno nuovo. La cronologia si azzera aprendo o creando un
progetto. Nei dialoghi (modifica di un box, pattern...) il testo ha invece
il proprio Annulla, indipendente.

### 1.7 Salvataggio automatico e recupero

Mentre il progetto ha **modifiche non salvate**, SoundText ne scrive una
**copia di recupero** ogni minuto (solo se nel frattempo è cambiato
qualcosa), nella cartella `recupero/` della configurazione. Il file del
progetto non viene toccato: salvare resta una tua scelta.

- Salvando, aprendo o creando un altro progetto, o chiudendo SoundText
  normalmente (anche scegliendo **Scarta**), la copia viene tolta.
- Se SoundText si chiude male (crash, blocco, computer spento), al
  prossimo avvio chiede se **recuperare** il progetto, indicando l'ora
  della copia e il file originale. **Recupera** lo riapre come progetto
  modificato: **Salva** (`Ctrl+S`) lo scrive sul file originale, oppure
  scegli **Salva con nome**. **Elimina la copia** la cancella, **Decidi
  dopo** la lascia per il prossimo avvio.
- Più finestre di SoundText aperte insieme hanno ciascuna la propria
  copia: una finestra ancora aperta non viene mai proposta per il
  recupero.

Anche il salvataggio normale è "tutto o niente": SoundText scrive prima
un file temporaneo e lo mette al posto del progetto solo alla fine, così
un'interruzione a metà (disco pieno, corrente che manca) non lascia un
file `.st` troncato.

**Registrazioni.** Mentre registri in una traccia audio, SoundText copia la
ripresa su disco ogni secondo. Se si blocca, o si spegne il computer, prima di
**Tieni la ripresa**, al prossimo avvio propone di recuperarla: **Recupera** la
rimette nella sua traccia, al punto da cui registravi. Si perde al massimo
l'ultimo secondo o poco più. Una registrazione in loop o in punch-in torna come
una clip sola, intera. Se tieni o scarti la ripresa, la copia si toglie da sola.

### 1.8 Lingua dell'interfaccia

SoundText parla **italiano, inglese, francese e spagnolo**. La lingua si
sceglie in **Opzioni → Lingua** e vale dal prossimo avvio: SoundText
chiede se riavviarsi subito (se ci sono modifiche non salvate, prima
chiede di salvarle). La prima volta si usa la lingua del sistema, se è
una delle quattro, altrimenti l'inglese.

Nella lingua scelta sono menu, finestre, messaggi e questa guida. **Non
cambiano** invece la notazione (`c*4`, `Am7`, `kick`...) e le parole del
file `.st` (`Tempo:`, `Traccia`, `Effetti`...), che sono il formato dei
progetti: un brano scritto con l'interfaccia in italiano si apre uguale
con l'interfaccia in inglese, e viceversa.

## 2. Salvataggio progetto

Il progetto si salva in formato testuale nativo `.st` (leggibile e
modificabile anche a mano), che include tempo, metrica, pattern, tracce e
le definizioni degli eventuali strumenti personalizzati usati (vedi 14.1),
così che il file sia autosufficiente e portabile tra installazioni diverse.
La libreria MIDI (`midi/`) resta invece condivisa a livello di installazione
e non viaggia dentro al file `.st`.

Il titolo della finestra mostra sempre il nome del file attualmente aperto
("SoundText — nomefile.st"), anche dopo un'importazione MIDI
("SoundText — nomefile.mid"), per sapere sempre a colpo d'occhio su
quale progetto si sta lavorando.

## 3. Riproduzione

Il tasto Play esporta un MIDI temporaneo. Se `fluidsynth` e un SoundFont sono
disponibili, la sintesi avviene **offline** (rendering in un file WAV
temporaneo, poi riprodotto con il miglior player audio trovato — su Linux
`pw-play`, `paplay`, `aplay`, `ffplay` o `mpv`; su macOS `afplay` (incluso
nel sistema) o, se installati, `ffplay`/`mpv`; su Windows `ffplay`/`mpv` se
installati, altrimenti il modulo `winsound` della libreria standard di
Python, sempre disponibile) invece che in tempo reale: questo evita i
crepitii/dropout dovuti a underrun del driver audio, tipici della sintesi
MIDI realtime su PulseAudio/PipeWire, e da un risultato più pulito. Se c'è
la libreria FluidSynth (SoundText la usa direttamente), questo
rendering offline usa un'unica istanza di fluidsynth **persistente** per
tutta la sessione, con il SoundFont caricato in memoria una sola volta
invece che ad ogni Play: latenza di avvio molto più bassa (il costo di
caricamento del SoundFont, anche centinaia di ms per un GM da decine di MB,
si paga solo la prima volta), a parità di strategia anti-crepitio (il
rendering resta offline, non tocca l'output audio in tempo reale). Se il
rendering offline non riesce (con o senza la libreria), o non c'è un
player WAV disponibile, si ripiega sul binario CLI `fluidsynth` e poi sulla
riproduzione fluidsynth in tempo reale; se fluidsynth non è disponibile
del tutto, su `timidity` o `wildmidi`; in mancanza di tutto, sul player
MIDI predefinito del sistema (`xdg-open` su Linux, `open` su macOS,
apertura diretta col programma associato su Windows).

Con la libreria FluidSynth **e** `sounddevice` (in requirements.txt)
installati il brano renderizzato viene riprodotto direttamente dal
programma invece che da un player esterno, e il rendering viene
**memorizzato**: solo il primo Play (o il primo dopo una modifica che
cambia il suono, come note, mixer o umanizzazione) deve attendere la
sintesi, mentre pausa/ripresa e salti ripartono all'istante. La posizione
mostrata da barra, evidenziazione, testina e metronomo è quella letta dal
dispositivo audio, quindi resta allineata a ciò che si sente.

### Saltare a un punto e ripetere una sezione (loop A-B)

- **Salto**: clicca sulla barra di avanzamento in fondo alla finestra,
  oppure sul righello delle battute (o su una sezione) nella vista
  Struttura brano. Se il brano sta
  suonando riparte da lì; se è fermo o in pausa, il prossimo Play
  partirà da quel punto.
- **Loop A-B** (menu **Riproduzione → Loop**): **Loop: inizio (A) qui** (`Ctrl+[`) e
  **Loop: fine (B) qui** (`Ctrl+]`) fissano i due estremi sul beat in
  riproduzione (o sul punto di pausa/salto), arrotondato al beat intero.
  Impostare B attiva il loop; **Ripeti la sezione A-B** (`Ctrl+L`) lo
  accende e spegne senza perdere A e B, **Cancella loop** li azzera. La
  sezione appare come una fascia colorata sul righello della Struttura
  brano. Si può attivare, spostare o togliere il loop anche mentre il
  brano suona, senza interruzioni.
- **Velocità d'ascolto** (menu a tendina in barra, 100%-50%, o Riproduzione → Velocità d'ascolto): rallenta il
  brano senza cambiarne l'intonazione, per esercitarsi su un passaggio
  (anche in loop); il metronomo segue. La prima volta a una velocità nuova
  il brano si prepara per qualche secondo. Non cambia né il brano né
  l'esportazione.
- Il loop richiede la riproduzione diretta descritta sopra
  (libreria FluidSynth + `sounddevice`): con i player di ripiego il brano non
  viene ripetuto, e un messaggio in barra di stato lo segnala.

### 3.1 Barra di avanzamento ed evidenziazione del token in esecuzione

Durante la riproduzione, il display del tempo nella barra dei comandi
mostra il tempo trascorso e la durata totale del brano (es. "00:42 /
01:30") e la posizione (battuta e movimento); la barra di avanzamento in
fondo alla finestra avanza con il brano. Nella
traccia visualizzata nell'editor, il token attualmente in esecuzione (nota,
pausa, accordo, blocco, o l'intero riferimento se è un `%pattern`/`&"midi"`)
viene evidenziato con i colori invertiti rispetto al tema (sfondo chiaro,
testo scuro), per seguire visivamente l'esecuzione riga per riga. L'editor
scorre automaticamente quando necessario per tenere sempre visibile il
token evidenziato (nessuno scroll manuale richiesto durante l'ascolto), ma
solo quando esce dalla porzione visibile: non scorre continuamente nota
per nota, e non sposta il cursore di modifica dell'utente. Cambiando
traccia durante la riproduzione, l'evidenziazione si sposta sulla nuova
traccia selezionata, sempre sincronizzata con lo stesso tempo trascorso.

### 3.2 Modifiche al mixer durante la riproduzione

Mute, Solo, Volume e Pan possono essere modificati anche a brano in corso:
il programma riavvia automaticamente la riproduzione dalla posizione in cui
si trovava (non da capo), applicando subito le nuove impostazioni. È
percepibile una breve interruzione al momento del riavvio (il brano va
risintetizzato con le nuove impostazioni), ma non è necessario fermare
manualmente e far ripartire la riproduzione per sentire l'effetto di una
modifica al mixer.

**Se il suono non ti soddisfa nonostante un buon SoundFont**, tieni presente che:
- **Suoni → SoundFont → Mostra SoundFont in uso** indica esattamente quale motore e
  quale file `.sf2` verranno usati: se non mostra "fluidsynth persistente
  (libreria) + ...sf2" o "fluidsynth (CLI) + ...sf2", il programma sta
  silenziosamente ricorrendo a un fallback di qualità inferiore (spesso
  perché `fluidsynth` non è installato, o nessun `.sf2` è stato trovato)
  — installa `fluidsynth` e verifica il SoundFont da lì.
- Anche con un buon SoundFont, il **suono General MIDI ha un limite di
  realismo**: è pensato per una riproduzione fedele e riconoscibile della
  partitura. Per un suono più vero usa gli **strumenti campionati SFZ** e i
  **plugin** (capitolo 21), che si scaricano da **Suoni → Scarica e
  installa...**, e per chitarra e basso gli amplificatori e i profili NAM
  (capitolo 19).

### 3.3 Metronomo

Il pulsante **Metronomo** (icona a piramide) nella barra dei comandi fa sentire un click a tempo durante la
riproduzione dell'ensemble, sincronizzato con gli eventuali cambi di
tempo/metrica del progetto (stessa mappa usata da barra di avanzamento e
campi Tempo/Metrica, vedi 8.2); lo stesso controllo, con click a
tempo/metrica costante, è disponibile anche nel dialogo di importazione
audio e nel dialogo "Suona con la tastiera" (sezioni 25 e 23), utile
per registrare/suonare a tempo.

Suono e volume del click si scelgono in **Opzioni → Metronomo**: tre
preset di suono (Click, Beep, Legno, Blocco di legno, Claves, Campanaccio, Triangolo, Hi-hat) e uno slider di volume (0-100%),
applicati immediatamente (anche a click già in corso) e provabili sul
posto con **▶ Prova**, senza bisogno di un Ok/Annulla separato. I
file audio del click sono sintetizzati e salvati in cache alla prima
esecuzione (nessuna dipendenza aggiuntiva), così da generarli una sola
volta per macchina.

Metronomo, Umanizza, Volume di sintesi, Import MIDI e Cache su disco sono
le schede di una finestra sola, **Preferenze**: ogni voce di menu apre la sua.

### 3.4 Umanizza

La voce **Riproduzione → Umanizza** (spuntabile) aggiunge una
piccola variazione casuale a timing e velocity delle note in riproduzione,
per un suono meno meccanico di una griglia perfettamente quantizzata. La
batteria riceve solo la variazione di velocity (uno spostamento di timing
su un pattern percussivo tende a suonare "impreciso" piuttosto che
"umano"); tutti gli altri strumenti ricevono entrambe. **Attivabile/
disattivabile anche a riproduzione in corso**: come un cambio di
Volume/Pan, la riproduzione si riavvia automaticamente dalla posizione
corrente con la nuova impostazione applicata.

L'intensità si regola in **Opzioni → Umanizza** con uno slider (0-100%,
predefinito 50%), applicato immediatamente (riavvia la riproduzione in
corso, se Umanizza è attivo). La variazione **non usa un seed fisso**:
due riproduzioni consecutive con le stesse impostazioni non suoneranno mai
identiche, proprio come due esecuzioni dal vivo dello stesso musicista.
Riguarda solo la riproduzione/l'export MIDI (il rendering finale in tick
assoluti): il testo della traccia e la timeline "di griglia" nell'editor
restano quelli scritti, invariati.

### 3.5 Uscita audio su JACK

Su Linux SoundText può uscire su **JACK** invece che dal dispositivo del
sistema: **Suoni → Uscita audio → JACK**. SoundText diventa allora un
client JACK di nome **SoundText**, con le porte `out_1` e `out_2`,
collegate da sole alle prime due uscite della scheda; da lì le colleghi
dove vuoi con qjackctl, Carla, Ardour o il grafo di PipeWire (per esempio
per registrare l'uscita di SoundText in una DAW). Vale dalla riproduzione
successiva.

- **Che cosa passa da JACK**: la riproduzione del brano (con loop A-B,
  barra di avanzamento e metronomo agganciati all'orologio di JACK), il
  click del metronomo (client `SoundText-click`), la tastiera dal vivo
  (client `SoundText-keys`) e l'ascolto dal vivo degli strumenti plugin
  (client `SoundText-live`).
- **Che cosa non passa da JACK**: la registrazione delle tracce audio, che
  usa ancora i dispositivi di ingresso del sistema, e il trasporto di JACK
  (Play di un altro programma non fa partire SoundText).
- **Frequenza di campionamento**: la decide il server JACK. Se è diversa
  da quella del brano, SoundText ricampiona da solo.
- **Serve un server JACK in funzione**: `jackd`, oppure PipeWire con
  `pipewire-jack`, che sulle distribuzioni recenti c'è già. Se nessun
  server risponde, SoundText lo dice e continua a usare il dispositivo del
  sistema. **Dispositivo del sistema** è la scelta predefinita.
- **Che cosa serve nel computer**: la libreria Python `JACK-Client`
  (nell'AppImage e nel pacchetto portable c'è già; con `install.sh` si
  installa con le altre) e la `libjack` del sistema. Se mancano, il menu
  **Uscita audio** non compare.

---

# Parte 2 — Scrivere la musica

## 4. ST-Syntax (grammatica del SoundText Language)

| Costrutto | Significato | Esempio |
| --- | --- | --- |
| lettera minuscola a-g | nota melodica | `c` |
| lettera minuscola + `#` (diesis) o `b`/`♭` (bemolle) | nota alterata | `c#`, `eb`, `e♭` |
| `*n` dopo una nota o un accordo | ottava | `c*4`, `Cmaj7*3` |
| `/Nota` dopo un accordo | basso alternativo ("accordo slash") | `C/E` (Do col basso Mi) |
| lettera MAIUSCOLA + suffisso | accordo astratto | `Cmaj7`, `Am`, `G7` |
| `.stile` dopo un accordo | forza un voicing specifico (vedi 5.1) | `Cmaj7.drop2`, `C.power` |
| parola minuscola (36 identificatori percussivi, vedi sezione 12) | evento percussivo | `kick` |
| numero iniziale | moltiplicatore di durata | `2c`, `4Cmaj7` |
| `r` / `Nr` | pausa (1 o N unità di griglia) | `r`, `3r` |
| `[...]` | eventi/note simultanee | `[c*4 e*4 g*4]`, `[kick hihat]` |
| `N:` | cambia la griglia ritmica corrente | `16:` (sedicesimi) |
| `NT:` / `NQ:` / `NS:` | tuplet: terzine / quintine / settimine (vedi 4.5) | `8T:`, `16Q:`, `8S:` |
| `N@` | cambia la velocity corrente (1-127) | `100@` |
| `%Nome` | richiama un pattern | `%Rock1` |
| `&"Nome"` | richiama un file MIDI dalla libreria | `&"Intro"` |
| `N(...)` | gruppo di ripetizione: ripete N volte la sequenza racchiusa | `4(c d e f)` |
| `!` in fondo a nota o accordo | staccato (dimezza la durata udibile) | `c!`, `Cmaj7!` |
| `x` in fondo a nota o accordo | mute/stop (nota molto breve, "stoppata") | `cx`, `Cmaj7x` |
| `_` in fondo a nota o accordo | legato (nota leggermente prolungata) | `c_`, `Cmaj7_` |
| `nota>nota[>nota...]` | slide/portamento (pitch bend continuo tra due o più note) | `c*4>d*4`, `c*4>d*4>c*4` |
| `SON` / `SOFF` | pedale sustain: attiva/disattiva per tutto ciò che segue | `SON c*4 SOFF` |
| `tempo=N` | imposta il tempo (BPM) a partire da questo punto | `tempo=120` |
| `>>` dopo `tempo=N` | accelerando fino al prossimo `tempo=N` | `tempo=100 >> c*4 tempo=140` |
| `<<` dopo `tempo=N` | rallentando fino al prossimo `tempo=N` | `tempo=140 << c*4 tempo=80` |
| `pppp@`...`ffff@` | dinamiche classiche, equivalenti a una velocity fissa | `mf@` = `75@` |
| `>>` dopo `N@`/dinamica | crescendo fino al prossimo valore di velocity | `p@ >> c*4 ff@` |
| `<<` dopo `N@`/dinamica | diminuendo fino al prossimo valore di velocity | `110@ << c*4 30@` |
| **\|** | controllo di battuta: qui finisce una battuta (non suona, avvisa se non torna, vedi 4.3) | `c d e f` **\|** `g a b c` **\|** |
| `//` | commento fino a fine riga (ignorato) | `c d e f // strofa` |
| `'N` dopo un token | valore di nota esplicito, senza cambiare griglia (vedi 4.2) | `c'8.` (croma puntata), `[c e g]'2`, `r'4`, `e'8T` |
| `{ ... ; ... }` | voci che partono insieme nella stessa traccia (vedi 4.8) | `{ c*5 d*5 e*5 f*5 ; 4c*4 }` |
| `"..."` | testo cantato: una sillaba per nota, sulle note che precedono (vedi 4.9) | `c d e 2f "Ma- ri- a, sei"` |
| `vol=N` `expr=N` `pan=N` `mod=N` `rev=N` `cho=N` | automazioni: volume, espressione, pan (-1..1), modulazione, mandate di riverbero e chorus (vedi 7.4) | `vol=80`, `pan=-0.5` |
| `>>` dopo un'automazione | rampa continua fino al prossimo valore dello stesso nome; `>>exp`, `>>log`, `>>s` scelgono la curva | `vol=0 >>exp 4c vol=100` |
| `<` / `>` in fondo a una nota | crescendo / diminuendo durante la nota tenuta (forcella) | `2c<`, `c'2>` |
| `~` in fondo a una nota | legatura di valore: la nota continua nella successiva uguale, anche oltre la stanghetta (vedi 4.6) | `2c~ \| 2c` |
| `(` ... `)` in fondo alle note | legatura di portamento: le note in mezzo suonano legate (vedi 4.6) | `c( d e f)` |
| `swing=N` / `swing16=N` | swing delle crome / delle semicrome (50 = diritto, 66 = terzinato) | `swing=62 8: c d e f` |
| `bar=N` | ancora di battuta: porta il cursore all'inizio della battuta N, con i silenzi che servono (vedi 9.3) | `bar=29 c d e f` |
| `transpose=N` | trasposizione: le note, gli accordi e gli slide che seguono suonano N semitoni sopra o sotto (vedi 4.11); `%Nome+N` trasporta un pattern | `transpose=-2 c d e` |
| `\|:` ... `:\|` | ritornello: la parte fra i due segni si suona due volte (vedi 9.1) | `\|: c d e f :\|` |
| `\|1.` `\|2.` `\|\|` | caselle del ritornello: finali diversi per ogni passaggio (vedi 9.1) | `\|1. g a :\| \|2. 4c \|\|` |
| `$segno` in fondo a una nota | accento, corona, trillo, mordente, gruppetto, tenuto, marcato (vedi 9.1) | `c$fermata`, `d$tr`, `e$accent` |
| `$"testo"` | indicazione sopra il pentagramma | `$"rit."`, `$"dolce"` |
| `rel:` / `abs:` | ottave relative (ogni nota va vicino alla precedente) / assolute (vedi 4.10) | `rel: c d e f g a b c` |
| `*+` / `*-` dopo una nota (in `rel:`) | un'ottava sopra / sotto | `rel: g c*+ c*-` |
| `key=K` | le note prendono le alterazioni della tonalità K (vedi 4.10) | `key=G f` (= fa diesis) |
| `n` dopo una nota | bequadro: toglie l'alterazione della tonalità | `key=G fn` |
| `.octave` | funzione su un pattern (vedi 10.5): Sposta di n ottave | `%Tema.octave(-1)` |
| `.invert` | funzione su un pattern (vedi 10.5): Inversione cromatica intorno a una nota | `%Tema.invert(e*4)` |
| `.step` | funzione su un pattern (vedi 10.5): Trasposizione diatonica: n gradi nella scala | `%Tema.step(2)` |
| `.augment` | funzione su un pattern (vedi 10.5): Durate per k | `%Tema.augment(2)` |
| `.diminish` | funzione su un pattern (vedi 10.5): Durate diviso k | `%Tema.diminish(2)` |
| `.retro` | funzione su un pattern (vedi 10.5): Dalla fine all'inizio | `%Tema.retro` |
| `.sequence` | funzione su un pattern (vedi 10.5): Il motivo n volte, ogni volta spostato di passo gradi | `%Motivo.sequence(3,-1)` |
| `.vel` | funzione su un pattern (vedi 10.5): Velocity relativa (+10) o assoluta (80, mf) | `%Tema.vel(-20)` |
| `.canon` | funzione su un pattern (vedi 10.5): Canone: copie sfasate e trasposte | `%Tema.canon('2,12)` |
| `.thirds` | funzione su un pattern (vedi 10.5): Aggiunge la terza sotto, nella scala | `%Tema.thirds` |
| `.arpeggio` | funzione su un pattern (vedi 10.5): Gli accordi diventano arpeggi | `%Giro.arpeggio(alberti,8)` |
| `arp=tipo,griglia` ... `arp=off` | gli accordi che seguono diventano arpeggi spezzati (vedi 10.5) | `arp=alberti,16 C F arp=off` |

Il carattere `|` è il **controllo di battuta** (vedi 4.3): non suona e non
sposta nulla, serve solo a dichiarare dove finisce una battuta. Le durate si
accumulano comunque lungo la timeline, quindi le `|` sono facoltative. Nel
file di progetto `.st` il carattere compare anche nell'intestazione di un
box della vista "Struttura brano" (sezione 15), per indicarne la
posizione in beat, es. `Box Basso1 "Intro" |4:` — un dettaglio del formato
di salvataggio.

**Rampe e chiusura obbligatoria**: una rampa `>>`/`<<` va sempre richiusa da
un altro comando **dello stesso tipo** (velocity dopo velocity, tempo dopo
tempo) prima che ne arrivi uno dell'altro tipo, o prima della fine della
traccia — altrimenti la validazione segnala un errore esplicito invece di
lasciare la rampa "orfana" (aperta ma senza alcun effetto udibile, un bug
silenzioso difficile da notare solo ascoltando). Un cambio di griglia (`N:`)
in mezzo a una rampa già aperta non la chiude né la rompe — può comparire
liberamente prima della nota/accordo che la chiude.

### Bemolle e diesis con i simboli: `b` `♭` `#` `♯` (ST 2.13)

`♯` vale `#` ovunque (note, accordi e basso dopo `/`, `key=`, sigle `$Bb7`, `Tonalita:`), come `♭` vale `b`. Il testo si
riscrive dall'una all'altra forma senza cambiare il suono; le alterazioni dentro la sigla di un accordo (`C7#9`, `Cm7b5`)
sono estensioni e restano come sono.

- **Mentre si scrive** (Opzioni → «Scrivi ♭ e ♯ con i simboli», acceso di partenza): appena chiudi una nota, un accordo o
  una tonalità (spazio, a capo, `|`, `]`, `)`, `}`), `eb` diventa `e♭`, `Bb7` diventa `B♭7`, `F#m` diventa `F♯m`. Un
  Annulla riporta il testo com'era. Non cambiano commenti, testi cantati, richiami `%Nome` e `&file`, né la nota `b` da sola.
  Anche il testo che i generatori, l'importazione MIDI/ABC/MusicXML e il brano in 60 secondi scrivono segue la stessa scelta.
- **Comandi** (menu Componi): **Alterazioni con i simboli** e **Alterazioni come b e #** riscrivono la selezione o, senza
  selezione, tutto il brano (tracce, box, pattern); servono per i file vecchi o per chi vuole file con lettere sole.
- Un file che usa `♯` dichiara `ST: 2.13`; le versioni più vecchie della libreria avvisano. Chi usa uno screen reader che
  legge male i simboli può spegnere l'opzione.

### Bemolle: `b`, `♭` o `-` (scorciatoia di digitazione)

Il bemolle si può scrivere con la lettera `b` (es. `eb`), col simbolo
musicale reale `♭` (es. `e♭`), o con un trattino `-` (es. `e-`): sono tre
sinonimi perfettamente equivalenti per il parser, sia sulle note sia sulla
fondamentale di un accordo (`Bb7` = `B-7` = `B♭7`). La lettera `b` resta
valida per compatibilità con quanto scritto finora, ma può creare
ambiguità visiva con la lettera nota `b` (Si) — per questo **l'editor
digitando `-` subito dopo una lettera nota lo sostituisce automaticamente
con `♭`** (es. digitando `e` poi `-` compare `e♭`), così a schermo si vede
sempre il simbolo corretto senza dover cercare `♭` sulla tastiera. La
sostituzione scatta solo quando il `-` segue immediatamente una lettera
nota a inizio token (dopo uno spazio, `[`, `(`, `>`, o una cifra di
moltiplicatore): digitare `-` in un altro contesto (es. dopo `snare`)
resta un trattino normale.

### Qualità di accordo supportate
`(vuoto)`/`maj`, `m`/`min`, `7`, `maj7`, `m7`, `dim`, `dim7`, `aug`,
`sus2`, `sus4`, `6`, `m6`, `9`, `maj9`, `m9`, `mMaj7`, `m7b5`, `add9`,
`7sus4`, `7b9`, `7#9`, `5`, `7alt`, `11`, `13`, `maj13`, `°`, `°7`.

Le ultime sei sono alias o estensioni pensate per la notazione che si
scriverebbe "a naso" leggendo un chart reale:
- **`5`** (es. `E5`): power chord, solo fondamentale+quinta, nessuna terza —
  equivalente a scrivere l'accordo con voicing `.power` (`E.power`), ma
  riconosciuto anche come qualità a sé stante (es. per l'import MIDI:
  una semplice quinta suonata viene ora riconosciuta come `5`, non più
  lasciata come blocco esplicito ambiguo).
- **`°`** / **`°7`** (es. `C°`, `C°7`): alias della notazione classica per
  `dim`/`dim7`, stessi intervalli, stesso voicing.
- **`7alt`** (es. `G7alt`): dominante alterato, approssimato con gli stessi
  intervalli di `7b9` (la grammatica non modella separatamente le singole
  tensioni alterate #9/#11/b13).
- **`11`**, **`13`**, **`maj13`**: estensioni oltre la nona (`13` omette
  l'11, come da prassi jazz comune per evitare la dissonanza col terzo
  maggiore).

### 4.1 Stato Corrente

Griglia e velocity restano attive finché non vengono cambiate di nuovo:

```
100@ 8: c e 60@ g a 100@ c
```
`c` ed `e` durano un ottavo a velocity 100; `g` e `a` a velocity 60; l'ultima
`c` torna a velocity 100. Nessun evento viene generato dai comandi di stato:
non consumano tempo sulla timeline.

### 4.2 Valori di nota espliciti (`'8.`)

Oltre alla griglia (`N:` seguito da moltiplicatori), una durata si può
scrivere come **valore di nota**, con un apostrofo in fondo al token:

| Scrittura | Valore | Durata in quarti |
| --- | --- | --- |
| `c'1` | semibreve | 4 |
| `c'2` | minima | 2 |
| `c'4` | semiminima | 1 |
| `c'8` | croma | 1/2 |
| `c'16`, `c'32`, `c'64` | semicroma, biscroma, semibiscroma | 1/4, 1/8, 1/16 |
| `c'4.` / `c'8.` | semiminima / croma **puntata** | 1 e 1/2 / 3/4 |
| `c'2..` | minima con due punti | 3 e 1/2 |
| `c'8T` / `c'4T` | croma / semiminima di **terzina** | 1/3 / 2/3 |
| `c'16Q`, `c'8S` | quintina, settimina (come le griglie `NQ:`, `NS:`) | |

```
8: c*4'8. d*4'16 e*4 e*4 [c e g]'2    // ritmo puntato senza cambiare griglia
```

Il valore vale **solo per quel token**: la griglia corrente resta quella di
prima (nell'esempio, `e*4 e*4` sono crome della griglia `8:`). Funziona con
note, accordi (`C7'2`), blocchi (`[c e g]'2`), pause (`r'4`), percussioni
(`kick'16`) e slide. Un moltiplicatore davanti si somma: `2c'8` dura due
crome. L'articolazione può stare prima o dopo: `c'8!` e `c!'8` sono la
stessa croma staccata. La griglia resta comoda per i ritmi regolari; il
valore esplicito è più leggibile per le frasi irregolari e per chi viene
dallo spartito.

### 4.3 Controlli di battuta (`|`) e commenti (`//`)

**Controlli di battuta.** Una `|` fra due token dichiara "qui finisce una
battuta". Non suona e non sposta il tempo: il programma controlla solo che
in quel punto ci sia davvero una stanghetta, secondo la **Metrica** del
progetto e i suoi cambi per battuta (sezione 8.2). Può stare anche
attaccata a una nota (`d*4|`).

```
4: c d e f | g a b c | 2c 2e |
8: c d e f g a b c | 2: c c |
```

Se una `|` non cade su una stanghetta, la barra sotto l'editor diventa
arancione e dice quale battuta non torna e di quanto, per esempio
`battuta 2: manca 1 croma` o `battuta 3: 1 semiminima di troppo`; la `|`
sbagliata diventa rossa e sottolineata. Il suggerimento sulla barra elenca
tutti gli avvisi. **Non è un errore di sintassi**: il brano suona ed
esporta lo stesso, è un aiuto per accorgersi di una nota mancante o di una
durata sbagliata. Una nota che manca sposta tutto quel che segue, ma viene
segnalata una volta sola: le `|` successive si misurano tenendone conto e
avvisano solo se c'è un altro errore.

- Le stanghette sono quelle del **brano**: in un box della vista Struttura
  brano contano dalla posizione del box (un box che inizia a metà battuta
  ha la prima `|` dopo mezza battuta).
- Dentro un pattern o un gruppo `N(...)` la `|` viene controllata a ogni
  ripetizione; l'avviso indica il riferimento `%Nome` o il gruppo.
- Dentro un blocco `[...]` la `|` non è ammessa (errore di sintassi).

**Commenti.** Da `//` alla fine della riga il testo è ignorato: serve per
annotare sezioni, accordi, idee. Una barra sola (`C/E`, `&"Blues/basso"`)
resta quella di sempre.

```
// Strofa
4: Am | F | C | G |     // giro di quattro accordi
```

I commenti e gli a capo si conservano nel file `.st`, nei box, nella
trasposizione dei box e nel congelamento degli accordi. Non si conservano
invece nel corpo dei pattern (che sono salvati come sequenza di token) né
nelle operazioni che riscrivono tutto il testo della traccia (Riorganizza
con i pattern, Espandi i pattern). I commenti fuori dalle tracce (la
descrizione in cima, i titoli sopra i blocchi) restano sopra il blocco che
li segue; una riga di solo commento dentro un pattern passa sopra il
pattern. Nel file `.st` una riga vuota chiude un
blocco: le righe vuote dentro il testo di una traccia si tolgono al
salvataggio (prima troncavano il resto della traccia). Se aprendo un file
SoundText salta delle righe (per esempio le note dopo una riga vuota), le
elenca, e Salva chiede conferma prima di sovrascrivere quel file. Un file
in cui non riconosce niente di un brano si apre come progetto senza nome.

### 4.4 Gruppi di ripetizione

Una sequenza di token racchiusa tra parentesi tonde, preceduta da un
numero, viene ripetuta quel numero di volte:

```
4(2C7 2e c d 2A7)   -> ripete 4 volte la sequenza: 2C7 2e c d 2A7
```

I gruppi possono essere annidati (`2(c 2(d e))`) e possono contenere
qualunque token valido, inclusi pattern e riferimenti MIDI.

### 4.5 Tuplet (terzine / quintine / settimine)

Una lettera opzionale dopo il numero di un comando griglia (`N:`, sezione
3) attiva un raggruppamento irregolare invece della normale suddivisione
binaria, riducendo la durata di ciascuna nota in proporzione:

| Lettera | Tuplet | Rapporto | Esempio |
| --- | --- | --- | --- |
| `T` | terzina | 3 note nello spazio di 2 | `8T:` (terzine di ottavi: 3 in un quarto) |
| `Q` | quintina | 5 note nello spazio di 4 | `16Q:` (quintine di sedicesimi: 5 in un quarto) |
| `S` | settimina | 7 note nello spazio di 4 | `8S:` (settimine di ottavi: 7 in due quarti) |

```
8T: c d e            -> terzina di ottavi: le tre note riempiono un quarto
16Q: c d e f g       -> quintina di sedicesimi: le cinque note riempiono un quarto
8S: c d e f g a b    -> settimina di ottavi: le sette note riempiono due quarti
```

Come per la griglia binaria, il comando resta attivo finché non viene
cambiato di nuovo (sezione 4.1): non serve ripeterlo prima di ogni singola
nota del gruppo. Si può tornare alla suddivisione binaria in qualunque
momento con un comando `N:` senza lettera (es. `16:` dopo `16Q:`).

### 4.6 Legature e swing

**Legatura di valore `~`.** Un `~` in fondo a una nota, un accordo o un
blocco la **unisce** alla successiva uguale: suonano come una nota sola,
lunga quanto le due insieme. Serve soprattutto per tenere una nota oltre
la stanghetta, dove la divisione in battute non lascia scriverla tutta
intera:

```
4: c d 2f~ | 2f g a |        // il fa dura 4 quarti, a cavallo della battuta
4: 4C7~ | 4C7 | 4F |         // un accordo tenuto per due battute
4: c'2~ c'8 r'8 d'4          // anche con i valori di nota
```

La nota dopo il `~` deve essere la stessa (`c#~ db` va bene: è lo stesso
suono), altrimenti è un errore; le percussioni, le pause e gli slide non
si legano.

**Legatura di portamento `( )`.** Un `(` in fondo alla prima nota e un
`)` in fondo all'ultima collegano una frase: le note in mezzo suonano
**legate** (attaccate l'una all'altra, come in un fraseggio cantabile),
l'ultima come scritta. In partitura compare l'arco sopra le note.

```
4: c( d e f) g( a b c*5)
4: 2(c( d) e)                // dentro un gruppo, la legatura si ripete
```

Una nota con un'articolazione propria (`d!` staccato) la tiene anche dentro
la legatura. Le legature non si annidano e non attraversano un blocco di
voci `{ ; }`.

**Swing.** `swing=N` fa "dondolare" le crome dal punto in cui lo scrivi: in
ogni battito la prima croma si allunga e la seconda si accorcia, come si
suona nel jazz, nel blues e nello shuffle. N è la parte del battito data
alla prima croma: 50 è diritto, 66 è terzinato (lo swing classico), fino
a 80. `swing16=N` fa lo stesso con le semicrome (funk, hip hop).
`swing=50` toglie lo swing.

```
swing=62 8: c d e f g a b c*5   // si scrive diritto, suona in swing
swing16=58 16: kick hihat snare hihat kick kick snare hihat
```

Si scrive tutto diritto: i controlli di battuta e la partitura restano
regolari (in partitura compare l'indicazione "Swing"), cambia solo come
suona, nella riproduzione e nel MIDI esportato.

### 4.7 Modificatori della nota (e dell'accordo)

Un singolo carattere in fondo a una nota o a un accordo (dopo l'eventuale
ottava `*n`, e dopo l'eventuale `.stile` di voicing su un accordo) ne
cambia l'articolazione, senza alterare la posizione delle note successive
sulla timeline (la nota/accordo occupa comunque l'intera unità di
griglia, cambia solo per quanto tempo resta udibile):

- **`!` staccato**: suona per il 50% della durata nominale, il resto è
  silenzio.
- **`x` mute**: viene "stoppato" quasi subito (~15% della durata
  nominale), per un effetto smorzato/percussivo.
- **`_` legato**: viene prolungato leggermente oltre la durata nominale
  (~115%), per farlo "legare" dolcemente al successivo.

Sugli accordi si può combinare con il voicing esplicito (5.1), es.
`Cmaj7.drop2!` (voicing Drop-2 + staccato). Lo stesso modificatore
applicato a un accordo agisce su **tutte** le note del voicing, non solo
sulla fondamentale. Nota: i blocchi simultanei `[...]` non supportano
ancora questo modificatore finale; per un "power chord staccato" si usa
un accordo nominale con voicing `.power`, es. `E.power!`.

### 4.8 Più voci nella stessa traccia (`{ ; }`)

Un **blocco di voci** contiene due o più sequenze, separate da `;`, che
**partono insieme**, ognuna con le sue durate. Il blocco dura quanto la
voce più lunga, poi la traccia prosegue:

```
4: { c*5 d*5 e*5 f*5 ; 4c*4 } g*4           // melodia sopra una nota tenuta
4: {
  8: e*5 d*5 c*5 d*5 e*5 e*5 2e*5            // mano destra
  ;
  2c*4 2g*3                                  // mano sinistra
}
```

A differenza di `[...]`, dove tutto inizia e finisce insieme, ogni voce ha
il suo ritmo: è quello che serve per il pianoforte a due mani, una
melodia sopra un accordo tenuto, la chitarra classica.

- Ogni voce parte con lo **stato** (griglia, velocity) del punto in cui si
  apre il blocco; i cambi fatti **dentro** una voce restano lì.
- Dentro una voce vale tutta la grammatica: gruppi `N(...)`, pattern
  `%Nome`, controlli di battuta `|` (ogni voce si controlla per conto suo),
  testo cantato, anche altri blocchi di voci.
- Il blocco può andare a capo; un `;` fuori da un blocco è un errore.
- Nell'editor ogni voce ha uno **sfondo colorato** diverso (azzurro la
  prima, ambra la seconda, poi lilla e verde; un blocco annidato parte da
  un altro colore): si vede subito dove inizia e finisce ciascuna, anche
  quando il blocco va a capo. Le parentesi e i `;` restano senza sfondo.
- In partitura (sezioni 27.1 e 27.2) le voci diventano **voci dello
  stesso pentagramma**, con i gambi in su e in giù.

### 4.9 Testo cantato (`"..."`)

Una stringa fra virgolette è il **testo cantato** delle note che la
**precedono**, a partire dalla nota dopo il testo precedente (o
dall'inizio): una sillaba per nota, separate da spazi. Si scrive come
sotto un rigo di spartito:

```
4: c*4 d*4 e*4 2f*4
"Ma- ri- a, sei"
```

- Un trattino in fondo (`Ma-`) dice che la parola continua nella sillaba
  dopo; in partitura le sillabe vengono unite dal trattino.
- `_` lascia la nota senza una sillaba nuova: la sillaba precedente si
  **prolunga** (melisma, con la linea di estensione in partitura).
- `*` salta una nota (nessuna sillaba).
- Pause e percussioni non ricevono sillabe.
- La sillaba si può anche attaccare alla nota: `c"Ma-" d"ri-" e"a"`.
- Dentro un gruppo `2(...)` il testo si ripete con le note; dopo un blocco
  di voci va sulla **prima voce** (una voce può avere anche il suo testo,
  dentro il blocco).
- Il testo non si sente: va nella partitura (sotto le note), nel MusicXML e
  nel MIDI esportato (eventi *lyrics*, letti dai programmi karaoke).
- Se ci sono **più sillabe che note** l'editor lo segnala come avviso
  (arancione), come i controlli di battuta. Un `//` dentro le virgolette fa
  parte del testo, non apre un commento.

### 4.10 Ottave relative e tonalità

Due comandi rendono le melodie molto più corte da scrivere. Si possono
usare insieme, ed entrambi sono facoltativi: senza, tutto funziona come
prima.

**Ottave relative (`rel:`).** Dopo `rel:` non serve più scrivere
l'ottava: ogni nota va all'ottava **più vicina alla nota precedente**
(al massimo una quarta sopra o sotto, contando le lettere). Per saltare
più lontano si aggiunge `*+` (un'ottava sopra) o `*-` (un'ottava sotto),
anche ripetuti (`*++` due ottave sopra, `*--` due sotto); `*n` resta valido e fissa l'ottava esatta.

```
rel: c d e f g a b c          // scala di Do salendo fino al Do sopra
rel: c*5 b a g f e d c        // e scendendo
rel: g c*+ c*- c                // c*+ salta in alto, c*- torna giù
```

La prima nota dopo `rel:` va vicino al Do dell'ottava di default dello
strumento. Dopo un blocco `[...]` si riparte dalla sua prima nota;
accordi e percussioni non contano. `abs:` torna alle ottave assolute.
Nei ritornelli e nei gruppi ogni ripetizione riparte dalla stessa nota,
così suona uguale.

**Tonalità (`key=`).** Dopo `key=G` ogni nota **senza** alterazione
prende quella della tonalità: in sol maggiore `f` è fa diesis. Un
diesis o un bemolle scritto vale solo per quella nota; `n` (o `♮`) è il
bequadro e toglie l'alterazione della tonalità.

```
key=G rel: g a b c d e f g    // sol maggiore senza scrivere il diesis
key=Bb rel: b c d e f g a b   // si bemolle maggiore: b ed e sono bemolli
key=Dm rel: d e f g a b c# d  // re minore (b bemolle) con il do diesis
key=G f fn f#                 // fa diesis, fa naturale, fa diesis
```

`key=off` toglie la tonalità. Gli accordi (`C`, `F7`...) non cambiano:
le sigle sono sempre assolute. La tonalità del brano (nella barra in
alto) serve all'armatura della partitura; `key=` dice come leggere le
note della traccia.

I **pattern** (`%Nome`) si leggono sempre con ottave assolute e senza
tonalità, qualunque sia il modo della traccia che li usa: suonano uguali
ovunque.

**Riscrivere una traccia esistente.** Il pulsante **Altezze relative e
tonalità**, sotto l'editor, riscrive la traccia corrente con `rel:` e,
se il brano ha una tonalità, `key=`: le note restano le stesse, il testo
diventa più corto. È comodo dopo un'importazione da MIDI, MusicXML o
ABC. Anche **Trasponi** (nei box) conosce i due modi: in `rel:` le note
restano relative, e con `key=` si traspone anche la tonalità.

### 4.11 Trasposizione (`transpose=`, `%Nome+N`)

**Trasporre senza riscrivere.** `transpose=N` fa suonare note, accordi,
slide e blocchi che seguono N semitoni **sopra** (N positivo) o **sotto**
(N negativo) rispetto a come sono scritti; `transpose=0` torna all'altezza
scritta. Va da -60 a 60.

```
4: c d e f g a b c*5        // in Do
transpose=2 4: c d e f g a b c*5  // la stessa melodia in Re
transpose=0
```

**Un pattern in un'altra tonalità.** Dopo il nome di un pattern si scrive
di quanti semitoni trasporlo: `%Tema+7` lo suona una quinta sopra,
`%Tema-12` un'ottava sotto, `2%Tema+3` due volte, tre semitoni sopra.
Non servono pattern copiati: il tema si scrive una volta sola.

```
Pattern %Tema:
  key=Eb 8: 90@ g*5 b*5 e*6 2d*6 2b*5 |

Violini1:
  %Tema  %Tema-3  %Tema+12     // Mi bemolle, poi Do (-3), poi un'ottava sopra
```

- La trasposizione vale per **tutto** quello che c'è dentro il pattern, anche
  per i pattern che richiama, e si **somma** a quella già in vigore
  (`transpose=3 %Tema+4` suona 7 semitoni sopra).
- Un `transpose=` scritto dentro un pattern finisce con il pattern.
- Lo stesso vale per la libreria MIDI: `&"Basso"+7`, `&"Basso"-12`
  (sezione 11).
- Con `key=` le note trasposte si scrivono nella tonalità nuova: `key=G`
  con `transpose=2` è La maggiore (il fa diesis scritto diventa sol
  diesis, il sol diventa la). Senza tonalità, un bemolle resta un bemolle
  e le altre note alterate prendono il diesis. Anche nella partitura.
- Gli accordi cambiano nome (`C7/E` +5 è `F7/A`) e salgono di ottava
  quando scavalcano il Do; con +12 ogni accordo sale di un'ottava.
- Le percussioni e le pause non cambiano. Se una nota trasposta esce
  dall'estensione MIDI, il programma lo segnala come errore.
- Nel pulsante **Estrai pattern** i blocchi con un `transpose=` non vengono
  estratti: nel pattern la trasposizione finirebbe alla fine del pattern.

## 5. Accordi

### 5.1 Voicing esplicito sugli accordi (`.stile`)

Un suffisso opzionale `.stile` dopo la qualità dell'accordo (prima
dell'eventuale `/ottava`) forza il motore di voicing a usare un algoritmo
specifico invece di quello automatico dello strumento:

```
Cmaj7          -> voicing automatico secondo lo strumento della traccia
Cmaj7.drop2    -> forza il voicing Jazz Drop-2
C7.cagEd*3     -> forma E del sistema CAGED, ottava 3
```

**Priorità**: se presente, il suffisso ha sempre la precedenza
sull'algoritmo automatico dello strumento. **Fallback intelligente**: se
uno stile non ha senso per lo strumento della traccia (es. `.barre` su un
Pianoforte), il motore lo sostituisce automaticamente con l'equivalente
generico più vicino (es. `.close`) — non è mai un errore. Uno stile
**sconosciuto** (refuso), invece, è segnalato dalla validazione come
qualunque altro token non riconosciuto.

Stili generali (validi su qualunque strumento):
- `noroot`: omette la fondamentale.
- `shell`: omette la quinta.
- `close`: note impilate il più vicino possibile.
- `open`: forma aperta, note distribuite su più ottave.
- `inv1` / `inv2` / `inv3`: 1a, 2a o 3a inversione (rispettivamente 3a, 5a,
  7a al basso; se l'accordo non ha abbastanza note per l'inversione
  richiesta, si usa la più alta disponibile).

Stili per chitarra (fallback automatico se usati su altri strumenti):
`barre`, `Caged`/`cAged`/`caGed`/`cagEd`/`cageD` (le 5 forme del sistema
CAGED), `drop2`, `drop3`, `triad`, `power` (fondamentale+quinta),
`openpos` (approssimazione di accordi in prima posizione), `hendrix`
(fondamentale sola in basso + resto un'ottava sopra), `top` (accordo
un'ottava sopra), `bottom` (fondamentale+quinta+settima, senza la terza).
Le combinazioni qualità/stile più comuni (es. `Cmaj7.drop2`,
`C7#9.hendrix`) usano una tabella di voicing curata per maggiore
accuratezza; le altre combinazioni usano un algoritmo generico
equivalente. Come per il resto del motore, non c'è un modello reale di
corde/tasti: sono approssimazioni musicalmente sensate su note MIDI
astratte, non diteggiature fisiche.

Stili per tastiera (fallback automatico se usati su altri strumenti):
`left` (sinistra fondamentale/quinta grave, destra il resto), `right`
(voicing compatto per la sola mano destra), `spread` (accordo ampio a due
mani).

Esempi validi: `Cmaj7`, `Cmaj7.drop2`, `C7.cagEd`, `C.power`,
`Am7.open`, `F.barre`.

### 5.2 Basso alternativo sugli accordi (accordo "slash")

Un suffisso opzionale `/Nota` dopo la qualità (e dopo l'eventuale `.stile`,
prima dell'eventuale `*ottava`) specifica un basso diverso dalla
fondamentale dell'accordo — la classica notazione "slash" dei chart (`C/E`
= accordo di Do col basso Mi):

```
C/E            -> Do maggiore con basso Mi
Dm7/G          -> Re minore settima con basso Sol
C.drop2/E*4    -> come sopra, voicing drop2, ottava 4
```

Il motore di voicing calcola prima l'accordo normalmente (fondamentale,
qualità, stile), poi aggiunge la nota di basso richiesta un'ottava sotto
la voicing risultante (scendendo di ulteriori ottave se necessario per
restare sotto a tutte le altre note) — è sempre la nota più grave
suonata, come in un vero accordo slash. Trasporre un accordo con basso
alternativo trasla anche il basso della stessa quantità di semitoni.

**Nota tecnica**: `/` dopo un accordo indica solo il basso alternativo;
l'ottava si scrive sempre con `*n` (vedi sez. 2), anche insieme al basso
(`C/E*3`). La vecchia forma con le cifre dopo la barra (`C7/3`, `c/4`) non
è più valida.

## 6. Congelare gli accordi

Il pulsante **Congela accordi**, sopra l'editor della vista Testo, sostituisce ogni
accordo astratto della traccia corrente con il blocco `[...]` di note
concrete generato dal motore di voicing per lo strumento assegnato.

### 6.1 Scegliere il voicing con un doppio click

Un **doppio click su un accordo** — sia in forma compatta (`Cmaj7`, anche
con un moltiplicatore, es. `2Cmaj7`) sia già "congelato" in note esplicite
(`[c*3 g*3 b*3 e*4]`, se riconoscibile come accordo standard), **anche se
l'accordo si trova dentro un gruppo di ripetizione `N(...)`** (vedi 4.4) —
nell'editor della traccia o nel corpo di un pattern apre un piccolo menu
con tutte le alternative di voicing sensate per lo strumento corrente
(vedi 5.1), ciascuna con un'anteprima testuale delle note risultanti.
Scorrendo le voci con le frecce si sente un'anteprima audio di ognuna (con
un breve ritardo, dovuto al rendering); **Invio** o click su una voce
applica la scelta (sul token implicito aggiunge/cambia solo il suffisso
`.stile`; sul blocco esplicito ricalcola le note), **Esc** o click fuori
dal menu annulla senza modificare nulla. Se il blocco `[...]` non
corrisponde a nessuna qualità di accordo nota (es. una semplice quinta
`[c*3 g*3]`, ambigua tra maggiore e minore), un tooltip lo segnala e il
menu non si apre.

### 6.2 Autocompletamento durante la digitazione

Mentre si scrive, l'editor propone in un popup i token completi
pertinenti al frammento già digitato, per velocizzare le notazioni più
lunghe o meno immediate da ricordare a memoria:

- qualità d'accordo (`C7`, `Dm7b5`...) a partire dalla fondamentale;
- stili di voicing (`Cmaj7.drop2`, `C7.cagEd`...) dopo il `.`, limitati a
  quelli applicabili allo strumento della traccia corrente (vedi 5.1);
- nomi di percussione, dinamiche (`mf`, `ff`...) e comandi di stato
  (`SON`, `SOFF`, `r`);
- riferimenti `%Nome` a pattern definiti nel progetto e `&"Nome"` alla
  libreria MIDI (vedi 10 e 11).

Frecce su/giù per scorrere le proposte, **Invio** o **Tab** per accettare
quella evidenziata, **Esc** o click fuori per chiudere il popup senza
modificare nulla. Le singole note (es. `c`, `g#*4`) non generano
suggerimenti propri, essendo già brevi quanto un suggerimento.

## 7. Espressione: dinamiche, slide, pedale e automazioni

### 7.1 Dinamiche classiche e rampe (crescendo/diminuendo)

Oltre al valore numerico esplicito (`100@`), la velocity accetta le
indicazioni dinamiche classiche:

| Marcatore | Velocity |
| --- | --- |
| `pppp@` | 10 |
| `ppp@` | 23 |
| `pp@` | 36 |
| `p@` | 49 |
| `mp@` | 62 |
| `mf@` | 75 |
| `f@` | 88 |
| `ff@` | 101 |
| `fff@` | 114 |
| `ffff@` | 127 |

Facendo seguire a un valore di velocity (numerico o dinamico) il simbolo
`>>` (crescendo) o `<<` (diminuendo), la velocity delle note successive
viene interpolata linearmente fino al prossimo valore di velocity
incontrato:

```
8: p@ >> c*4 d*4 e*4 f*4 f@       -> crescendo da 49 a 88 sulle 4 note
8: 110@ << g*4 f*4 e*4 d*4 30@     -> diminuendo da 110 a 30
```

Dopo le frecce si può scegliere la **curva** della rampa: `>>exp` parte
piano e accelera, `>>log` parte veloce e rallenta, `>>s` è morbida
all'inizio e alla fine (`p@ >>exp c d e f ff@`). Vale anche per le rampe
di tempo e per le automazioni (sezione 7.4).

### 7.2 Slide (pitch bend / portamento)

Due o più note collegate da `>` (senza spazi) producono uno scivolamento
continuo di altezza da una all'altra:

```
c*4>d*4        -> scivola da Do4 a Re4 in un'unità di griglia (come una nota)
c*4>d*4>c*4    -> sale da Do4 a Re4 in un'unità e torna a Do4 in un'altra
                  (bend-and-release, 2 unità in tutto)
```

La regola è una sola: il moltiplicatore di una tappa è la durata della
rampa che **parte** da quella tappa verso la successiva (1 se manca); il
moltiplicatore dell'**ultima** tappa è quanto la nota resta ferma
sull'altezza raggiunta (0 se manca: lo slide finisce arrivando).

```
5c*4>d*4       -> rampa lenta da Do4 a Re4 per 5 unità
2c*4>3d*4      -> sale in 2 unità, poi resta ferma su Re4 per altre 3
                  (bend rapido poi tenuto)
2c*4>2d*4>3c*4 -> sale in 2 unità, scende in altre 2, poi resta ferma
                  sull'altezza di arrivo per altre 3
```

Una catena può avere quante tappe si vuole (`c*4>d*4>c#*4>c*4`...). Uno
slide che durerebbe zero (`0c*4>d*4`) è un errore.

Tecnicamente viene esportato come una singola nota MIDI (un solo note_on/
note_off per l'intera catena) con una sequenza di messaggi di Pitch Bend
che interpolano progressivamente da una tappa alla successiva (con
l'ampiezza del pitch bend impostata automaticamente via RPN per coprire
correttamente slide anche oltre un'ottava). Vedi anche la sezione 26 per
come l'import MIDI riconosce automaticamente un bending (incluso un
bend-and-release) da un file esistente e lo traduce in questa sintassi.

### 7.3 Pedale del sustain (SON / SOFF)

I token `SON` e `SOFF`, inseriti liberamente nel flusso delle note,
attivano/disattivano il pedale del sustain (pianoforte) per tutto ciò
che segue, finché non si incontra il comando opposto:

```
Piano — AcousticPiano:
  8: SON c*3 g*3 c*4 e*4 g*4 e*4 c*4 g*3 SOFF
  8: SON a*2 e*3 a*3 c*4 e*4 c*4 a*3 e*3 SOFF
```

Se un `SOFF` viene dimenticato, il programma rilascia comunque
automaticamente il pedale alla fine della traccia, per evitare che una
nota resti incastrata in un riverbero infinito.

### 7.4 Automazioni (volume, espressione, pan... che cambiano nel tempo)

Le dinamiche (`p@`, `>>`) cambiano la **velocity**, cioè la forza con cui
viene suonata ogni nota: una nota già partita resta com'è. Le
**automazioni** invece agiscono sullo strumento in modo **continuo**, anche
mentre una nota è tenuta, come muovere un fader del mixer durante
l'esecuzione:

| Comando | Cosa cambia | Valori | Di partenza |
| --- | --- | --- | --- |
| `vol=N` | volume della traccia | 0-127 | 100 |
| `expr=N` | espressione: il volume "dentro" la dinamica (archi, fiati, organo) | 0-127 | 127 |
| `pan=N` | posizione stereo: -1 sinistra, 0 centro, 1 destra | -1..1 (anche decimali) | 0 |
| `mod=N` | modulazione (vibrato, per molti strumenti) | 0-127 | 0 |
| `rev=N` | mandata al riverbero | 0-127 | 0 |
| `cho=N` | mandata al chorus | 0-127 | 0 |
| `bend=N` | pitch bend, in semitoni (come la leva del synth) | -24..24 (anche decimali) | 0 |
| `ccN=V` | qualunque controller MIDI N (0-119), es. `cc74` brillantezza | 0-127 | 0 |

Scritto da solo, il comando cambia il valore in quel punto. Seguito da `>>`
(o `<<`, è lo stesso) apre una **rampa** che arriva al prossimo comando
con lo stesso nome, passando per tutti i valori intermedi:

```
4: vol=0 >>exp 4c*4 vol=100          // fade-in sulla nota tenuta
4: pan=-1 >> c d e f pan=1           // il suono passa da sinistra a destra
4: expr=40 >>s 2C 2F expr=127 r      // si gonfia sotto due accordi
8: rev=20 c d e f rev=90 4g          // il riverbero aumenta di colpo
```

La **curva** della rampa si sceglie dopo le frecce: `>>` (lineare),
`>>exp` (parte piano e accelera: il fade-in naturale), `>>log` (parte
veloce e rallenta: il fade-out naturale), `>>s` (morbida all'inizio e alla
fine).

**Forcelle sulle note.** Un `<` in fondo a una nota (o a un accordo, un
blocco, uno slide) fa un **crescendo durante la nota**, un `>` un
diminuendo: è la forcella dello spartito, fatta con l'espressione (dalla
metà al valore corrente o viceversa), che poi torna com'era:

```
4: 4c*5<            // nota tenuta che cresce
4: 2C< 2G>          // un accordo cresce, l'altro cala
4: c'2> [c e g]<    // con un valore di nota o su un blocco
```

- Le automazioni valgono per tutta la traccia, anche scritte dentro un
  blocco di voci `{ ; }`; rampe di nomi diversi possono sovrapporsi
  (`vol=` e `pan=` insieme).
- `vol=` si combina con il volume del mixer (`vol=100` = il volume del
  fader); `pan=`, `rev=` e `cho=` scritti nel testo prendono il posto dei
  valori del mixer da quel punto in poi.
- Una rampa aperta va chiusa da un valore con lo stesso nome, altrimenti
  la validazione segnala l'errore; sono errori anche una forcella su una
  pausa e una forcella dentro una rampa di `expr=` aperta.
- Si sentono in riproduzione e finiscono nel MIDI esportato (come control
  change: CC7, CC11, CC10, CC1, CC91, CC93); in partitura le rampe di
  `vol=`/`expr=` e le forcelle compaiono come forcelle di crescendo e
  diminuendo.
- Fanno parte della specifica ST-language dalla versione 1.1 (13).

## 8. Tempo, metrica e tonalità

### 8.1 Cambi di tempo (accelerando/rallentando)

All'interno di una traccia, il comando `tempo=N` (1-999) imposta
il tempo (BPM) istantaneamente da quel punto in poi:

```
tempo=120 c*4 d*4    -> tempo impostato a 120 BPM
```

Come per la dinamica, `>>` (accelerando) o `<<` (rallentando) dopo un
comando `tempo=N` interpola progressivamente il tempo fino al prossimo `tempo=N`:

```
tempo=100 >> c*4 d*4 e*4 f*4 tempo=140    -> accelerando da 100 a 140 BPM
tempo=140 << c*4 d*4 e*4 f*4 tempo=80      -> rallentando da 140 a 80 BPM
```

Nota: il tempo è per natura un concetto condiviso da tutto il progetto
(tutte le tracce suonano sulla stessa timeline); un cambio di tempo
dichiarato in una traccia si applica quindi all'intero brano a partire da
quel punto, non solo a quella traccia.

### 8.2 Cambi di tempo e metrica per battuta

Oltre alla forma semplice (`Tempo: 120 BPM`, `Metrica: 4/4`, un solo
valore per tutto il brano), l'intestazione del progetto accetta anche un
elenco di cambi indicizzati per numero di battuta:

```
Tempo: 1: 120, 5: 140, 9: 100
Metrica: 1: 4/4, 5: 3/4, 8: 4/4
```

Significa: tempo 120 BPM dalla battuta 1, 140 BPM dalla battuta 5, 100 BPM
dalla battuta 9; metrica 4/4 dalla battuta 1, 3/4 dalla battuta 5, 4/4
dalla battuta 8. Le posizioni (in beat) delle battute successive alla
prima vengono calcolate automaticamente tenendo conto della metrica in
vigore in ciascun tratto.

I tempi possono avere un decimale (`Tempo: 101.4 BPM`, `Tempo: 1: 96.5, 5:
101.4`), come i marcatori `tempo=72.5`; anche il campo **Tempo** della
barra lo accetta (101,4). Un brano con un tempo decimale si salva con
`ST: 2.9` in cima: SoundText 1.8.0 e precedenti non leggerebbero quella
riga `Tempo:` (e lo segnalano all'apertura). Con i soli tempi interi il
file resta `ST: 2.8`, leggibile da tutte.
Un tempo va da 4 a 999
BPM: una riga `Tempo:` fuori da questi valori (per esempio `Tempo: 0 BPM`) si
salta, e all'apertura SoundText lo dice.

**Barra di avanzamento, evidenziazione e campi Tempo/Metrica durante la
riproduzione**: il file MIDI esportato, la barra di avanzamento,
l'evidenziazione del token in esecuzione nell'editor e i campi **Tempo
(BPM)** e **Metrica** nella toolbar principale usano tutti la stessa mappa
di tempo/metrica del progetto (tutti i cambi per battuta più i marcatori
inline `tempo=N`): mostrano quindi sempre il valore realmente in vigore in quel
punto del brano, non una stima basata sul solo tempo/metrica iniziale.
Fermata la riproduzione, i campi Tempo/Metrica tornano al valore "a
riposo" del progetto (quello della battuta 1).

### 8.3 Tonalità del brano

L'intestazione del progetto può anche dichiarare la tonalità del brano
(riga `Tonalita: <valore>`), impostabile anche dal campo **Tonalità**
nella toolbar principale, accanto a Tempo e Metrica:

```
Tonalita: Am
```

Formato: lettera nota (A-G) + alterazione opzionale (`#` o `b`) + `m`
opzionale per il minore, es. `C`, `F#`, `Ebm`, `Am` (maggiore se `m` è
assente). È un'informazione descrittiva/di riferimento (non influenza
voicing o riconoscimento accordi); importando un file MIDI che dichiara una
tonalità (evento meta *key signature*) viene riconosciuta e impostata
automaticamente. Se il file dichiara Do maggiore o non dichiara nulla (Do è
il valore predefinito di molti sequencer, quindi non è affidabile), la
tonalità viene stimata dalle note come fa **Analizza tonalità**. Viene usata anche da **Suona con la tastiera** (sezione
10ter) dai layout tastiera "Scala della tonalità".

Se non la conosci già (o non sei sicuro), **Componi → Analizza
tonalità...** la stima automaticamente analizzando le note effettivamente
scritte in tutte le tracce non percussive del progetto (batteria esclusa),
con l'algoritmo classico di Krumhansl-Schmuckler: confronta la distribuzione
delle 12 classi di altezza usate (pesata per durata) con i profili tonali
tipici di ciascuna delle 24 tonalità possibili e sceglie quella più
somigliante, impostandola automaticamente nel campo Tonalità (sovrascrive
un eventuale valore già presente). È una stima statistica, non
un'analisi armonica vera e propria: può sbagliare su brani molto brevi,
cromatici o che modulano — un buon punto di partenza, non un verdetto
infallibile. Se il progetto non contiene note intonate (nessuna traccia, o
solo percussive), lo segnala invece di indovinare.

**Provare un'altra tonalità per chi canta.** **Componi → Tonalità del brano...** alza o abbassa tutto il brano di semitoni. Si ascolta ogni prova con ▶, dal punto in cui si era, e il brano cambia solo con **Trasponi il brano**; Ctrl+Z torna indietro. Si spostano le note, gli accordi, la riga `Tonalita:` con i suoi cambi e le clip audio; le percussioni restano. La finestra avvisa delle note che escono dall'estensione di uno strumento o che un `.sfz` non suona.

### 8.4 Micro-tempo, accordatura, molte tracce, MTXT

**Micro-tempo (`shift=`).** `shift=N` fa suonare le note che seguono N
millisecondi **dopo** (N positivo) o **prima** (N negativo) di dove sono
scritte; `shift=0` le riporta a tempo. Il ritmo scritto non cambia:
controlli di battuta e partitura restano uguali, cambia solo il momento
in cui le note suonano. Va da -500 a 500.

```
4: kick shift=20 snare shift=0 kick shift=20 snare   // rullante un po' indietro
shift=-10 8: c c g g a a g g                          // basso che spinge in avanti
```

Serve per il "feeling" e per allineare una parte a una registrazione;
i ritmi veri si scrivono con i valori, i gruppi irregolari e lo swing.

**Accordatura (`tune=`).** `tune=N` accorda lo strumento di N cent
(da -100 a 100: 100 cent sono un semitono). È un'automazione come
`vol=` o `bend=`: vale per tutta la traccia, anche durante una nota, e
accetta le rampe.

```
tune=-20 4: c d e f              // per suonare con un disco accordato un po' basso
tune=0 >> 4: c d e f tune=50     // sale di un quarto di tono in quattro note
```

**Più di 15 tracce.** Ogni traccia ha sempre il suo canale MIDI: dalla
sedicesima traccia melodica l'export MIDI usa una seconda "porta" (16
canali in più), poi una terza e così via. SoundText le suona e le
reimporta correttamente; qualche lettore MIDI molto vecchio ignora le
porte e suona quelle tracce sui canali delle prime.

**MTXT.** **Progetto → Esporta → MTXT...** scrive il brano in
[MTXT](https://github.com/Daninet/mtxt), un formato di testo con un
evento per riga e i tempi in quarti (`1.5 note C4 dur=0.5 vel=0.8`),
comodo da leggere, confrontare e far modificare a un'IA. Contiene note,
strumenti, automazioni, tempo e metrica, come il MIDI. **Progetto → Importa → MTXT...** fa il contrario: legge il file come un MIDI (una traccia per
canale, con i nomi dei canali). La libreria fa lo stesso da terminale
con `st-language mtxt brano.st` e `st-language mtxt file.mtxt` (che
diventa un `.mid`).

## 9. Forma del brano: ritornelli, segni, levare

### 9.1 Ritornelli, segni e indicazioni

**Ritornelli.** Si scrivono come sullo spartito: `|:` apre la parte da
ripetere, `:|` la chiude, e la parte si suona due volte. Se manca `|:`,
il ritornello parte dall'inizio del brano (o dalla fine del ritornello
precedente).

```
4: |: c d e f | g a b c :| c*5 d*5 e*5 f*5 |
```

Per un finale diverso a ogni passaggio si usano le **caselle**: `|1.`
apre la prima, `:|` la chiude e torna all'inizio, `|2.` apre la seconda,
che finisce con `||` (o con la fine del testo). Con tre caselle si
suona tre volte, e così via.

```
4: |: c d e f |1. g a b c :| |2. 4c*5 || d e f g |
```

Si sente tutto per esteso; in **partitura** compaiono i veri segni di
ritornello e le caselle, a patto che il ritornello cominci e finisca
sulle stanghette e che ogni passaggio sia uguale al primo in tutte le
tracce (altrimenti la partitura lo scrive per esteso). Anche un gruppo
`2(...)` che occupa battute intere si scrive in partitura come
ritornello. `|:`, `:|`, `|1.` e `||` valgono anche come controlli di
battuta, e i ritornelli non si annidano.

**Segni sulle note.** Un `$` seguito dal nome, in fondo a una nota, un
accordo o un blocco (dopo il valore di nota), aggiunge un segno che si
vede in partitura e si sente:

| Segno | Cosa fa |
| --- | --- |
| `$accent` | accento: la nota suona più forte |
| `$marcato` | accento forte |
| `$tenuto` | tenuto |
| `$fermata` | corona: tutto il brano si ferma sulla nota (durata doppia); va anche su una pausa |
| `$tr` | trillo con la nota sopra (nella tonalità del brano) |
| `$mordent` | mordente: nota, nota sotto, nota |
| `$turn` | gruppetto: sopra, nota, sotto, nota |

```
4: c$accent d e$tenuto f$fermata | 2g$tr a$mordent b$turn |
4: [c e g]$accent$tenuto r$fermata
```

Trillo, mordente e gruppetto si suonano sulle note singole (su accordi e
blocchi restano un segno in partitura).

**Indicazioni di testo.** `$"testo"` scrive un'indicazione sopra il
pentagramma nel punto in cui si trova: `$"rit."`, `$"dolce"`,
`$"a tempo"`. Non cambia il suono: per rallentare davvero si usa una
rampa di tempo (`tempo=100 << ... tempo=70`, sezione 8.1).

### 9.2 Accordi, abbellimenti, D.C./D.S., strofe e titolo (ST 2.7)

**Altri accordi.** Oltre a quelli di sempre: `C7#5` (anche `Caug7`),
`C7b5`, `Cm11`, `Cm13`, `C69` (sesta e nona: la barra di `C6/9` sarebbe il
basso), `Cmaj7#11`, `C7#11`, `C9sus4`, `C7b13`, `Cadd11`, `Cmadd9`,
`C7sus2`, `Csus` (= `Csus4`), `C13b9`.

**Altre percussioni.** Il resto della batteria General MIDI: `triangle`,
`triangle_mute`, `agogo_hi`, `agogo_low`, `guiro_short`, `guiro_long`,
`whistle_short`, `whistle_long`, `cuica_mute`, `cuica_open`, `vibraslap`
e `side_stick` (lo stesso suono di `rimshot`).

**Valori e tempo.** `c'128` è la semifusa; la lettera `D` fa le duine
(`8D: c d`, due crome nel tempo di tre, come in 6/8). Il tempo accetta i
decimali (`tempo=72.5`) e la figura che si conta: `tempo=60'4.` sono 60
semiminime puntate al minuto; la partitura scrive il metronomo così.

**Note di abbellimento.** `d'g c` è un'acciaccatura (il Re prima del
Do), `d'G c` un'appoggiatura; vale anche per accordi, blocchi e
percussioni (`snare'g snare` è un flam). Non occupano tempo scritto:
suonano un attimo prima della nota, che ne perde la durata.

**Nuovi segni sulle note.** `C$arp` (accordo arpeggiato), `c$staccatissimo`,
`c$sfz` (sforzando), `c$fp` (forte-piano), `c$trem` (tremolo; sulla
batteria `snare$trem` è una rullata), `c$harmonic` (armonico).

`C$arp` è l'accordo **rullato**: le note entrano una dopo l'altra e poi restano tenute. `.arpeggio` e `arp=` fanno invece l'accordo **spezzato**, con note separate sulla griglia (vedi 10.5).

**Sigle senza suono.** `$Am7` scrive la sigla sopra il pentagramma senza
suonarla: comodo per un lead sheet con la sola melodia
(`$C c d e f $G7 g a b c`).

**D.C., D.S., Coda e Fine.** Si scrivono come segni: `$segno`, `$coda`,
`$tocoda`, `$fine`, `$dc` (da capo), `$ds` (dal segno). Si suonano come li
suona un musicista; nella ripresa i ritornelli si fanno una volta sola,
con l'ultima casella:

```
4: c d e f | g a b c*5 $fine | e d c d | 4e $dc     // D.C. al Fine
4: $segno c d e f | g a b c*5 $tocoda | 4e $ds $coda | 4c |   // D.S. al Coda
```

**Più strofe.** Un testo che comincia con il numero della strofa va
sotto la stessa musica: `"Ma- ry had a lit- tle lamb"` e poi
`"2: Ev- ry where that Ma- ry went"`. La partitura scrive una riga per
strofa.

**Titolo, autori, tonalità che cambia, strumenti traspositori.** In cima
al file `.st` si possono scrivere `Titolo:`, `Autore:` e `Parole:` (vanno
nella partitura), e la tonalità per battuta come il tempo:
`Tonalita: 1: C, 17: G`. In uno strumento definito nel file,
`trasposizione=-2` lo rende traspositore (tromba in Si♭: -2, sax
contralto in Mi♭: -9): si scrive sempre in suoni reali e la partitura
scrive la sua parte trasportata. Il file salvato dichiara `ST: 2.7`.

### 9.3 Ancore di battuta (`bar=`)

**Dove entra una parte.** `bar=N` porta il cursore all'**inizio della
battuta N**, con i silenzi che servono: invece di contare le pause
(`28%Rest`) si scrive la battuta in cui la parte entra.

```
Guitar 2:
  bar=29                          // la seconda chitarra entra alla battuta 29
  8: 100@ c d e f g a b c
```

- Se la traccia è **prima** di quel punto, il vuoto si riempie di
  silenzio; se è **esattamente** lì, non succede nulla.
- Se la traccia è **già oltre** (una parte più lunga del previsto),
  l'ancora non torna indietro: la parte continua dov'è, e l'editor
  mostra un **avviso** sull'ancora ("battuta 29: la traccia è già 2
  quarti oltre l'inizio"), come per i controlli di battuta `|`.
- Le battute si contano come nel resto del programma: dalla 1, secondo
  la metrica del brano e i suoi cambi. Dentro un pattern o un gruppo
  ripetuto vale la battuta del brano a ogni ripetizione.
- Una legatura `~` non può attraversare un'ancora che richiede un
  silenzio.

`bar=` posiziona e `|` verifica: insieme dicono dove deve stare ogni
parte e avvisano quando una si è spostata. Nella finestra di
**Estrai pattern** i blocchi con un'ancora non vengono estratti, perché
un pattern non sa in che battuta si trova.

### 9.4 `reset:`, levare e versione del file (ST 2.6)

**`reset:` — ripartire da zero.** Riporta tutto allo stato iniziale:
griglia `4:`, velocity 80, niente swing né spostamento, trasposizione 0,
ottave assolute, nessuna tonalità. Le automazioni (`vol=`, `pan=`...)
restano dove sono. Serve quando un pezzo di testo deve suonare uguale
qualunque cosa ci sia prima:

```
rel: key=G 8: 100@ transpose=2 g a b c
reset: c d e f           // di nuovo semiminime, velocity 80, Do maggiore
```

Ogni box della vista Struttura comincia con un `reset:`: così un
`transpose=` o un `key=` scritto in un box non passa mai al box dopo.

**Battuta in levare.** Se il brano comincia con un levare, scrivi quanti
quarti dura nel campo **Levare** della barra del brano (o `Levare: 1` nel
file). La battuta 1 diventa la prima intera: i controlli di battuta `|`,
le ancore `bar=N`, i cambi di tempo e di metrica per battuta, il righello
della vista Struttura, il metronomo e la partitura contano da lì. Il
levare è la battuta 0.

```
Levare: 1
Metrica: 3/4

Violino:
  4: g | c e g | c*5 2r |      // un quarto in levare, poi battute da 3/4
```

**Nomi dei file MIDI fra virgolette.** Il nome di un file della libreria
MIDI si scrive sempre fra virgolette: `&"Riff"`, `&"Blues/bass-line"`,
anche con spazi (`&"intro take 2"`). Quello che segue le virgolette è
sempre la trasposizione: `&"Riff"-2` è il file `Riff` due semitoni sotto,
`&"take-2"` è il file che si chiama `take-2`. I brani scritti prima (con
`&Riff`) si convertono da soli quando li apri, e restano uguali; scrivendo
`&Riff` senza virgolette l'editor ti dice come correggerlo.

**Versione e parole inglesi nel file.** Il file `.st` comincia con
`ST: 2.7`, la versione del linguaggio con cui è scritto; aprendo un file
di una versione più recente il programma avvisa. Il programma legge anche
le parole chiave in inglese (`Track`, `Instrument`, `Meter`, `Key`,
`Pickup`, `percussion=`, `octave=`, `yes`), comodo per chi scrive i file a
mano; salvando usa sempre le forme italiane.

## 10. Pattern (%Nome)

Si definiscono nella libreria pattern (menu **Componi → Gestisci
libreria pattern**) o direttamente nel file `.st`:

```
Pattern %GtrArp:
  16: 90@ c e g e 70@ c e g e
```

e si richiamano in qualsiasi traccia con `%GtrArp`.

**Ripetizione:** anteponendo un numero si ripete il pattern N volte:
```
3%GtrArp        -> esegue %GtrArp per tre volte di seguito
```

### 10.1 Ascoltare un pattern

Nel dialogo **Componi → Gestisci libreria pattern**, ogni pattern
selezionato può essere ascoltato con il pulsante **▶ Ascolta**, scegliendo
lo strumento di anteprima in **Ascolta con:** (il pattern resta comunque
universale: la scelta serve solo per il test audio). L'elenco ha una ricerca; il pattern si vede
disegnato, e **Modifica come testo** apre la notazione. Le modifiche non
ancora salvate nell'editor vengono incluse automaticamente nell'anteprima.
Mentre suona, nel corpo del pattern è evidenziato il punto che stai
ascoltando, come nell'editor principale e nei dialoghi di modifica del box,
di generazione, di "Suona con la tastiera" e di conversione audio.

### 10.2 Riorganizzare la song con i pattern

Menu **Componi → Estrai pattern dalle tracce...**: analizza tutte le
tracce del progetto corrente, individua blocchi di eventi che si ripetono
(anche non consecutivamente) e li converte automaticamente in pattern
riutilizzabili, sostituendo le occorrenze con `%Nome` (con ripetizione
`N%Nome` quando le occorrenze sono consecutive). Il contenuto musicale non
cambia: è solo una riscrittura più compatta e leggibile della stessa
sequenza di eventi. Se non vengono trovate ripetizioni sufficientemente
lunghe, il programma lo segnala senza modificare nulla.

I pattern generati prendono il nome dallo **strumento della traccia** da cui
provengono (es. `%Guitar1`, `%Guitar2`, `%Bass1`...), non un prefisso
generico. Inoltre un pattern estratto **non contiene mai riferimenti ad
altri pattern**: se una traccia usa già `%Lib1` insieme a materiale
letterale ripetuto, `%Lib1` resta un riferimento a se stante e non viene mai
incluso dentro un nuovo pattern (nessun pattern nidificato).

Menu **Componi → Espandi pattern nelle tracce...**: l'operazione
inversa. Sostituisce ogni riferimento `%pattern` e `&"midi"` presente nelle
tracce con i token letterali corrispondenti (ripetizione già applicata),
rendendo il progetto completamente autosufficiente; i
pattern non più utilizzati vengono rimossi. Utile prima di condividere una
song senza doverne allegare anche la libreria pattern, o per ispezionare/
modificare a mano ogni singolo evento senza l'indirezione dei riferimenti.

Entrambe le operazioni agiscono sull'intero progetto, chiedono conferma
prima di applicarsi, e vengono eseguite in background con una barra di
progresso: l'interfaccia resta reattiva e l'operazione è annullabile. Il
tempo di ricerca dei blocchi ripetuti è comunque sempre limitato (per
traccia), così che anche su tracce molto lunghe la riorganizzazione non
resti mai bloccata a tempo indefinito.

**Se Espandi pattern non può farlo.** Dopo ogni pattern il testo espanso rimette lo stato di prima, e il comando controlla che il suono resti identico con lo strumento della traccia. Se per una traccia non ci riesce lo dice e non cambia niente nel brano.

### 10.3 Menu contestuale su una selezione (tasto destro)

Selezionando con il mouse una sequenza di token nell'editor (traccia,
corpo di un pattern o di un box) e facendo click con il **tasto destro**,
si apre un menu contestuale con tre voci. Nelle anteprime dei dialoghi
(Genera batteria/basso/accompagnamento/giro armonico, Suona con la
tastiera, conversione audio, libreria MIDI) il menu ha solo **▶ Play**, e
ferma prima l'eventuale ascolto dell'anteprima intera:

- **▶ Play**: riproduce solo la selezione, con lo strumento della traccia
  corrente, ricostruendo automaticamente l'ultima griglia ritmica e
  velocity attive prima della selezione (così suona come suonerebbe nel
  contesto originale, non sempre a 1/4 e velocity 80).
- **Raggruppa**: racchiude la selezione tra parentesi tonde, trasformandola
  in un gruppo `(...)` (vedi sezione 4.4); utile prima di applicarvi un
  moltiplicatore di ripetizione a mano (es. trasformare `(...)` in
  `4(...)`).
- **Trasforma in pattern...**: chiede un nome, crea un nuovo pattern
  contenente la selezione e sostituisce la selezione stessa con
  `%NomePattern` — un modo rapido per estrarre manualmente un singolo
  frammento in pattern, in alternativa alla ricerca automatica di **Estrai
  pattern dalle tracce...** (sezione 10.2).

La selezione fatta con il mouse viene sempre "agganciata" ai confini dei
token interi che tocca (non serve selezionare con precisione millimetrica);
se l'ultimo token incluso è un comando di stato senza seguito (`N:` o
`N@`), viene scartato automaticamente, così il gruppo o il pattern
risultante non termina mai "in sospeso" senza un evento sonoro.

Se la selezione contiene anche un riferimento a un pattern (`%Nome`) o a un
file MIDI (`&"Nome"`), nel menu compare **solo Play**: raggruppare o
trasformare in un nuovo pattern un'indirezione già esistente non è
consentito.

### 10.4 Rinominare un pattern

Il pulsante **Rinomina** (sotto l'elenco, nel dialogo **Componi →
Gestisci libreria pattern**) rinomina il pattern selezionato e aggiorna
automaticamente ogni riferimento `%vecchionome` già presente — sia nelle
tracce sia nel corpo degli altri pattern — al nuovo nome, così la
rinomina non spezza silenziosamente ciò che lo richiama. Il nuovo nome
deve rispettare la stessa sintassi di un riferimento a pattern (lettere,
cifre e underscore, senza spazi) e non può coincidere con quello di un
pattern già esistente.

### 10.5 Trasformare i pattern

Dopo un richiamo si scrivono funzioni, applicate da sinistra a destra: `%Tema.invert(e*5).retro+5`. Sono `.octave(n)`, `.invert(asse)`, `.step(n)`, `.augment(k)`, `.diminish(k)`, `.retro`, `.sequence(n,passo)`, `.vel(x)`, `.canon(ritardo,int,voci)`, `.thirds`, `.arpeggio(tipo,griglia)`, anche con i nomi italiani (`.inverti`, `.retrogrado`, `.progressione`...).

| Funzione | In italiano | Che cosa fa | Esempio |
| --- | --- | --- | --- |
| `.octave` | `.ottava` | Sposta di n ottave | `%Tema.octave(-1)` |
| `.invert` | `.inverti` | Inversione cromatica intorno a una nota | `%Tema.invert(e*4)` |
| `.step` | `.grado` | Trasposizione diatonica: n gradi nella scala | `%Tema.step(2)` |
| `.augment` | `.aumenta` | Durate per k | `%Tema.augment(2)` |
| `.diminish` | `.diminuisci` | Durate diviso k | `%Tema.diminish(2)` |
| `.retro` | `.retrogrado` | Dalla fine all'inizio | `%Tema.retro` |
| `.sequence` | `.progressione` | Il motivo n volte, ogni volta spostato di passo gradi | `%Motivo.sequence(3,-1)` |
| `.vel` | `.vel` | Velocity relativa (+10) o assoluta (80, mf) | `%Tema.vel(-20)` |
| `.canon` | `.canone` | Canone: copie sfasate e trasposte | `%Tema.canon('2,12)` |
| `.thirds` | `.terze` | Aggiunge la terza sotto, nella scala | `%Tema.thirds` |
| `.arpeggio` | `.arpeggio` | Gli accordi diventano arpeggi | `%Giro.arpeggio(alberti,8)` |

**Quello che un pattern scrive finisce con lui** (ST 2.12): griglia, velocity, swing e spostamento tornano come prima dopo il richiamo. I file vecchi si convertono da soli all'apertura e suonano come prima.

Fermando il mouse su un richiamo con funzioni, o con Ctrl+I, compare l'anteprima: partitura, catena passo per passo, avvisi e ▶. Con il tasto destro, o da **Componi → Trasforma...**, si apre la finestra che scrive il richiamo, in tre passi: che cosa fare, la catena (**Aggiungi alla catena** ne mette più d'una, e l'ordine si cambia), e prima e dopo, disegnati, da ascoltare con **▶ Prima** e **▶ Dopo**. `.retro` dà errore con slide, automazioni o pedale; `.augment` e `.diminish` accettano numeri maggiori di 0, purché nessuna durata scenda sotto `'128`.

`$arp` è l'accordo **rullato** (le note restano tenute); `.arpeggio` e `arp=tipo,griglia` ... `arp=off` fanno l'accordo **spezzato**. Tasto destro su un accordo: **Arpeggia...**.

**Congela la trasformazione** (tasto destro sul richiamo, pulsante nell'anteprima, **Scrivi le note** nella finestra Trasforma) scrive le note per esteso, per ritoccarle a mano: vale anche per un accordo con `.arpeggio` e per un tratto `arp=`. Il suono resta identico: se non può, lo dice e non congela. Sopra le note scrive un commento con il richiamo di partenza (si toglie da **Componi → Congela con il commento d'origine**); **Traccia → Congela tutte le trasformazioni** lo fa per tutta la traccia.

## 11. Libreria MIDI (&"Nome")

Nella cartella `midi/` (accanto al programma, vuota alla prima
installazione: la libreria è tua) puoi conservare brevi frasi musicali come
file `.mid`, organizzate anche in sottocartelle per categoria (genere,
artista, strumento...), ad esempio:

```
soundtext/
├── midi/
│   ├── Guitar/
│   │   └── Intro.mid
│   ├── Blues/
│   │   └── shuffle.mid
│   ├── Drums/
│   └── Bass/
└── songs/
    └── i_tuoi_progetti.st
```

Un riferimento `&"Nome"` cerca **ricorsivamente in tutte le sottocartelle**:

```
Guitar:
  &"Intro" &"Intro" %GtrArp
```

se hai un file `midi/Guitar/Intro.mid`, lo trova automaticamente (o
qualunque altra sottocartella contenga un file `Intro.mid`), senza indicare
il percorso.

**Percorsi qualificati:** se lo stesso nome esiste in più sottocartelle, il
riferimento è ambiguo e la validazione lo segnala, indicando le alternative
trovate; per risolverlo basta qualificare il percorso:

```
&"Blues/bass_line"      -> usa specificamente midi/Blues/bass_line.mid
```

**Ripetizione** (come per i pattern):

```
2&"bass_line"            -> ripete il riferimento due volte
```

**Trasposizione:** come per i pattern, un numero dopo il nome trasporta il
file di quel numero di semitoni: `&"Intro"+7` lo suona una quinta sopra,
`&"Intro"-12` un'ottava sotto, `2&"Intro"+2` due volte, due semitoni sopra
(sezione 4.11). Il nome sta fra le virgolette, quindi trattini e spazi
non danno problemi: `&"Blues/bass-line"-2` è `Blues/bass-line` due
semitoni sotto (sezione 9.4).

Gestione dalla GUI: menu **Componi → Gestisci libreria MIDI**. Da lì
puoi importare un file `.mid` esistente (anche indicando una sottocartella
di destinazione), rinominarlo/spostarlo, eliminarlo, ascoltarlo con
**▶ Ascolta** (riproduce il file .mid così com'è, con
tutti i suoi canali), o vederne le note (il canale che ne ha di più). Con
**Modifica come testo** le correggi, e **Salva nel file MIDI** riscrive il
file, con lo strumento scelto lì accanto.
Quando rinomini o sposti un file e il brano aperto lo richiama, il
programma propone di aggiornare i richiami `&"Nome"` (anche nei box e nei
pattern), tenendo moltiplicatore e trasposizione.

Nota: `&"Nome"` importa solo il canale più significativo del file MIDI (in
genere quello con più note); per un import multitraccia completo usa invece
**Progetto → Importa → MIDI...**, che crea una traccia per ciascun canale.

### 11.1 Cartella dei brani (songs/)

I dialoghi **Apri progetto** e **Salva con nome** si aprono per default sulla
cartella `songs/` (accanto al programma): è il posto pensato per le tue
composizioni, distinto da `examples/`, che contiene invece i progetti
dimostrativi delle funzionalità del programma.

## 12. Percussioni

36 identificatori fissi, mappati sul General MIDI Drum Map (canale 10) e
senza supporto alle ottave. Corrispondono, nell'ordine, ai tasti usati in "Suona con la tastiera"
(sezione 23): riga numerica (1-9, poi 0 ' ì), riga Q, riga A.

- Kit base (riga numerica): `kick`, `snare`, `hihat`, `hihat_open`,
  `tom1`, `tom2`, `floor`, `crash`, `ride`, `kick2`, `rimshot`, `clap`.
- Altri tom/piatti/hi-hat (riga Q): `snare2`, `hihat_pedal`,
  `tom_lowmid`, `tom_hi`, `tom_highfloor`, `china`, `ride_bell`,
  `tambourine`, `splash`, `cowbell`, `crash2`, `ride2`.
- Percussioni latine (riga A): `bongo_hi`, `bongo_low`, `conga_mute`,
  `conga_open`, `conga_low`, `timbale_hi`, `timbale_low`, `cabasa`,
  `maracas`, `claves`, `woodblock_hi`, `woodblock_low`.

**Abbreviazioni** (ST 2.13). Ogni nome si può scrivere più corto, dovunque vale il nome lungo (tracce, pattern, blocchi
`[bd hh]`): `bd` o `kk` per `kick`, `sn` o `sd` per `snare`, `hh` per `hihat`, `oh` per `hihat_open`, `cr` per `crash`, `rd` per
`ride`, `ht` `t1` `mt` `t2` `ft` per i tom, `cp` per `clap`, `cow` per `cowbell`, e così via (53 in tutto, l'elenco è nella
specifica). Nessuna è una lettera sola né si legge come una nota: `cb`, `ab`, `eb`... restano bemolli. I nomi lunghi restano
validi. Nel menu Componi, **Percussioni con le abbreviazioni** e **Percussioni con i nomi lunghi** riscrivono la selezione o
tutto il brano; in Opzioni, «Abbreviazioni nelle percussioni generate» fa scrivere le abbreviazioni ai generatori (spento di
partenza). L'autocompletamento le propone con il nome lungo accanto (`hh — hihat`) e la lettura a voce dice sempre il nome
intero.

## 13. La specifica e la libreria ST-language

La notazione ha una **specifica formale pubblica**:
[docs/spec/ST-language.it.md](https://github.com/openssound/st-language/blob/main/docs/spec/ST-language.it.md) (in inglese
[ST-language.md](https://github.com/openssound/st-language/blob/main/docs/spec/ST-language.md)), con licenza **CC BY 4.0** (si può
copiare, tradurre e adattare citando la fonte). Descrive la grammatica
completa, come il testo diventa note nel tempo, gli errori e gli avvisi, il
formato dei file `.st` e la corrispondenza con il MIDI, con una **suite di
conformità** ([`docs/spec/conformance/`](https://github.com/openssound/st-language/tree/main/docs/spec/conformance)): i casi di prova che un altro
programma deve superare per leggere ST-language come SoundText.

Il motore della notazione è anche una **libreria Python autonoma**,
`st_language`, senza dipendenze esterne: è la stessa che usa SoundText,
quindi i due danno sempre lo stesso risultato. Si installa con
`pip install st-language` e offre dei comandi da terminale:

```
st-language check brano.st           # errori e avvisi (battute, testo cantato)
st-language midi brano.st -o brano.mid
st-language musicxml brano.st        # partitura brano.musicxml
st-language events brano.st          # gli eventi in JSON
echo "4: c d e f | 2g 2g" | st2mid - -o melodia.mid --instrument Trumpet
```

Un file senza intestazioni di traccia è un brano di una traccia sola
(`--instrument` ne sceglie lo strumento). Da Python: `import st_language as
st`, poi `st.parse(testo)`, `st.validate(testo)`, `st.check(testo)`,
`st.load_song("brano.st")`, `st.to_midi(brano, "brano.mid")`. Così i brani
scritti in ST si possono controllare ed esportare anche senza aprire
SoundText (per esempio da uno script, o in un repository di canzoni).

---

# Parte 3 — Organizzare il brano

## 14. Tracce e strumenti

- **Aggiungi traccia**: pulsante **+ Aggiungi traccia** (sotto l'ultima
  testata, sia nella vista Struttura brano sia nella vista Testo) o
  menu **Traccia → Aggiungi**. Il pulsante apre un menu con:
  - **Traccia con strumento...** (Ctrl+T) e **Traccia audio...**;
  - **Genera una traccia**: **Batteria**, **Giro armonico**, **Basso dagli
    accordi**, **Accompagnamento o riff** (per l'ultimo si sceglie lo
    strumento: polifonico = accompagnamento, monofonico = riff/melodia).
    Si apre il dialogo del generatore e la traccia viene creata solo se lo
    confermi, già riempita (un box nella vista Struttura, testo nella vista
    Testo). Basso e accompagnamento seguono gli accordi di un'altra traccia:
    finché il brano non ne ha restano disattivati, con il motivo scritto
    accanto;
  - **Traccia da un file MIDI...**: un canale di un file MIDI diventa una
    nuova traccia, con lo strumento riconosciuto nel file.
- **Azioni su una traccia** (genera, suona con la tastiera, importa MIDI o
  audio, nome e strumento, esporta MIDI, rimuovi): menu **⋯** sulla testata
  della traccia (in entrambe le viste), oppure tasto destro sulla testata;
  restano anche nel menu
  **Traccia**.
- **Rinomina / cambia strumento**: **⋯ → Nome e strumento...**, oppure
  doppio click sulla testata della traccia.
- **Mandolino**: scrivi `Mandolino:` (o `Traccia Tremolo [Mandolino]:`). Non è fra i 128 suoni General MIDI: SoundText usa quello
  di MuseScore General e di FluidR3; con un altro SoundFont suona la chitarra acustica. Sul telefono è nella «Base di suoni» e in
  «Tutti gli strumenti».
- **Strumenti personalizzati**: menu **Suoni → Gestisci strumenti**.
  Lo strumento si sceglie **per nome** da un elenco General MIDI completo,
  raggruppato per famiglia (Pianoforti, Chitarre, Bassi, Ottoni, Ance...) e
  ricercabile digitando (es. "sax", "organ"): non serve conoscere il numero
  di programma. Scegliendo un suono vengono precompilati automaticamente
  ottava, estensione e stile di voicing più adatti (es. i bassi diventano
  `root_fifth`, gli ottoni `monophonic`), sempre modificabili a mano.
  Per uno strumento percussivo, spunta **È una batteria: scegli fra i kit**.
  In **Estensione e accordi** si cambiano ottava predefinita,
  estensione (nota MIDI minima e massima suonabile) e stile di voicing per
  gli accordi:
  - `spread`: distribuisce tutte le note dell'accordo (adatto a piano/chitarra)
  - `root_fifth`: solo fondamentale (+ quinta se presente), adatto al basso
  - `monophonic`: solo la fondamentale, per strumenti melodici monofonici
  - `root_only`: solo la fondamentale
- **SoundFont per singolo strumento**: da **Suoni → Gestisci
  strumenti...** puoi anche assegnare un file `.sf2` diverso da quello
  predefinito a un singolo strumento (predefinito o personalizzato) — vedi
  sezione 17.2 più sotto.

### 14.1 Caricamento automatico degli strumenti personalizzati

Quando salvi un progetto che usa uno o più strumenti personalizzati, la
loro definizione (program GM, ottava, estensione, voicing...) viene
**incorporata direttamente nel file `.st`**, in un blocco `Strumento
Nome:` scritto prima dei pattern e delle tracce. Così, se apri quel
progetto su un'altra installazione (o dopo aver ripulito la tua
configurazione locale) e lo strumento non è ancora disponibile, viene
**registrato automaticamente** al volo, e la traccia che lo usa non va
persa. Il programma mostra un avviso con l'elenco degli strumenti caricati
in questo modo.

Se sul sistema esiste già uno strumento con lo stesso nome, la
definizione incorporata nel file **non lo sovrascrive** nell'elenco degli
strumenti (le tue modifiche fatte a mano restano), ma **per le tracce di
quel brano vale la definizione del file**: un brano suona sempre come è
scritto, anche se prima hai aperto un altro brano che definisce in modo
diverso uno strumento con lo stesso nome (per esempio "Archi" o "Viole").

Questo vale anche per le tracce rinominate con **Modifica nome/strumento**:
se il nome della traccia non coincide più con lo strumento (es. una
traccia "Guitar 1" rinominata in "SoloRinominato" e passata a un altro
strumento), il file usa automaticamente un'intestazione esplicita
(`Traccia SoloRinominato [Bass]:`) invece della forma abbreviata, così che
niente vada perso al salvataggio.

Lo strumento fra parentesi quadre si può scrivere anche in italiano,
francese o spagnolo: `Traccia Melodia [Flauto]:`, `[Basso]`,
`[Violoncelle]`, `[Batería]` prendono il loro strumento, con la sua ottava
di base, la sua estensione e il suo modo di suonare gli accordi. Un nome che
non si riconosce (`[Flautoo]`) suona come **pianoforte** e la traccia lo
segnala in ambra: nella testata (il perché nel tooltip) e nella riga della
sintassi sotto l'editor, con il nome noto più simile ("Forse intendevi
«flauto»?"). Un clic su quella riga, o **Usa «Flauto»** nel menu ⋯ della
traccia (nella colonna della vista Testo e nella vista Struttura brano),
corregge lo strumento. Un nome sconosciuto non viene salvato fra
gli strumenti personalizzati, così l'avviso torna a ogni apertura finché
non lo correggi.

Le versioni precedenti salvavano questi nomi come pianoforti (o, per
`Basso`, come fagotti). Alla prima apertura SoundText li cerca fra i tuoi
strumenti personalizzati e chiede, uno per uno, se aggiornarli: un
pianoforte chiamato "Flauto" potresti averlo voluto tu. La risposta vale
anche per i brani salvati che incorporano lo strumento vecchio, e non viene
chiesta di nuovo. Attenzione: con lo strumento giusto cambia anche
l'ottava di base, quindi le note scritte senza ottava possono suonare
un'ottava o due più in alto o in basso di prima.

## 15. Struttura brano (vista a box)

Un modo alternativo all'editor di testo lineare per lavorare sulla
**struttura** del brano (intro/verse/chorus/assolo...) invece che nota per
nota: ogni traccia diventa una riga su un unico asse del tempo condiviso,
e il suo contenuto è suddiviso in **box** — rettangoli trascinabili
orizzontalmente, ciascuno autosufficiente come il corpo di un pattern
(sezione 10), con un proprio nome e una propria posizione nel tempo. Il
contenuto effettivo di ogni traccia (`Track.text`, quello che
playback/export/validazione leggono davvero) resta sempre ricalcolato
automaticamente dalla sequenza dei suoi box: lavorare a box non è "un
altro formato", è solo un modo diverso di scrivere lo stesso testo.

**Attivazione**: pulsanti **Struttura** / **Testo** nella barra dei
comandi (il terzo, **Partitura**, mostra la traccia selezionata su
pentagramma al posto del testo: vedi 27.2), oppure menu **Vista → Struttura brano (a box)** (scorciatoia
`Ctrl+Shift+B`): alternano questa vista e l'editor di testo lineare
classico. È la vista con cui SoundText si apre di default.

Il colore di ogni box (e della striscia a sinistra della testata della
traccia) riflette la famiglia dello strumento (basso, chitarra, fiati,
ecc.), la stessa convenzione usata altrove nell'app (es. sezione 14). Le
testate contengono anche il mixer della traccia (vedi sezione 18).

Dentro ogni box si vedono le **note** in miniatura: trattini alla loro
altezza per melodie e accordi, una riga per suono per la batteria; il nome
sta nella striscia in alto. Le stanghette delle battute passano dietro i
box. Il **righello** ha due fasce: sopra i numeri di battuta, sotto le
**sezioni** del brano (Introduzione, Strofa, Ritornello...), ricavate dai
box che cominciano insieme su più tracce; un clic su una sezione porta la
testina al suo inizio. **Vista → Altezza delle tracce** (o
**Ctrl+Maiusc+rotellina**) rende le righe più alte, per leggere meglio le
note.

### Creare un box

Doppio click su un punto vuoto di una riga apre l'editor di un nuovo box
in quella posizione (stessa finestra di modifica descritta sotto). Il
tasto destro su un punto vuoto offre in più:

- **Nuovo box da tastiera qui** / **Nuovo box da audio qui** / **Importa
  MIDI qui**: stessi flussi di "Suona con la tastiera"/"Importa
  audio"/"Importa MIDI" della sezione traccia (sezioni 26, 25, 23),
  ma il risultato diventa un nuovo box invece di sostituire tutta la
  traccia.
- **Genera batteria in questa traccia...** / **Genera basso da accordi in
  questa traccia...** (sezione 16): visibili solo se lo strumento della
  traccia è rispettivamente percussivo o un basso; il box generato viene
  accodato subito dopo l'ultimo box già presente.
- **Incolla qui**: solo se è stato prima tagliato o copiato un box (vedi
  sotto).
- **Importa da .box...**: carica un box salvato in precedenza (vedi più
  sotto "Esportare/importare un singolo box").

Le stesse azioni "Genera batteria/basso" sono raggiungibili anche col
tasto destro sull'etichetta della traccia a sinistra.

### Spostare, selezionare, modificare

- **Trascinare** un box lo riposiziona nel tempo sulla STESSA traccia
  (per spostarlo su un'altra traccia si usa taglia/incolla, non il
  trascinamento): la posizione si aggancia sempre al beat intero più
  vicino, e una linea guida verticale attraversa tutte le tracce durante
  il trascinamento per allineare a vista box di tracce diverse. Se il
  punto scelto si sovrappone a un altro box della stessa traccia, si
  aggancia automaticamente al bordo libero più vicino invece di
  sovrapporsi.
- **Click singolo** seleziona un box (bordo evidenziato in colore
  d'accento) senza spostarlo, anche se il box non era già su un beat
  intero (es. dopo una tuplet, sezione 4.5): un piccolo movimento
  involontario del mouse tra la pressione e il rilascio non conta come
  trascinamento.
- **Doppio click** su un box apre l'editor dedicato del suo contenuto
  (stesso editor di testo con evidenziazione sintattica, autocompletamento
  e Play/Stop di anteprima usato per i pattern, sezione 10) con nome e
  testo del box, validati prima di poter confermare.

- Nell'editor del box, la casella **Espandi i pattern** (visibile solo se
  il box usa dei `%Nome`) mostra il contenuto dei pattern al posto dei
  richiami, in sola lettura: con Play si vede evidenziata la nota che
  suona anche dentro i pattern. Togliendo la spunta tornano i `%Nome`.
- La stessa casella c'è anche nell'editor di testo della traccia, accanto
  al suo nome (visibile solo se la traccia usa dei `%Nome`): mostra la
  traccia con il contenuto dei pattern, in sola lettura, finché non si
  toglie la spunta; durante la riproduzione evidenzia la nota che suona
  anche dentro i pattern.
- **Doppio click su un `%Nome`** (nell'editor di testo o in quello del
  box) apre la libreria dei pattern già su quel pattern, con lo strumento
  della traccia in "Ascolta con:".

### Menu tasto destro su un box

- **▶ Play** / **■ Stop**: riproduce (o ferma) l'anteprima del contenuto
  del box con lo strumento della sua traccia — motore di anteprima
  dedicato, indipendente dal trasporto principale F5/F6. Se il box usa
  un'ancora `bar=N`, l'anteprima lo suona dal suo punto del brano, così
  l'ancora porta alla battuta giusta (lo stesso vale per **▶ Play** su una
  selezione).
- **Trasponi...**: trasposizione per semitoni di tutto il contenuto del
  box. I richiami a pattern e file MIDI si trasportano con il suffisso:
  `%Giro` diventa `%Giro+2`, `&"Riff"+1` diventa `&"Riff"+3` (il pattern
  resta com'è, perché lo possono usare anche altri).
- **Riarmonizza...** (box di soli accordi): lo stesso arricchimento del
  giro armonico generato, applicato a un giro già scritto. Il cursore
  **Quanto ricco** va da 0 (il giro com'è) a settime e none, dominanti
  secondarie e II-V verso l'accordo dopo, sostituti di tritono e iv minore;
  **Altra versione** ne propone un'altra. Durate e pause restano, gli
  accordi che non cambiano restano scritti com'erano.
- **Armonizza la melodia...** (box con una melodia, o clip audio con una
  parte a una voce): propone gli accordi in tre versioni, **Semplice** (I,
  IV, V), **Diatonica** (tutti i gradi della tonalità) e **Ricca**
  (settime, dominanti secondarie; **Altra versione** ne propone un'altra),
  uno per battuta o per mezza battuta, nella tonalità riconosciuta dalla
  melodia (modificabile). Gli accordi vanno in una traccia nuova "Accordi
  di Nome", con un box dove comincia la melodia; da lì si possono generare
  basso e accompagnamento.
- **Rinomina...**
- **Duplica**: crea una copia sulla stessa traccia, subito dopo la fine
  del box originale (o nel primo spazio libero disponibile da lì).
- **Taglia** / **Copia** / **Incolla qui**: gli appunti valgono anche tra
  tracce diverse (è così che si sposta un box su un'altra traccia).
- **Esporta come .box...** / **Importa da .box...** (sul punto vuoto):
  vedi sotto.
- **Esporta come WAV...**: il solo box in un WAV, come si sente in Solo
  con la sua traccia (strumento, effetti, volume e pan), lungo esattamente
  quanto il box: la coda dopo la fine si taglia con una breve dissolvenza.
  Il WAV porta scritto il suo tempo: importato in un altro brano ne segue
  il tempo (vedi le tracce audio, Tempo).
- **Elimina**.

### Annulla/Ripeti (Ctrl+Z / Ctrl+Y)

Ogni azione che modifica i box di una traccia — spostare, creare (in
qualunque modo), modificare, trasporre, rinominare, duplicare,
tagliare/eliminare, incollare, importare da `.box` — è annullabile con
`Ctrl+Z` e ripetibile con `Ctrl+Y`, come ogni altra modifica al progetto
(vedi **1.2 Annulla/Ripeti**). Selezionare o riprodurre un box non genera
invece nulla da annullare.

### Ascoltare solo il box selezionato

C'è un solo trasporto: **Play/Stop** nella barra dei comandi suonano il
brano intero. Per ascoltare solo il box selezionato (clic su un box per
selezionarlo): **Shift+Spazio**, oppure **Riproduzione → Ascolta il box
selezionato**, oppure tasto destro sul box → **▶ Play**. Premuto di nuovo
durante l'ascolto mette in pausa; ancora una volta riprende dal punto di
interruzione, se nel frattempo non hai selezionato un box diverso (in quel
caso riparte da capo su quello nuovo). **Stop** ferma anche l'ascolto del
box, e avviare il brano con **Play** lo interrompe: si sente sempre una cosa
alla volta. Shift+Spazio vale nella vista Struttura: nell'editor di testo
resta un normale spazio.

### Suggerimenti

Sopra le testate delle tracce, **? Come si usa** riassume i comandi della
vista (passandoci sopra col mouse, o cliccando). Le righe ancora vuote
mostrano in grigio cosa si può fare: creare un box, importare o registrare
audio (tracce audio), oppure che la traccia è scritta a testo libero.

### La testina di riproduzione

Durante l'esecuzione dell'intero brano (trasporto principale, sezione
12), una linea verticale attraversa tutte le tracce seguendo il punto in
esecuzione, e il canvas scorre in orizzontale quanto basta per tenerla
sempre visibile — indipendentemente da quale box sia selezionato.

### Esportare/importare un singolo box

**Esporta come .box...** (menu di un box) salva il suo contenuto in un
file di testo leggibile a mano (stesso stile del formato `.st`, sezione
11, ma a blocco singolo) nella cartella `songs/` (sezione 11.1).
**Importa da .box...** (menu di un punto vuoto) lo ricarica come nuovo
box in qualunque punto/traccia — utile per riusare una sezione (es. un
ritornello) tra progetti diversi.

### Conversione automatica in box

Importando un intero file MIDI o convertendo audio in una traccia già a
box, il testo risultante viene automaticamente suddiviso in più box dove
compare una pausa continua di più di 3 beat, invece di restare un unico
grande box — così il contenuto è subito organizzato in modo leggibile
anche per un file lungo, senza bisogno di risistemarlo a mano.

Per un progetto scritto tutto come testo libero c'è il menu **Componi →
Converti le tracce in box**: con un click ogni traccia senza box viene
divisa allo stesso modo. Prima di applicare la conversione SoundText
controlla, traccia per traccia, che il brano suoni esattamente come prima.
Se dividerla perderebbe qualcosa (un `vol=` o un `ccN=` nella pausa fra due
box, una rampa a cavallo, un cambio di tempo), la traccia diventa un unico
box con tutto il suo testo; lo stesso se non ha pause lunghe. Il
riepilogo elenca le tracce rimaste in un box solo. Si torna indietro con
Annulla (Ctrl+Z).

### Tracce in testo libero

Una traccia senza box (testo libero) nella vista Struttura brano non mostra
nulla: **Modifica testo libero...**, ultima voce del menu del tasto destro
sul suo nome, apre il suo testo intero nello stesso editor dei box
(evidenziazione, Play, Play della selezione), senza uscire dalla vista. La
modifica si annulla con Ctrl+Z.

**Converti in testo libero...** (al suo posto, per una traccia che ha già
dei box) riporta
quella traccia a un editor di testo lineare unico: il contenuto musicale non
cambia, cambia solo il modo di editarlo. È irreversibile solo nel senso che
non tornerà automaticamente a essere suddivisa in box: il testo resta
comunque libero di essere ri-suddiviso a mano.

## 16. Genera batteria/basso (senza IA)

Generazione di una linea di batteria o basso senza modelli/download/GPU:
algoritmica, basata su una piccola libreria di pattern per genere (batteria)
e sulla lettura degli accordi già scritti in un'altra traccia (basso).
Istantanea e senza dipendenze pesanti.

**La finestra** è la stessa per batteria, basso, accompagnamento, riff, giro armonico e melodia dal testo, in tre passi:
**1. Da che cosa nasce** (gli accordi, le battute), **2. Come suona** (stile, intensità, variabilità) e **3. Il risultato**.
Le altre scelte stanno in **Altre regolazioni ▸**: il pulsante dice, anche da chiuso, quante ne hai cambiate.
Il risultato si vede disegnato: le note, o i colpi di batteria su tre righe (piatti, rullante, cassa). Nel giro armonico ogni
accordo è un pulsante: un clic propone gli accordi della tonalità, o te ne fa scrivere un altro. **Modifica come testo** mostra
la notazione al posto del disegno. La finestra ricorda se l'hai lasciata con le regolazioni aperte o con il testo in vista.

**Variabilità** (in entrambi i dialoghi): un cursore da 0% a 100% (predefinito
35%) decide quanto si allontana il risultato dal disegno di base dello stile.
A 0% lo stesso stile dà sempre lo stesso testo; più in alto il generatore
aggiunge variazioni:
- **Batteria**: rullanti fantasma a volume basso e cassa in più (solo negli
  spazi vuoti: i colpi del disegno restano al loro posto), colpi di
  charleston/ride che saltano, velocity leggermente diverse a ogni battuta,
  fill a metà battuta o sull'ultimo beat invece che sempre completi.
  Molti stili hanno anche **giri alternativi** (es. il rock con la cassa
  sincopata, il reggae «steppers», il funk con un'altra cassa): all'inizio
  di ogni gruppo di battute il giro può passare a uno di questi, e i fill si
  scelgono fra quello dello stile e alcuni fill generici (rullata di
  rullante, discesa sui tom, colpi all'unisono...).
- **Basso**: il trattamento alternativo (note di avvicinamento, terza e
  settima) scatta anche fuori dal ritmo di «Variazione ogni N accordi»; le
  note dopo la prima di un accordo possono allungarsi, tacere o salire
  d'ottava. La prima nota di ogni accordo (la fondamentale) non cambia mai, e
  la durata dell'accordo resta identica. Ogni tanto una battuta usa un
  **disegno alternativo** dello stile (es. le ottave in sincope, il two-feel
  con la quinta anticipata): la scelta si fa battuta per battuta, quindi
  anche un accordo lungo (le 4 battute di tonica del blues) cambia ritmo al
  suo interno. Vale anche per accompagnamento e riff.
  La variabilità non solo toglie ma **aggiunge**:
  - **note di passaggio** (basso e riff): a fine accordo una nota che porta
    alla fondamentale del successivo — mezzo tono sotto o sopra, un tono
    sotto o la sua quinta. Se l'ultima nota è lunga, la nota di passaggio si
    aggiunge nel suo ultimo tempo; altrimenti ne prende il posto;
  - **anticipi sincopati** (basso, accompagnamento e riff sulle griglie a
    ottavi o terzine): la prima nota o il primo accordo del giro successivo
    arriva un ottavo prima, legato oltre il cambio d'accordo, come nel pop,
    nel rock e nel latin. Per questo la fondamentale può iniziare un ottavo
    prima della battuta invece che sul primo tempo.
  Con l'intensità **Leggera** niente note di passaggio né anticipi.

**Intensità** (batteria, basso, accompagnamento e riff): come deve «pesare»
la parte nel brano.
- **Leggera (strofa, intro)**: meno colpi e meno note — la batteria toglie i
  colpi di charleston/ride in levare e le note fantasma e suona più piano;
  basso e accompagnamento tengono solo gli attacchi sul 1 e sul 3 (le note
  rimaste durano di più).
- **Normale**: il disegno dello stile così com'è.
- **Piena (ritornello)**: la batteria passa dal charleston al ride, suona più
  forte e apre ogni gruppo di battute con un crash; gli accordi
  dell'accompagnamento prendono anche l'ottava sopra e il basso sale d'ottava
  sull'ultimo attacco di ogni accordo.
- **In crescendo**: leggera nel primo terzo della parte, normale nel secondo,
  piena nell'ultimo — utile per un bridge o un pre-ritornello.

Il pulsante **🎲 Nuova variazione** estrae una variazione diversa con gli
stessi controlli. La variazione è legata a un «seme» che resta fisso finché non
lo premi: cambiare stile, battute o ottava non la fa «saltare», e a parità di
controlli il testo è riproducibile. Il testo generato si può comunque
modificare a mano nell'anteprima prima di confermare.

**Preset e dettagli della variabilità.** Accanto al cursore, un menu con tre
preset:
- **Fedele**: 15%, soprattutto dinamica, poche note e ritmi cambiati;
- **Musicista** (predefinito): 35%, variazioni come quelle di un turnista;
- **Creativo**: 75%, molte variazioni, per cercare idee.

Il menu mostra «Personalizzata» quando i valori non corrispondono a un
preset. In **Altre regolazioni ▸** tre cursori dicono quanta parte della
variabilità va a ciascun aspetto (100% = tutta):
- **Ritmo**: giri e ritmi alternativi, fill, anticipi, note o colpi che
  saltano, si allungano o si aggiungono (la cassa extra della batteria);
- **Note e armonia**: varianti del disegno, note di passaggio, salti
  d'ottava, i rullanti fantasma della batteria; nel giro armonico i colori
  e le sostituzioni degli accordi (è l'unico aspetto del giro armonico);
- **Dinamica**: velocity diverse colpo per colpo e nota per nota. Per basso,
  accompagnamento e riff la dinamica aggiunge le velocity (`N@`), più forti
  sul primo tempo della battuta e più deboli sui levare; a 0% le note non ne
  hanno, come prima.

Per esempio, con la variabilità al 60% e Ritmo e Note a 0% le note restano
quelle del disegno e cambia solo come vengono suonate.

**Rigenera solo alcune battute.** Sotto l'anteprima: «Rigenera solo le
battute da N a M» (le scegli anche cliccando o trascinando sul disegno) e **🎲 Rigenera queste** estraggono una nuova variazione
solo per quelle battute, tenendo le altre come sono. Si può ripetere su
battute diverse; i ritocchi restano anche cambiando gli altri controlli
(stile, intensità...), **↺ Annulla ritocchi** li toglie e **🎲 Nuova
variazione** rigenera tutto da capo. Il taglio non spezza mai una nota: se
una nota attraversa l'inizio o la fine del tratto (un anticipo, un accordo
lungo) il tratto si allarga fino a comprenderla. Con la variabilità a 0% il
pulsante è disattivato (il risultato sarebbe identico).

Tutti i generatori di **Componi → Genera nella traccia selezionata** accodano
il risultato a quel che la traccia ha già: in modalità Testo alla fine del
suo testo; nella vista Struttura brano come un box nuovo dopo l'ultimo
(Groove, Basso, Giro, Accompagnamento o Riff), e un testo libero già scritto
diventa a sua volta un box.

**Componi → Genera nella traccia selezionata → Batteria...** (richiede una traccia
percussiva selezionata):
- **Stile**: il dialogo propone gli stili scritti per la metrica del
  progetto. In 4/4: Rock, Funk, Four-on-the-floor (disco), Reggae (one drop),
  Punk, Soul (Motown), Bossa nova, Rock'n'roll, Shuffle (blues), Swing
  (jazz), Hip-hop (boom bap), Half-time, Metal (doppia cassa), Country
  (train beat), Samba, Cha-cha-cha e Marcia; in 3/4: Valzer e Valzer jazz;
  in 5/4: Rock in 5/4 (3+2) e Jazz in 5/4 (terzine); in 6/8: Ballata e
  Afro-cubano; in 7/8: Rock in 7/8 (2+2+3) e Balcanico in 7/8 (3+2+2); in
  12/8: Slow blues e Slow rock anni '50. Gli stili in 7/8 usano la griglia a
  ottavi (`8:`). Ogni
  stile porta con sé la sua griglia ritmica: la maggior parte usa i
  sedicesimi (`16:`), Shuffle e Swing le terzine di ottavo (`8T:`), che è ciò
  che ne produce il caratteristico "dondolo". Non c'è un selettore di
  griglia nel dialogo: un giro è scritto per una griglia precisa e non si
  può riadattare a un'altra senza cambiarne il ritmo. In 6/8 e 12/8 la
  griglia è a ottavi (`8:`). Nota: gli strumenti che suonano nello stesso istante condividono la
  velocity (limite della notazione a blocchi `[...]`).
- **▶ Ascolta**, che mentre suona diventa **■ Ferma**: riproduce l'anteprima così com'è scritta (anche
  dopo una tua modifica a mano) prima di confermare. Con **Con le altre
  tracce** spuntato la senti insieme al resto del progetto (i Mute restano
  rispettati, il Solo no; il contenuto attuale della traccia di destinazione
  non viene suonato); senza spunta suona da sola. Mentre suona, nell'anteprima
  è evidenziato il punto che stai ascoltando (se modifichi il testo durante
  l'ascolto, l'evidenziazione si sospende fino al prossimo Ascolta). Metti nel brano,
  Annulla o la chiusura della finestra fermano l'ascolto. Vale anche per
  **Genera basso**, **Genera accompagnamento/riff** e **Genera giro
  armonico**.
- **Battute**: quante generarne.
- **Fill ogni N battute**: ogni N battute inserisce un fill (con un
  crash di rientro alla battuta successiva) invece di ripetere identico il
  giro base — 0 disattiva i fill. Non inserisce mai un fill
  sull'ultima battuta generata (chiude sempre sul giro base).
- **Fill a frasi** (spuntato di default): come un batterista vero, alla fine
  di ogni gruppo di N battute fa un fill **piccolo** (solo l'ultimo beat) e
  alla fine di ogni frase di 2×N battute un fill **completo**. Senza spunta
  i fill sono tutti completi.
- **Finale sull'ultima battuta**: l'ultima battuta diventa un colpo di
  chiusura (crash e cassa sul primo tempo, poi silenzio), per terminare il
  brano o la sezione.
- **Fill alla fine delle sezioni** (spuntato quando le altre tracce hanno
  dei box): un fill completo nell'ultima battuta prima di ogni box delle
  altre tracce (Strofa, Ritornello...) nella Struttura brano, e il crash
  quando la sezione nuova comincia, oltre ai fill ogni N battute.
- **Segui la ripresa** (c'è quando il brano ha una traccia audio con delle
  clip): SoundText ascolta il groove della ripresa (per ogni sedicesimo
  della battuta, quanto spesso e quanto forte c'è un colpo) e mette la
  cassa anche sui suoi accenti forti e ricorrenti, lasciando il rullante
  dov'è. Il tempo è quello del brano: per una ripresa suonata libera usa
  prima **Ricava il tempo dalla ripresa...** sulla clip. Le battute
  proposte coprono anche le clip audio.
- **Intensità**: vedi sopra.

**Componi → Genera nella traccia selezionata → Giro armonico...** (richiede uno
strumento polifonico: pianoforte, chitarra, organo, pad...): scrive una
progressione di accordi come simboli (`Am7`, `G`...), che il motore voca da
solo per lo strumento della traccia. È il punto di partenza quando il brano
non ha ancora accordi: basso, accompagnamento e riff hanno bisogno di una
traccia di accordi da seguire. Nella vista Struttura brano la voce compare
nel menu del tasto destro di una traccia polifonica finché nessun'altra
traccia del brano contiene accordi: la traccia che il giro ce l'ha già
continua a proporlo, e ogni nuovo giro va in un box dopo l'ultimo (come per
**Genera basso**). Al contrario, **Genera accompagnamento** e
**Genera riff/melodia** compaiono solo quando un'altra traccia ne contiene
(dal menu Componi, senza accordi, un messaggio rimanda al giro armonico).
- **Tonalità**: parte da quella del progetto; se il progetto non ne ha
  una impostata e la traccia ha già un giro, dalla tonalità del box dopo
  cui verrà messo quello nuovo (riconosciuta dai suoi accordi o dalle sue
  note); altrimenti da Do maggiore. Gli stili proposti sono quelli del suo modo:
  - maggiore: **Pop** (I-V-vi-IV), **Anni '50 / doo-wop** (I-vi-IV-V),
    **Rock** (I-IV-I-V), **Canone di Pachelbel**, **Blues 12 battute**,
    **Jazz II-V-I**, **Turnaround jazz** (I-vi-ii-V), **Tre accordi**
    (I-IV-V-I), **Ballata** (I-iii-IV-V), **J-pop / royal road**
    (IV-V-iii-vi-ii-V-I), **Rock misolidio** (I-bVII-IV-I), **Gospel**
    (I-I7-IV-iv), **Circolo delle quinte**, **Rhythm changes**, **Blues
    jazz 12 battute**;
  - minore: **Pop minore** (i-VI-III-VII), **Cadenza andalusa**
    (i-VII-VI-V), **Rock minore** (i-VII-VI-VII), **Cadenza minore**
    (i-iv-i-V7), **Jazz II-V-I minore**, **Blues minore 12 battute**,
    **Minore semplice** (i-iv-v-i), **Minore epico** (i-VI-VII-i), **Vamp dorico** (i7-IV7), **Line cliché** (la voce che scende
    cromatica dentro l'accordo minore), **Circolo minore**, **Frigio**
    (i-bII);
  - per l'AABA del jazz: cinque **Standard** (otto battute, con i ii-V incatenati) e
    tre **Ponti** (al IV, di dominanti, alla relativa maggiore).
  I gradi abbassati (bVII del misolidio, bII del frigio) sono scritti con i
  bemolle (`Bb` in Do, non `A#`), tranne nelle tonalità con i diesis.
- **Durata di ogni accordo**: mezza battuta, una o due (moltiplica la
  durata dello stile: nel blues alcuni accordi durano più battute).
- **Battute**: il giro si ripete fino a coprirle; **Giro intero** lo scrive
  una volta sola. Di default copre la musica già presente nelle altre tracce.
- **Variabilità**: a 0% lo stile così com'è. Più in alto:
  - gli accordi si arricchiscono (settime, none, sus) restando della
    stessa funzione;
  - **dominanti secondarie**: un accordo lungo almeno una battuta lascia la
    seconda metà alla dominante dell'accordo successivo (in Do: `A7` prima
    di `Dm`, `E7` prima di `Am`); se dura almeno due battute, la sua ultima
    battuta può diventare un **II-V** verso di esso (`Bm7b5 E7` prima di
    `Am`). L'ultimo accordo del giro non viene preparato così, a meno che
    non sia la tonica: altrimenti suonerebbe come un cambio di tonalità;
  - **sostituto di tritono**: una dominante che scende di quinta diventa
    quella a un tritono di distanza (`Db7` al posto di `G7` prima di `C`),
    mai l'accordo di tonica (il `C7` del blues resta);
  - **IV minore** (in maggiore): il IV che torna al I prende in prestito la
    iv minore (`F Fm6 C`).
  Gli accordi cromatici si scrivono in bemolle (`Db7`), tranne nelle
  tonalità con i diesis.
- **Cadenza finale** (non spuntata di default, per lasciare il giro aperto
  e pronto a ripetersi): l'ultima battuta diventa l'accordo di tonica,
  preceduto per mezza battuta da un accordo di cadenza. A 0% è sempre `V7`;
  con la variabilità può essere anche plagale (`IV`), iv minore (`Fm6`),
  «backdoor» (`Bb7`) o `V7sus4`, in minore `V7`, `iv` o `VII`. I giri che
  non partono dalla tonica (II-V-I, royal road) chiudono sempre con la
  dominante o il suo sostituto di tritono, perché è quella a stabilire la
  tonalità.

**Componi → Genera nella traccia selezionata → Basso da accordi...** (richiede
un'altra traccia nel progetto con accordi già scritti):
- **Accordi da**: quale traccia fornisce la sequenza armonica da seguire
  (le note singole/percussioni/pause in quella traccia vengono ignorate,
  solo gli accordi contano: sia scritti come simbolo, es. `Cmaj7`, sia come
  blocco `[c*4 e*4 g*4]` di almeno due note, che è come li scrive l'import
  MIDI; il blocco è riconosciuto come accordo noto, altrimenti la
  fondamentale è la nota più bassa). Una traccia fatta solo di note
  singole (melodia, arpeggi) non ha accordi da seguire.
  Anche una **traccia audio** può dare gli accordi (in elenco come
  "Nome (audio)"): una ripresa di chitarra ritmica o di pianoforte viene
  analizzata la prima volta che la scegli (qualche secondo), con lo stesso
  riconoscimento della modalità Accordi dell'import audio, e gli accordi
  di ogni clip stanno dove sta la clip. Vale anche per
  **Accompagnamento o riff** e per la melodia, che ne ricava la tonalità.
- **Stile** (ognuno scrive la sua griglia ritmica: quarti, ottavi o, per lo
  shuffle, terzine di ottavo):
  - **Fondamentale**: ripete la tonica per tutta la durata dell'accordo.
  - **Fondamentale/quinta**: le alterna.
  - **Walking bass**: cammina sui gradi dell'accordo con una nota di
    avvicinamento cromatico all'accordo successivo (semplificazione del
    walking bass jazz); la variante usa la terza e la settima vere
    dell'accordo (terza minore su un accordo minore).
  - **Pedale**: una sola nota lunga per accordo (ballate).
  - **Due quarti**: fondamentale sul 1 e quinta sul 3 (jazz lento, country).
  - **Ottave**: fondamentale e ottava alternate (disco, funk semplice).
  - **Blues 1-3-5-6**: il giro classico del blues/boogie sulla terza vera
    dell'accordo (la variante chiude con la settima di dominante).
  - **Ottavi**: fondamentale a ottavi (rock, pop, punk).
  - **Reggae**: il primo tempo resta vuoto, fondamentale lunga dal 2.
  - **Bossa nova**: fondamentale sul 1 e 3, quinta sul "e" del 2 e del 4.
  - **Shuffle blues**: 1-3-5-6-b7-6-5-3 in ottavi "dondolanti" a terzine.
  I disegni sono modelli generici semplici (una battuta che si ripete
  sull'accordo), non trascrizioni di brani; l'accordo più corto di una
  battuta ne tronca il disegno. Con la Variabilità alcuni stili alternano
  un secondo disegno (vedi sopra).
- **Intensità**: vedi sopra (anche in **Genera accompagnamento/riff**).

**Esecuzione dello strumento** (basso, e accompagnamento per chitarra o
pianoforte): la chitarra suona gli accordi a pennate (in giù sui tempi, in
su e più leggere in levare, le corde a pochi millisecondi l'una
dall'altra); il pianoforte usa il pedale, cambiato a ogni accordo; il basso
aggiunge note fantasma stoppate prima degli attacchi sul tempo e qualche
slide verso la nota dell'accordo dopo.

**Melodia dal testo...** (menu della traccia, strumenti a una voce): si
scrivono le parole, una riga per frase, e nasce una melodia con una nota per
sillaba sugli accordi della traccia scelta, con gli accenti delle parole sui
tempi forti e le sillabe già sotto le note (vedi 4.9). Le parole si
dividono con le regole dell'italiano; per dividerle a modo proprio si
scrivono i trattini (Ma-ri-a).

**Componi → Arrangia il brano...**: dalle sezioni della traccia degli
accordi (i suoi box) batteria, basso e accompagnamento in un passaggio, in
tracce nuove con un box per sezione. L'intensità viene dal nome del box:
Intro senza batteria né basso, Strofa leggera, Pre-ritornello e Ponte in
crescendo, Ritornello pieno, Finale leggero con il colpo di chiusura; la
tabella a destra la fa cambiare sezione per sezione. Ogni sezione finisce
con un fill. Un solo Ctrl+Z toglie tutto.

Un box chiamato **Stop** fa tacere tutte le parti per la sua durata; un
**Break** lascia un solo colpo d'insieme sul primo tempo (piatto e cassa,
la fondamentale, l'accordo). Nel dialogo, sotto **Altre regolazioni ▸**:

- **Finale con nota lunga e accordo tenuto**: nell'ultima battuta il basso
  tiene la fondamentale dell'ultimo accordo e l'accompagnamento tiene
  l'accordo, insieme al colpo finale della batteria. Con **Rallentando** il
  tempo scende di un quarto nelle ultime una o due battute: un marcatore
  `tempo=` per beat nel box della batteria (o del basso, se non c'è).
- **Crescendo di frase**: la dinamica sale lungo ogni frase di quattro
  battute, e il primo colpo di ogni ritornello ha un accento in più.
- **Lascia spazio alla melodia di**: nelle battute in cui la melodia scelta
  ha molte note (almeno sei in 4/4) l'accompagnamento suona solo sul primo
  tempo e a metà battuta.
- **Modulazione**: l'ultimo ritornello e le sezioni dopo di lui salgono di
  mezzo tono o di un tono; si traspongono anche i loro box degli accordi e
  quelli della melodia e delle altre tracce di note (una traccia scritta come
  testo libero, senza box, resta com'è: va trasposta a mano).

**Componi → Prova sul brano...**: mette un riff, un ritmo o una melodia su un
brano esistente e fa sentire subito come sta. Il brano di partenza non cambia mai: la prova che
piace diventa un brano nuovo. La finestra resta aperta mentre si lavora, in
tre passi:

1. **Il brano**: quello aperto è già scelto; **Apri un altro brano...** ne
   aggiunge altri (.st o .mid). Sotto si possono cambiare la tonalità e la
   traccia da cui leggere gli accordi, se non sono quelli giusti.
2. **Che cosa ci metti**: nelle schede **Melodia**, **Riff** e **Ritmo**, i
   pattern dei brani dell'elenco, o **Da un file...** (.mid o .st, anche
   trascinandolo): si scelgono come usarlo, la parte, la battuta da cui
   comincia e quante battute (al massimo otto per un riff).
3. **Come si adatta**: **Resta fedele all'originale** tiene il disegno del
   riff e lo sposta con gli accordi, cambiando solo le note che stonano con
   la melodia; **Si adatta al brano** cambia le note che servono per stare
   nella tonalità. **Dove suona** ha un pulsante per ogni sezione: sono già
   scelte l'introduzione e le sezioni in cui la melodia tace, o altrimenti
   introduzione, ritornelli e finale. **Strumento** parte da quello del riff.
   Per il ritmo si sceglie solo dove suona. Per la melodia non c'è nessuna
   sezione già scelta: la finestra chiede in quali metterla.

**Ascolta** ripete il primo ritornello scelto (o la prima sezione scelta).
Ogni cambiamento entra mentre la musica continua, nello stesso punto;
**Originale** e **Con la prova** si confrontano nello stesso modo. Un clic
sulla barra riparte da lì, un clic su un accordo lo corregge: vale per tutte
le prove su quel brano finché la finestra resta aperta.

Il riff è sempre una traccia nuova. Nelle sezioni in cui suona tacciono gli
interventi dei fiati e l'accompagnamento troppo fitto alla stessa altezza, e
gli altri accompagnamenti possono abbassarsi o lasciare la terza; basso,
batteria e melodia non cambiano.

Il **ritmo** prende il posto della batteria nelle sezioni scelte: il basso
suona sui colpi di cassa e rullante e gli accordi sul rullante, con le note
che avevano. Dal brano restano il passaggio di fine sezione, la forza e le
piccole variazioni del batterista; nelle strofe il ritmo è più leggero.
Melodia, fiati e accordi tenuti a lungo non cambiano. Di una parte con delle
note si usano solo gli attacchi e la forza: i colpi forti vanno a cassa e
rullante, gli altri al charleston.

La **melodia** sostituisce quella del brano nelle sezioni scelte, su una
traccia nuova. Va nella tonalità del brano e nell'estensione dello strumento;
il ritmo e la direzione della linea restano gli stessi. **Resta fedele**
cambia solo le note lunghe che stonano, **Si adatta al brano** porta sugli
accordi anche quelle sui tempi forti e in fondo alle frasi. Se è corta si
ripete, se è lunga si ferma alla fine di una frase.

**Tieni questa prova** la mette nell'elenco in basso, da riascoltare; **Usa
questa** ne fa un brano nuovo, da salvare. Le prove tenute non si salvano
con il brano. Per ora funziona solo con brani in 4/4.

**Tessitura** (Genera riff/melodia con uno strumento a una voce, Melodia
dal testo): Soprano (Do4-La5), Contralto (Fa3-Re5), Tenore (Do3-La4) o
Basso (Mi2-Re4) tengono la melodia nell'estensione di quella voce invece
che in tutta quella dello strumento, per una melodia da cantare.

**Suona nei silenzi di** (riff e melodie, quando il brano ha una traccia
audio): la melodia tace dove canta la traccia scelta e suona nelle sue
pause (almeno mezzo secondo), come un fiato che risponde alla voce.

**Lascia spazio alle altre parti** (c'è quando il brano ha già altre
parti scritte): l'accompagnamento sta sopra il basso e sotto la melodia,
la melodia sopra l'accompagnamento, invece di usare tutta l'estensione
dello strumento; il suggerimento mostra le note usate. **Ritornello
riconoscibile** (melodie a frasi): dove la traccia degli accordi ripete
una sezione (due box "Ritornello", o due box uguali) la melodia torna
uguale alla prima volta.

In **Genera accompagnamento** c'è anche **Rivolti vicini** (spuntato di
default): ogni accordo sceglie il rivolto più vicino al precedente
(condotta delle voci), come farebbe un pianista — ad esempio Do-Mi-Sol,
poi Do-Fa-La, poi Si-Re-Sol — invece di stare sempre in posizione
fondamentale e saltare da una posizione all'altra. Il primo accordo resta
com'è; tutti restano nell'estensione dello strumento e non si allontanano
troppo dal registro di partenza. Vale per gli accordi di almeno tre note
(non per arpeggi e bicordi, che hanno già il loro disegno).
- **Ottava** della linea di basso generata.
- **Variazione ogni N accordi**: ogni N accordi usa un trattamento
  leggermente diverso dello stesso accordo (salto d'ottava, nota diversa...)
  invece di ripetere identico il disegno — 0 disattiva le variazioni.
- **Segui la cassa di** (c'è quando il brano ha una traccia di
  batteria): gli attacchi del basso cadono sui colpi di cassa della traccia
  scelta, con le note dello stile, così basso e batteria suonano insieme.
  All'inizio di ogni accordo c'è sempre una nota.

Entrambi mostrano un'anteprima modificabile a mano prima di confermare
(come l'importazione audio, sezione 25), e il risultato viene accodato
al contenuto già presente nella traccia di destinazione, non lo sostituisce.

**Metrica**: si usa la metrica iniziale del progetto. Basso, accompagnamento
e riff ripetono il disegno dello stile su battute della durata giusta
(3 beat in 3/4 e 6/8, 6 in 12/8...), quindi funzionano con qualunque
metrica; uno stile pensato per il 4/4 viene troncato alla battuta più
corta, e ci sono stili pensati apposta: **Valzer** per il basso (fondamentale
sul 1), **Valzer** e **Arpeggio in 6/8** per l'accompagnamento. La batteria
richiede invece uno stile scritto per quella metrica (4/4, 3/4, 5/4, 6/8,
7/8, 12/8, o uno stile personale salvato in quella metrica, vedi 16.1):
con una metrica senza stili (es. 9/8) il dialogo lo segnala e disattiva la
conferma.

### 16.1 Stili personali: imparare dai tuoi brani

Oltre agli stili già pronti, i generatori possono usare stili ricavati da
una tua parte: un giro di batteria o una linea di basso che ti piace diventa
un nuovo modello, che segue qualunque giro di accordi.

**Da dove si salva** («Salva come stile del generatore...»):
- tasto destro su un **box** nella vista Struttura brano;
- tasto destro su una **clip audio** (una ripresa): prima la conversione in
  note come in "Converti in notazione" (scegli **Drums** per uno stile di
  batteria), poi lo stesso dialogo;
- menu **Componi → Stili dei generatori → Salva la traccia come stile...** (tutta la traccia selezionata);
- **Libreria MIDI** (menu Componi → Gestisci libreria MIDI): il pulsante
  sotto l'anteprima propone tutti i canali del file selezionato.

**Il dialogo:**
- **Parte**: per un file MIDI, quale canale;
- **Tipo**: Batteria (per le parti percussive), oppure Basso,
  Accompagnamento, Riff/melodia (proposto in base allo strumento);
- **Accordi da**: la parte con gli accordi su cui il disegno suonava (per un
  box, gli accordi nello stesso punto del brano; per un file MIDI, un altro
  canale). Serve a capire quale nota è la fondamentale, la terza, la
  quinta... Senza accordi, la prima nota di ogni battuta fa da
  fondamentale;
- **Metrica** e **Nome**. Sotto, un riassunto di cosa è stato ricavato
  (quante battute lette, griglia, quante alternative, se c'è un fill).

**Come viene ricavato:**
- **Batteria**: le battute vengono messe sulla griglia (sedicesimi o
  terzine; ottavi nelle metriche in /8). La battuta più frequente diventa il
  giro base, le altre diverse (fino a 3) i giri alternativi, usati con la
  variabilità, e quella con i tom il fill. Senza una battuta con i tom si usa
  un fill generico (rullante sull'ultimo tempo). Il crash sul primo tempo
  non entra nel giro, perché lo aggiunge il generatore.
- **Basso, accompagnamento, riff**: ogni nota diventa un **grado
  dell'accordo** nella sua ottava (fondamentale, terza, quinta, sesta,
  settima, o un intervallo preciso). Su un altro giro la linea segue i nuovi
  accordi, con la terza giusta (minore su un accordo minore). L'ultima nota
  prima di un cambio d'accordo, a mezzo tono dalla nuova fondamentale,
  diventa una nota di avvicinamento verso l'accordo successivo, qualunque
  esso sia. Le pause restano pause. La battuta più frequente è il disegno
  base, la seconda la variante (usata con «Variazione ogni N accordi»),
  altre fino a 3 le alternative. Per l'accompagnamento si possono usare
  anche box di soli simboli d'accordo: se ne ricava il ritmo. Per il basso
  si tiene la nota più bassa di ogni attacco, per il riff la più alta.

Gli stili salvati compaiono nei dialoghi dei generatori con una **★**
davanti al nome, in fondo all'elenco; la batteria propone solo quelli della
metrica del progetto. **Componi → Stili dei generatori → Stili personali...** li
elenca per rinominarli o eliminarli. Sono salvati nella cartella di
configurazione (`generator_styles.json`, accanto agli strumenti
personalizzati), quindi valgono per tutti i progetti.

### 16.2 Melodie a frasi

In **Genera riff/melodia** (strumenti monofonici: tromba, sax, flauto,
voce, synth lead...), oltre ai riff che ripetono un disegno sulle note
dell'accordo (il **Passaggio scalare** cammina sulle note della
scala), ci sono quattro stili che scrivono una **vera melodia**:
- **Melodia a frasi (A A' B A)**: tema, tema ripreso con un altro finale,
  una frase di contrasto e la ripresa del tema;
- **Melodia domanda e risposta (A A')**: la prima frase resta «aperta»,
  la seconda la riprende e la chiude;
- **Melodia lenta (ballad)**: come A A' B A, con note lunghe;
- **Melodia mossa**: come A A' B A, con più ottavi.

**Come è costruita:**
- **Frasi** di due battute (quattro in 3/4, 2/4 e 6/8). La forma si ripete
  finché copre le battute richieste; l'ultima frase del brano chiude sempre.
- **Motivo**: la frase A ha un ritmo e un profilo che tornano. Nella
  ripresa, se sotto ci sono gli stessi accordi, A torna identica, tranne il
  finale; su accordi diversi il motivo si sposta sul nuovo accordo, con lo
  stesso ritmo e lo stesso andamento. B ha un altro ritmo (più mosso, o più
  calmo nella versione mossa) e sale più in alto.
- **Dal motivo**: la frase nasce da un motivo di una battuta (almeno una nota
  lunga, 3-6 note scritte come gradi della scala) che si sviluppa: ripreso uguale,
  in sequenza (un grado sopra o sotto) o ridotto alla sola testa. Il generatore
  scrive molte frasi candidate e tiene quella che ha il punteggio migliore
  (moto per grado, pochi salti, battute che tornano, un solo culmine, respiro);
  stesso seme, stessa melodia. Nel brano in 60 secondi il ritornello ha un
  gancio proprio, semplice e ripetuto, e il punto più alto del brano; la
  strofa sta più in basso, con più note ribattute e più respiro. La
  tonalità, se non la scegli, dipende dal genere (chitarra o fiati) oltre che
  dal seme.
- **Il carattere del genere** (brano in 60 secondi): ogni genere sviluppa il
  motivo a modo suo. Pop e rock a **frase** (motivo, ripresa, frammento che
  accelera, cadenza); ballata, valzer, country e marcia a **periodo** (domanda e
  risposta che scende); jazz e swing (e l'assolo della big band) a **sequenza** (il motivo un
  grado sotto o sopra, sempre nello stesso verso); blues, funk, afro e reggae a
  **botta e risposta** (il motivo e una pausa per la band); il
  lo-fi a **ostinato** (il motivo che torna uguale). Anche il ritmo cambia:
  sincopi sul «e» per bossa, samba, jazz e funk; crome regolari per country,
  marcia e valzer; reggae e ska partono in levare; il corale ha note lunghe. Il
  rock e la ballata aprono il gancio con un salto largo; il rap e la strofa del
  grunge sono a note ribattute, come un parlato; punk, rock e funk chiudono la
  frase con una nota breve e una pausa, la ballata respira di più. La big band
  suona il tema a **riff**: una figura corta e sincopata di due battute, ripetuta
  tre volte sugli accordi di ogni A, con gli ottoni che rispondono nei buchi e la
  sezione dei sassofoni che la armonizza a blocchi (accordi stretti sotto la
  melodia); il ponte canta sulle terze e sulle settime degli accordi, l'ultima A
  è lo «shout», con tutti gli ottoni sopra la sezione. La **bossa nova** canta a
  cellule sincopate di due battute: le note lunghe partono in levare, scavalcano
  la stanghetta e colorano l'accordo (terza, settima, nona); la cellula torna un
  gradino più sotto o più sopra, la strofa è raccolta, quasi parlata, il ritornello
  sta più in alto e ridiscende alla tonica. Il **jazz** e lo **swing** scrivono
  l'A con una cellula ripetuta in sequenza e una linea a ottavi con gli approcci
  cromatici, sui giri degli standard; nelle atmosfere quiete (nostalgica, romantica,
  calma…) il tema è disteso, a note lunghe. Il ponte è più alto e più disteso. Nei brani con almeno due giri
  l'ultimo comincia con l'assolo sugli accordi dell'A: parte dalla testa del tema e
  nel secondo giro sale al culmine; il tema rientra dal ponte.
  Il **rock'n'roll** gira sul blues di dodici battute (I, IV, V): la strofa ripete
  una frase corta e lascia i buchi alla band, il ritornello grida più in alto,
  l'assolo è a ottavi; dalla seconda strofa c'è lo stop-time, con la band che batte
  solo il primo tempo delle prime quattro battute.
  Il **blues** è un dialogo: la voce canta la frase e la chitarra risponde nelle due
  battute libere (nell'ultimo giro anche l'organo); ogni giro finisce col turnaround,
  l'assolo parte basso e cresce, e alla fine la band si ferma, la voce dice l'ultima
  frase da sola e tutti chiudono insieme sulla settima.
  Il **cha-cha-cha** gira sugli accordi del son (I, IV, V7): il pianoforte fa il
  montuno, il ritornello è un coro a cui rispondono i fiati, il güiro e la conga
  segnano il passo; nei brani lunghi c'è il **Montuno**, con l'assolo che cresce e il
  riff dei fiati, e la band chiude a tempo con i tre colpi «cha-cha-cha».
  La **new wave** apre con un riff di synth, diverso per ogni brano, che risponde nelle
  pause del canto e nell'ultimo ritornello suona sotto la voce; il basso va dritto a
  crome (nelle atmosfere cupe canta nel registro alto), la chitarra pulita suona figure
  di poche note con la loro eco, gli archi sintetici tengono l'armonia, la batteria è
  una drum machine. La strofa è quasi parlata, il ritornello ampio. È quasi sempre in
  minore, anche nelle atmosfere accese: la voce sta bassa, sotto il synth, gli archi
  tengono una nota ferma e, nei brani cupi, la batteria batte sui tom. Nei brani da 56
  battute in su c'è la parte **Strumentale**, dove gli strumenti rientrano uno alla
  volta; la chiusura è un colpo solo di tutti. Nelle atmosfere accese un brano su tre
  circa è nella variante nervosa, a sedicesimi asciutti.
  Il **rock** ha tre modi, secondo l'atmosfera: il riff (tesa, epica, oscura,
  drammatica, grintosa), una figura di chitarra diversa per ogni brano che il basso
  raddoppia e la cassa segue; l'inno (allegra, energica, festosa, avventurosa), accordi
  pieni con la quarta sospesa; la ballata (malinconica), che comincia con l'arpeggio
  pulito e cresce fino alle chitarre distorte. La voce canta frasi corte e nei modi
  mossi una seconda chitarra (o l'organo) risponde; l'assolo sale fino in cima. Nel
  **soul** i fiati rispondono alla voce nei suoi silenzi e il basso canta a sincopi; il
  lento (malinconica, romantica, calma) comincia con basso, piano elettrico e voce e
  aggiunge l'organo, i fiati e gli archi fino all'ultimo ritornello, il mosso (allegra,
  festosa) apre col riff dei fiati.
  Il **grunge** ha un riff di chitarra distorta suo, diverso per ogni brano, che apre da
  solo e torna a tutta forza nei ritornelli, raddoppiato da una seconda chitarra; il
  basso e la cassa lo seguono. La strofa è piano: la guidano il basso e una voce bassa,
  quasi parlata, e la chitarra pulita entra a metà; una rullata lancia il ritornello,
  con un gancio breve e ripetuto. Nei brani da 48 battute in su c'è un assolo di otto
  battute che storpia la melodia della strofa, e l'ultimo accordo resta a suonare.
  Il **rock psichedelico** ha un riff di basso suo, diverso per ogni brano, che nella
  strofa resta fermo sulla tonica mentre gli accordi gli si muovono sopra; l'organo
  tiene il bordone (o ripete il suo arpeggio) e risponde nelle pause del canto; la
  melodia è modale, a note lunghe. Nei brani da 56 battute in su c'è il **Viaggio**:
  tutto si svuota sul bordone, poi l'assolo e la batteria salgono fino al culmine;
  l'ultimo ritornello è il più pieno.
  La **polka** da liscio gira su tonica e settima di dominante e ha un **trio** una quarta
  sopra (in minore, alla relativa maggiore) con un tema suo, cantabile; la ripresa
  della strofa e l'ultimo ritornello tornano fioriti, la fisarmonica c'è sempre e la
  band chiude a tempo, col «ta-ta».
  Il **punk** sta su due o tre accordi (I, IV, V) con la chitarra a crome dritte: la
  strofa è quasi parlata su poche note, il ritornello è uno slogan gridato con la
  risposta del coro, l'assolo dura otto battute.
  Nel **metal** il riff cambia da un brano all'altro (galoppo, crome stoppate,
  sedicesimi, thrash, a scatti, lento) e fra strofa, ritornello, ponte e assolo;
  basso e cassa seguono la chitarra. Le note stoppate restano sulla corda bassa e gli
  accenti si muovono, con la seconda bemolle e la quinta diminuita nelle atmosfere cupe
  e gli intervalli larghi in quelle epiche; nel ritornello due chitarre soliste cantano
  in terza (una sola se il brano sale di tono) e dai brani di media durata c'è l'assolo.
  Se scegli tu lo stile di una parte, resta quello.
  La **fusion** ha un tema sincopato diverso per ogni brano, su accordi di nona e
  tredicesima che escono dalla tonalità; a fine strofa e prima dell'ultimo ritornello
  tema, piano elettrico e basso suonano la stessa frase all'unisono. L'assolo cresce e,
  nei brani da 56 battute in su, il suo secondo giro sale di una terza minore. Nelle
  atmosfere accese (allegra, energica, tesa, avventurosa) il basso è a sedicesimi e
  tutti chiudono con due colpi netti; in quelle sospese (sognante, misteriosa, sensuale,
  ipnotica) il tempo si dimezza e il tema ha note lunghe.
  Nel **balcanico in 7/8** tutta la banda sta sullo stesso 3+2+2: la tuba sugli accenti,
  gli accordi in levare, il tema veloce sulla scala orientale (frigia di dominante in
  maggiore, minore armonica in minore) con giri adatti. Gli ottoni aprono col solista, gli
  rispondono a fine frase nella strofa e battono gli accenti nel ritornello; la ripresa
  della strofa è fiorita, dai brani di media durata c'è un assolo su un accordo quasi
  fermo e il brano chiude con tre colpi di tutti.
  Il **reggae** gira intorno al basso: un disegno di due battute («riddim») con le sue
  pause, uguale per tutto il brano, la chitarra in levare, l'organo che borbotta, pochi
  accordi e la batteria sul terzo tempo. La voce parte in levare e lascia la coda ai fiati;
  prima dell'ultimo ritornello (o del finale) c'è un passaggio **dub**: restano basso e
  batteria e gli accordi tornano in eco. L'**hip hop** è un campione di due battute che gira
  sempre uguale, col basso che segue la cassa e il rullante in ritardo: la strofa lascia lo
  spazio alla voce, il ritornello ha un gancio corto e la batteria ogni tanto sparisce. Il
  tempo scelto da solo resta fra 78 e 104.
  La **chitarra sola** è scritta a due voci: il pollice tiene i bassi sulle corde gravi,
  che dove gli accordi lo permettono scendono per gradi, e le dita arpeggiano sotto il
  tema. L'accompagnamento cambia fra strofa, ritornello e ponte e respira in fondo alle
  frasi; la ripresa della strofa e l'ultimo ritornello portano il tema a terze e seste.
  Il ponte di un brano in minore passa in maggiore, qualche volta in tremolo, e alla fine
  restano un accordo arpeggiato e un armonico. Nelle atmosfere allegra e giocosa il
  pollice alterna a ogni tempo.
  Nello **ska** i fiati aprono col riff del ritornello, rispondono al solista nella
  strofa e cantano nel ponte; l'assolo parte basso e sale fino al culmine.
  La **marcia** sfila come una banda: la fanfara, la prima parte puntata, la seconda più
  larga, poi il **Trio** una quarta sopra, la prima volta piano e la seconda con tutta la
  banda e l'ottavino; in mezzo i bassi e gli squilli si rispondono. La tuba batte il passo,
  gli ottoni rispondono in levare, i corni cantano il controcanto. L'**orchestrale** ha due
  temi: il primo a un legno solo, il secondo largo con gli archi, e uno **sviluppo** in cui
  solista e archi si passano la testa del primo tema mentre i timpani rullano.
  L'**elettronica** va dalla strofa alla **salita** (il rullante raddoppia, poi un attimo di
  silenzio) e al **drop**; la seconda strofa è la pausa senza cassa. Queste forme valgono in
  4/4, da circa trenta secondi in su.
  La **mazurka** ha il ritmo puntato con l'accento sul secondo tempo, due parti con le loro
  riprese fiorite e il Trio una quarta sopra; il clarinetto fa il controcanto. La
  **tarantella** corre a crome sul tamburello, di solito in minore col Trio in maggiore, e a
  metà lascia soli tamburello e chitarra col richiamo del solista. Nell'**etnico 6/8** la
  campana regge tutto: il solista (un flauto di Pan, un'ocarina, un sitar, un koto...) chiama,
  uno strumento di un'altra famiglia risponde sempre con la stessa frase,
  marimba e chitarra si incastrano e un giro è di sole percussioni. Il **lo-fi** ha gli
  accordi pigri del pianoforte elettrico, la batteria molle e una melodia che dice una frase
  e tace; a metà la batteria esce.
  Nel **punk** basso e chitarra corrono insieme a crome e si fermano un attimo prima del
  ritornello. La **disco** ha il basso a ottave, la chitarra a sedicesimi e gli archi che
  salgono di corsa verso la frase dopo. Il **funk** gira su un riff di basso di due battute:
  clavinet e chitarra suonano negli spazi che lascia e i fiati rispondono al canto. La
  **ballata in 6/8** comincia con pianoforte e basso e aggiunge uno strumento alla volta.
  Il **samba** ha il tamburo grave sul secondo e sul quarto tempo, il tamburino e due chitarre
  a sedicesimi. Nel **country** basso e chitarra si danno il cambio, la spazzola corre come un
  treno e il banjo rotola dove il canto respira. Il **pop** ha un gancio strumentale che apre
  il brano e torna nei ritornelli. La **ballata** cresce strofa dopo strofa e anche nei brani
  da due minuti ha almeno due ritornelli.
  Nello **swing** la prima A respira in due, poi il contrabbasso cammina e i fiati rispondono al
  tema; nella **big band** gli ottoni entrano dalla seconda A. Nella **bossa nova** la chitarra
  suona il pollice e le dita dall'inizio alla fine. Il **minuetto** ha due parti con la ripresa
  fiorita, il Trio e il ritorno da capo.
  Il **jazz** suona come lo swing, con un gruppo più piccolo e senza fiati di risposta. Nel
  **valzer** un controcanto entra alla seconda strofa. Nel **pianoforte solo** la sinistra apre
  gli accordi in un arpeggio largo e la destra canta. Il **preludio** tiene una figura sola,
  sale fino al culmine nello sviluppo, si ferma sulla dominante prima del ritorno e chiude
  sul pedale; al pianoforte il pedale di risonanza cambia a ogni basso.
  Nel **rock'n'roll** il pianoforte segna i levare nella strofa e martella a crome nel
  ritornello, sul basso boogie. Nel **blues** l'organo tiene la terza e la settima senza urtare
  la voce. Il **metal** e lo **ska** cambiano qualcosa a ogni ripresa: la coda del riff, la
  seconda frase del tema. Il **corale** ha quattro voci vere, un accordo per tempo; quando il
  tema torna l'armonia cambia, e alla fine il pedale raddoppia sotto.
  Anche **punk**, **rock**, **balcanico**, **psichedelico** e **tarantella** cambiano a ogni
  ripresa: la prima frase torna uguale, la terza è nuova.
  Nello **swing**, nella **big band**, nella **bossa**, nel **funk** e nella **mazurka** il tema
  che torna riprende la prima frase e poi varia qualche nota.
- **Armonia**: sui tempi forti (primo tempo e metà battuta, e le note lunghe)
  la melodia usa note dell'accordo; sugli altri tempi preferisce le note
  dell'accordo; in levare le note della scala, di preferenza per grado
  congiunto. Le note dell'accordo estranee alla scala sostituiscono quella
  naturale vicina (il sol# di `E7` in La minore, il sib di `C7` in Do).
- **Andamento**: ogni frase sale verso un punto più alto, verso i due terzi,
  poi scende alla cadenza. Dopo un salto la melodia torna indietro; evita
  salti enormi, tre note uguali di fila e i «trilli» avanti e indietro.
- **Cadenze**: una frase «aperta» (la domanda) finisce su una nota
  dell'accordo diversa dalla tonica, di preferenza la quinta o la seconda
  della scala. Una frase «chiusa» (la risposta) finisce sulla tonica, o, se
  l'accordo non la contiene (una frase che finisce sul V), sulla terza o
  sulla quinta della tonica.
- **Tonalità**: quella del progetto; se non è impostata, quella riconosciuta
  dagli accordi della traccia scelta in «Accordi da».

«Variazione ogni N accordi» non vale per queste melodie (il campo si
disattiva): hanno la loro forma. Gli altri controlli valgono come per gli
altri stili:
- **Variabilità**: a 0% la melodia dipende solo da accordi, stile e
  tonalità. Più in alto, **🎲 Nuova variazione** estrae un altro motivo. Il
  cursore **Ritmo** rende più vari i ritmi e può cambiare una battuta nelle
  riprese; **Note e armonia** fa scegliere note meno «ovvie» e cambia
  qualche nota nelle riprese; **Dinamica** fa crescere il volume verso il
  punto più alto di ogni frase e accenta i tempi.
- **Intensità**: Leggera rende la melodia più calma (meno note), Piena più
  mossa, In crescendo sempre più mossa lungo il brano.
- **Rigenera solo le battute** vale anche qui.

---

# Parte 4 — Il suono

## 17. SoundFont

### 17.1 Scegliere il SoundFont (es. FluidR3_GM.sf2)

SoundText non include un SoundFont: al primo avvio, se non ne trova
nessuno, propone di scaricare **FluidR3 GM** (gratuito, licenza MIT,
circa 150 MB) e apre **Suoni → Scarica e installa...**, dove ci sono
anche *MuseScore General* e *TimGM6mb*. Vanno bene sia i file `.sf2` sia
i `.sf3` (compressi).

Il programma cerca un SoundFont, in ordine di priorità:

1. il percorso impostato manualmente da **Suoni → SoundFont → Scegli SoundFont
   (.sf2/.sf3)...** (salvato nel file di impostazioni: `~/.config/soundtext/
   settings.json` su Linux, `%APPDATA%\SoundText\settings.json` su
   Windows, `~/Library/Application Support/SoundText/settings.json` su
   macOS);
2. la variabile d'ambiente `SOUNDTEXT_SOUNDFONT`, se impostata;
3. un SoundFont General MIDI scaricato con **Scarica e installa**
   (FluidR3 GM, poi MuseScore General, poi TimGM6mb), nella cartella dei
   SoundFont di SoundText;
4. alcuni percorsi comuni di sistema, tra cui:
   - `~/.local/share/soundfonts/FluidR3_GM.sf2` (Linux)
   - `/usr/share/sounds/sf2/FluidR3_GM.sf2` (Debian/Ubuntu/Fedora)
   - `/usr/share/soundfonts/FluidR3_GM.sf2` (Arch/CachyOS)
   - `%APPDATA%\SoundText\soundfonts\FluidR3_GM.sf2` (Windows)
   - `~/Library/Audio/Sounds/Banks/FluidR3_GM.sf2` (macOS)
   - `/opt/homebrew/share/soundfonts/FluidR3_GM.sf2` (macOS, Homebrew su
     Apple Silicon)

Se hai un SoundFont in una posizione diversa (o vuoi usarne un altro),
basta selezionarlo da **Suoni → SoundFont → Scegli SoundFont (.sf2/.sf3)...**:
resta impostato per tutte le riproduzioni successive, in tutti i progetti.
**Suoni → SoundFont → Mostra SoundFont in uso** indica quale file verrà usato in
questo momento (e con quale motore/player), e permette di verificare al
volo se il problema è davvero il SoundFont o un fallback silenzioso.
**Suoni → SoundFont → Usa rilevamento automatico del SoundFont** rimuove
l'impostazione manuale e torna alla ricerca automatica.

### 17.2 SoundFont diversi per singolo strumento

Oltre al SoundFont predefinito (sezione 17.1, usato per tutta la
riproduzione), puoi assegnare un file `.sf2` diverso a un singolo
strumento — utile per usare un piano dedicato di buona qualità insieme a
un font generico per il resto, o una batteria diversa da tutto il resto
dell'ensemble.

Da **Suoni → Gestisci strumenti...**, seleziona uno strumento
nell'elenco (predefinito o personalizzato: qui la scelta non è limitata
ai soli personalizzati) e usa il riquadro **Il suo SoundFont**:
- **Scegli SoundFont...** assegna un file `.sf2` a quello strumento: verrà
  usato al posto del predefinito su ogni traccia che lo usa, in qualunque
  progetto.
- **Usa predefinito** rimuove l'assegnazione e torna al SoundFont
  generale.

L'elenco degli strumenti mostra un'indicazione (`· SoundFont: nome.sf2`)
per quelli con un override attivo.

**Limite**: effettivo solo con il motore fluidsynth persistente
(la libreria FluidSynth, usata di default se disponibile — vedi sezione 3 sopra):
con i fallback (CLI `fluidsynth`, `timidity`, `wildmidi`, player MIDI di
sistema) l'override viene ignorato e si usa comunque il SoundFont
predefinito su tutta la riproduzione. Con più strumenti overridati
contemporaneamente, la riproduzione richiede un rendering separato per
ciascun SoundFont coinvolto (poi ricombinati): brani con molti strumenti
diversamente assegnati impiegano quindi qualche istante in più a partire.

## 18. Mixer

Ogni traccia ha **Mute (M)**, **Solo (S)**, **Volume** e **Pan**. Se almeno
una traccia è in Solo, in riproduzione/esportazione suonano solo le tracce
in Solo (che non siano anche Mute).

I controlli stanno nella **testata** di ogni traccia, uguale nelle due
viste: nella vista Struttura brano a sinistra di ogni riga, nella vista
Testo nella colonna **Tracce** a sinistra (lì serve anche a scegliere la
traccia di cui modificare il testo). La testata contiene:

- nome e strumento (lo strumento solo se è diverso dal nome), **M**,
  **S**, **●** (solo tracce audio: registra),
  **FX** (apre il pannello Effetti, vedi 18.3 e 19) e il menu
  **⋯** con tutte le azioni della traccia (genera, suona con la tastiera,
  importa MIDI o audio, nome e strumento, esporta MIDI, rimuovi);
- a destra, due manopole: **Vol** (volume, il valore in %) e **Pan**
  (C = centro, S/D = sinistra/destra). Si girano trascinando su/giù (con
  Maiusc più fine), con la rotellina o con le frecce; doppio click = torna
  a 100% / al centro.

Click sulla testata = seleziona la traccia; doppio click = rinomina/cambia
strumento; tasto destro = stesso menu di ⋯. Sotto l'ultima testata,
**+ Aggiungi traccia** (vedi sezione 14).

### 18.1 Volume: 0-200%, scala direttamente la velocity delle note

La manopola Volume va da 0% a 200%, dove **100% è l'intensità originale**
delle note così come scritte nella traccia (nessuna modifica). Girare la
manopola scala direttamente la velocity di ogni nota della traccia in
esportazione/riproduzione — non solo il Channel Volume MIDI (CC7), la cui
curva di risposta su molti synth è debole o poco percepibile. Questo rende
il controllo efficace su qualunque motore di riproduzione:

- sotto 100%: la traccia suona più piano dell'originale;
- sopra 100% (fino a 200%): la traccia viene rinforzata oltre l'originale,
  utile per far emergere uno strumento troppo debole nel missaggio;
- la velocity risultante resta comunque nei limiti MIDI validi (1-127).

**Tracce con uno strumento campionato o plugin** (SFZ, VST3, LV2: Traccia →
Strumento plugin): qui il Volume e il Master sono un **guadagno sull'audio**,
come un fader, e le velocity restano quelle scritte. Con i campioni la
velocity sceglie la registrazione (un colpo leggero non è un colpo forte
più piano): scalarla cambierebbe il timbro, e sopra 100% schiaccerebbe
accenti e colpi leggeri tutti sul campione più forte.

Le impostazioni di Volume, Pan, Mute e Solo di ogni traccia vengono salvate
nel file `.st` (blocco `Mixer <Nome traccia>:`) e ripristinate
automaticamente alla riapertura del progetto.

### 18.2 Volume master

Oltre al Volume di ogni singola traccia (18.1), la riga **Master** in fondo alla
colonna delle tracce ha uno slider **Master** (0-200%, stessa scala e stessa convenzione: 100% =
guadagno originale) che scala insieme il volume di **tutte** le tracce, in
aggiunta al volume già impostato su ciascuna — utile per un aggiustamento
generale del livello senza dover toccare ogni traccia singolarmente. Come
per Mute/Solo/Volume/Pan di traccia, una modifica al Master a riproduzione
in corso riavvia automaticamente la riproduzione dalla posizione corrente
con il nuovo valore applicato (con un breve debounce se lo si trascina col
mouse, per non accodare un riavvio per ogni singolo tick). Il valore
master si salva nel file `.st` (riga `Master: N`, scritta solo se diversa
dal 100% predefinito) e si ripristina alla riapertura del progetto.

### 18.3 Riverbero e chorus (FX)

Il pulsante **FX** di ogni traccia, nella sua testata (in entrambe le
viste), apre in fondo alla finestra il **pannello Effetti** (vedi 19). Per
le tracce di testo la prima card, **Invio rapido**, contiene gli effetti
del synth:
- **Riverbero** (0-100%): quanta parte della traccia va al riverbero, da
  asciutta (0%) a molto "bagnata";
- **Chorus** (0-100%): allarga e "raddoppia" il suono (archi, pad, chitarre
  pulite, cori);
- **Ambiente**, uno per **tutto il brano**: lo spazio in cui tutte le tracce
  mandano il loro riverbero. Stanza piccola (predefinito), Sala, Sala grande
  o Chiesa.

Riverbero e chorus valgono anche per le tracce suonate da uno strumento
campionato o plugin (SFZ, VST3, LV2), con lo stesso ambiente del brano;
non per quelle che passano da un profilo NAM, che come le altre tracce
vanno nell'amplificatore senza riverbero.

Il pulsante FX ha il contorno azzurro quando la traccia ha riverbero, chorus
o effetti della catena, e il suo suggerimento ne mostra i valori; è
azzurro pieno quando il pannello Effetti è aperto su quella traccia. La
traccia selezionata ha la testata appena tinta del suo colore.

Sono gli effetti già presenti nel synth (fluidsynth): si sentono subito con
il normale ascolto, senza rielaborazioni in più, e a riproduzione in corso
l'ascolto riparte da solo come per volume e pan.
- **Salvataggio:** riverbero e chorus finiscono nel blocco `Mixer` della
  traccia (`riverbero: 35 chorus: 10`), l'ambiente nella riga
  `Ambiente: sala` in testa al file. Entrambi si scrivono solo se diversi dal
  predefinito, quindi i progetti che non li usano restano identici.
- **Export:** riverbero e chorus valgono per l'ascolto e per gli export WAV
  e MIDI (controller CC91 e CC93). L'ambiente vale solo per ascolto e WAV:
  il file MIDI non lo può contenere, e il lettore che lo apre usa il suo.
- **Import MIDI:** un file con riverbero e chorus impostati sui canali
  (CC91/CC93 a inizio brano) li porta nelle tracce importate.

Da sapere:
- **Stanza piccola:** è l'ambiente di sempre di fluidsynth (così i progetti
  esistenti suonano come prima), ma il riverbero ci si sente appena. Per un
  effetto chiaro scegli **Sala** o **Sala grande**: la card lo ricorda
  quando alzi il riverbero con la stanza piccola.
- **Cambio di ambiente:** anche con il riverbero a 0 cambiare ambiente può
  modificare leggermente il suono, perché alcuni SoundFont mandano già da
  soli una parte dei loro strumenti al riverbero.
- **Tracce audio:** non hanno l'Invio rapido, perché questi effetti
  appartengono al synth, che suona solo le tracce di testo; hanno però la
  catena di effetti (19).
- **Suona con la tastiera:** l'ascolto dal vivo non applica ancora
  riverbero e chorus della traccia.

## 19. Catena di effetti e pannello Effetti

Ogni traccia, di testo o audio, può avere una **catena di effetti**: il
suono della traccia passa da un effetto al successivo, da sinistra a
destra. Gli effetti disponibili, divisi per famiglia nel menu **+ Effetto**:

### 19.1 Dinamica e tono

- **Dinamica:**
  - **Compressore** (soglia, rapporto, attacco, rilascio, guadagno): rende
    il livello più uniforme (voce, basso, batteria);
  - **Limiter** (guadagno, tetto, rilascio): alza il volume della traccia
    di "Guadagno" senza che i picchi superino mai il "Tetto" (es. −1 dB).
    Preset Sicurezza (solo protezione dai picchi), Più forte, Molto forte;
  - **Noise gate** (soglia, rapporto, attacco, rilascio): ammutolisce la
    traccia quando scende sotto la soglia, per togliere fruscio, ronzio e
    rumori tra una frase e l'altra nelle tracce audio registrate. Se taglia
    l'inizio o la fine delle note, abbassa la soglia o allunga il rilascio.
  - **Riduzione rumore** (riduzione, soglia): toglie il fruscio costante
    (ventola, amplificatore, preamplificatore) anche mentre si suona, al
    contrario del noise gate. Lo impara da solo dal tratto più silenzioso
    della traccia (non dai silenzi digitali fra una clip e l'altra): basta
    che la ripresa abbia mezzo secondo di solo rumore, all'inizio o alla
    fine. Preset Leggera, Fruscio, Forte.
  - **Volume** (guadagno, ±24 dB): alza o abbassa il livello e basta. Per
    esempio −6 dB (preset "Margine per il master") all'inizio della catena
    del master quando le tracce sommate superano 0 dB: compressore e
    limiter lavorano meno e la batteria non viene schiacciata. A differenza
    del volume della traccia, che scala la velocity delle note, non cambia
    il timbro dello strumento.
- **Tono:**
  - **EQ a 3 bande** (bassi, medi, alti, ±12 dB ciascuno);
  - **Filtro passa-alto** (frequenza 20 Hz–2 kHz, pendenza 6–24 dB/ottava):
    toglie i bassi sotto la frequenza. Il classico uso è "Pulizia bassi"
    (80 Hz) su voce e chitarre, per lasciare spazio a basso e cassa;
  - **Filtro passa-basso** (frequenza 200 Hz–20 kHz, pendenza 6–24
    dB/ottava): toglie gli acuti sopra la frequenza, per un suono più
    scuro, ovattato o "dietro una porta". Più alta la pendenza, più netto
    il taglio.

### 19.2 Amplificatore e distorsione

- **Saturazione:**
  - **Amplificatore** (modello, cassa, guadagno, bassi, medi, alti,
    presenza, potenza, livello): un amplificatore da chitarra completo,
    nell'ordine preamplificatore → controlli di tono → stadio di potenza →
    cassa. I **modelli**: *Pulito* (quasi senza saturazione), *Crunch*
    (blues, rock leggero), *British* (rock classico, medi in evidenza, due
    stadi di saturazione), *High gain* (metal, bassi stretti e molta
    saturazione).

    **Bassi, Medi, Alti** (da 0 a 10, come sugli amplificatori veri) sono
    il circuito dei toni ("tone stack") degli amplificatori reali, calcolato
    dai valori dei suoi componenti: quello **Fender** per Pulito e Crunch,
    quello **Marshall** per British e High gain. Come negli originali le
    manopole si influenzano a vicenda (alzare gli Alti tocca anche i medi),
    a metà corsa i medi sono già un po' "scavati" (di più nel Fender), i
    Medi a 0 danno lo scavo profondo del metal e il volume cambia un po'
    girandole, come su un amplificatore vero.

    **Saturazione che dipende dalla frequenza.** Come negli stadi a valvole
    veri, i bassi saturano meno dei medi e degli acuti: le note basse e gli
    accordi sulle corde gravi (power chord) restano definiti invece di
    "impastarsi", mentre le note medie distorcono come ti aspetti. Più il
    modello è spinto (British, High gain) più l'effetto è marcato. Non
    toglie bassi al suono: cambia come distorcono, non quanti ce ne sono.

    **Risposta al tocco.** Anche il punto di lavoro delle valvole si sposta
    come negli amplificatori veri: sui colpi forti lo stadio perde per un
    attimo un po' di guadagno e distorce in modo asimmetrico (armoniche
    pari, più "calde"), poi in circa un decimo di secondo "respira" e torna
    com'era. Suonando piano il suono resta pulito, attaccando forte si
    sporca in modo dinamico: è l'effetto più evidente con Crunch e British
    (il suono "che risponde al plettro"), più contenuto con High gain e
    quasi assente con Pulito. Dopo ogni stadio c'è anche il filtro dei
    condensatori di accoppiamento, che toglie il "brontolio" in sub-basso
    che la distorsione asimmetrica creerebbe sotto gli accordi bassi.

    **Presenza** (0-10) regola gli acuti dopo lo stadio di potenza, come la
    manopola omonima degli amplificatori valvolari: più "aria" e mordente
    senza rendere aspro il preamplificatore.

    **Potenza** (0-100%) è quanto si spinge lo stadio finale: le valvole di
    potenza saturano in modo morbido e asimmetrico (con armoniche pari, il
    suono "caldo" valvolare) e l'alimentazione che cede sui colpi forti
    ("sag") comprime un po' gli accordi tenuti. 0% = stadio finale pulito;
    30-50% è il suono di un amplificatore suonato a volume; oltre, il suono
    si arrotonda e comprime.

    Le **casse**: *Combo 1×12*, *2×12*, *4×12
    chiusa* (più corpo sui bassi), *Vintage 1×10* (più sottile e nasale),
    oppure *Nessuna* per il suono diretto dell'amplificatore. Le casse sono
    simulate da SoundText (nessun file da scaricare) e, come quelle vere,
    tagliano gli acuti sopra i 5-6 kHz: per questo un amplificatore suona
    "caldo" anche con molto guadagno. Preset: Pulito brillante, Blues,
    Vintage, Rock classico, Metal. "Livello" compensa il volume: più
    guadagno significa più volume, quindi abbassalo salendo col guadagno.
    Funziona su tracce di chitarra (di testo o registrate) e anche sul
    basso o su un organo per un suono più sporco.

    **Cassa da file IR.** Con la cassa **File IR…** si usa la risposta
    all'impulso (IR) di una cassa vera, registrata con un microfono: un
    piccolo file WAV (se ne trovano moltissimi gratuiti, di casse famose e
    con microfoni diversi). Scegliendo "File IR…" si apre la finestra per
    indicare il file; il pulsante **Scegli IR…** sotto i menu lo cambia, e
    accanto compare il nome del file. Il file viene letto in mono (media dei
    canali), portato a 48 kHz se ha un'altra frequenza, al massimo 1 secondo,
    e normalizzato come le casse interne, così cambiare cassa non fa saltare
    il volume. Nel file `.st` si salva il percorso (relativo alla cartella
    del progetto, come per le clip audio: `ir="ir/cassa.wav"`): tieni l'IR
    vicino al progetto se lo sposti su un altro computer. Se il file non si
    trova più, la card lo scrive in rosso e si usa la cassa Combo 1×12 finché
    non ne scegli un altro.

    **Qualità della saturazione.** Amplificatore e Distorsione saturano il
    suono a 4 volte la frequenza di campionamento (192 kHz; lo stadio di
    potenza, più morbido, a 2 volte) e poi tornano a
    48 kHz con filtri a fase lineare ("sovracampionamento"): così le
    armoniche generate dalla distorsione non si ripiegano in frequenze
    spurie, il classico "frizzare" digitale sulle note acute con molto
    guadagno. Non aggiunge ritardo; l'elaborazione è un po' più lenta
    (qualche decimo di secondo per il loop di calibrazione, qualche secondo
    in sottofondo per una traccia intera);

  - **Distorsione** (spinta, tono, livello, mix): da un colore
  caldo appena accennato fino al fuzz. "Spinta" è quanto si satura,
  "Tono" schiarisce o scurisce il risultato, "Livello" compensa il volume
  (la distorsione alza molto il livello), "Mix" sotto il 100% mescola il
  suono pulito a quello distorto (preset "Parallela"). Adatta a chitarre,
  basso e synth; per un suono d'amplificatore completo usa invece
  l'Amplificatore.

### 19.3 Profili NAM

  - **Profilo NAM** (ingresso, cassa, livello): usa un amplificatore o un
    pedale **vero**, "catturato" con **Neural Amp Modeler** (NAM). Un
    profilo è un file `.nam`: una rete neurale addestrata ascoltando
    l'apparecchio originale, che ne riproduce il suono con grande fedeltà.
    Se ne trovano migliaia, quasi tutti gratuiti, su **Tone3000**
    (tone3000.com): amplificatori famosi, pedali di overdrive e distorsione,
    preamplificatori, a volte anche con la cassa inclusa. Per cominciare,
    **Suoni → Scarica e installa...**, voce *Profili NAM consigliati*, ne scarica una
    trentina in un colpo (vedi "Dove trovare i profili NAM", più sotto).

    Aggiungendo l'effetto (**+ Effetto → Saturazione → Profilo NAM**) si
    apre la finestra **Scegli un profilo NAM**: i profili della cartella
    `profili_nam` divisi per tipologia (amplificatori senza cassa,
    amplificatori con la cassa, pedali), ciascuno con il tipo, il suono
    (pulito, crunch, lead, high gain, overdrive, distorsione, boost) e
    l'uso, e una casella per cercarli; **Altro file…** apre un file `.nam`
    qualsiasi. Annullando, l'effetto non viene aggiunto. Sulla card compaiono il nome del profilo e, se il file li
    dichiara, marca, modello, tipo (amplificatore, pedale, amplificatore con
    cassa…) e autore; il pulsante **Scegli profilo…** lo cambia.
    - **Ingresso** è la manopola "input" del plugin NAM: quanto forte arriva
      la chitarra. Più alto = più saturazione (come suonare più forte o
      alzare il gain dell'apparecchio originale, fin dove la cattura lo
      permette), più basso = più pulito.
    - **Cassa**: *Nessuna / inclusa* se il profilo contiene già la cassa
      (tipo "amplificatore con cassa") o se è un pedale da mettere davanti a
      un Amplificatore; una delle **casse interne** dell'Amplificatore
      (Combo 1×12, 2×12, 4×12 chiusa, Vintage 1×10); **File IR…** per la
      risposta di una cassa vera, come nell'Amplificatore (vedi sopra). Un
      profilo di sola testata senza cassa suona aspro e sfrigolante: quando
      scegli un profilo che il file dichiara senza cassa (amplificatore o
      preamplificatore, non i pedali e non quelli per basso), SoundText gli
      mette da solo una cassa, se la Cassa era su *Nessuna*: per le testate
      rock e metal la **cassa vera** della loro famiglia, se hai scaricato
      le casse IR (vedi sotto: Marshall JMP 2203 per Marshall, Orange,
      Friedman e simili, EVH 5150 III per Peavey 5150 e 6505, Mesa Boogie
      Mark V per Mesa, e Engl, Splawn, Laney, Krank per le loro); altrimenti
      una cassa interna adatta (4×12 per le testate, Combo 1×12 per Vox,
      Magnatone e simili, altrimenti 2×12). Per i combo puliti (Fender, Vox,
      Magnatone) fra le casse IR non ce n'è una adatta e resta la cassa
      interna. Se il file IR di una cassa manca, si sente la cassa interna
      adatta al profilo invece di nessuna. Scegliendo un profilo con la
      cassa inclusa torna su *Nessuna / inclusa*.
    - **Il synth suona "secco":** una traccia di note che va in un profilo
      NAM viene suonata dal synth senza il suo riverbero e il suo chorus,
      come una chitarra collegata direttamente all'amplificatore. Un
      amplificatore ad alto guadagno alzerebbe la coda del riverbero di
      40-50 dB, facendola sfrigolare nelle pause; se vuoi il riverbero,
      aggiungi l'effetto **Riverbero** dopo il profilo, come su un banco
      vero.
    - **Livello** compensa il volume. Come nel plugin, SoundText porta già
      ogni profilo alla stessa sonorità di riferimento (−18 dB) usando il
      valore scritto nel file; i profili più vecchi, che non lo scrivono,
      vengono misurati nello stesso modo in cui lo fa NAM (con il suo
      segnale di riferimento), una volta sola. Così cambiare profilo non fa
      saltare il volume.

    Preset: Neutro, Più spinto (+6 dB d'ingresso), Più pulito (−6 dB).

    Da sapere sui profili NAM:
    - **Formati:** si usano i profili WaveNet di entrambe le generazioni,
      **A1** (i classici *standard*, *lite*, *feather* e *nano*, la grande
      maggioranza dei file pubblicati) e **A2** (la più recente), e anche i
      profili **LSTM**, le reti ricorrenti dei primi tempi di NAM. Molti
      file A2 contengono **più misure** dello stesso modello, dalla più
      leggera alla più completa, perché il plugin possa risparmiare CPU in
      diretta: SoundText non suona in tempo reale e usa sempre la misura
      **completa**, la migliore. Sulla card, accanto alla descrizione,
      compare "formato A2" o "formato LSTM". Il calcolo segue quello del
      motore ufficiale di NAM, verificato confrontando le uscite; con gli
      LSTM le differenze restano sotto i −80 dB (arrotondamenti dei
      calcoli, che una rete ricorrente si porta dietro nel tempo), quindi
      non udibili. Un file di un altro tipo (per esempio le rarissime
      architetture sperimentali ConvNet o Linear) non viene usato e il
      pannello spiega il motivo.
    - **Mono:** il profilo lavora in mono, come il plugin (i due canali
      vengono sommati); gli effetti "spaziali" vanno messi dopo.
    - **Velocità:** una rete neurale è più pesante dell'Amplificatore
      interno: circa un secondo per ogni ritocco nel loop di calibrazione e
      una trentina di secondi, in sottofondo e su più core, per una traccia
      di 3 minuti (profili A1 *standard* e A2; *lite*, *feather* e *nano*
      sono più rapidi, gli LSTM ancora di più: pochi secondi per 3 minuti).
      Il risultato resta in memoria: ritoccare il **Livello**, la **Cassa**
      o gli effetti che vengono dopo non fa ricalcolare la rete, che riparte
      solo se cambia quello che le arriva (le note della traccia,
      l'**Ingresso** o gli effetti prima).
    - **Frequenza:** i profili sono di solito a 48 kHz, come SoundText; se
      un profilo ha un'altra frequenza il suono viene convertito prima e
      dopo.
    - **Salvataggio:** nel file `.st` si salva il percorso, relativo alla
      cartella del progetto: `nam: ingresso=3 cassa=file livello=-2
      nam="profili/Plexi.nam" ir="ir/4x12.wav"`. Tieni i profili vicino al
      progetto se lo sposti; se il file non si trova più, la card lo scrive
      in rosso e il suono passa invariato.

    **Dove trovare i profili NAM.**
    - **Profili consigliati, in un colpo:** **Suoni → Scarica e installa...**, voce *Profili NAM consigliati* (oppure, da terminale nella cartella di
      SoundText, `python3 scarica_profili_nam.py`) scarica 34 profili di
      amplificatori e pedali famosi, circa 11 MB in tutto, nella cartella
      **`profili_nam`** accanto a SoundText (o in `~/SoundText/profili_nam`
      se lì non si può scrivere). La cartella non fa parte del repository:
      ognuno la scarica sul proprio computer. Il comando riscarica solo i
      file che mancano e scrive nella cartella un `LEGGIMI.txt` con
      provenienza e autori. La finestra "Scegli profilo…" si apre già lì.
      I profili vengono dalla raccolta della comunità di NAM su GitHub
      (github.com/pelennor2170/NAM_models, licenza GNU GPL v3):
      - amplificatori (senza cassa: SoundText gliene mette una interna,
        oppure scegline una vera con **Cassa → File IR…**). Puliti e
        crunch: *Fender Twin Reverb* (pulito e vibrato: funk, pop, arpeggi),
        *Vox AC15 - Top Boost* (il "chime" britannico), *Magnatone Super 59*
        (pulito e spinto: blues e country), *Marshall JCM2000* (pulito e
        crunch: rock classico), *Friedman Dirty Shirley Mini* (pulito e
        crunch), *Orange Rockerverb* e *Sovtek MIG50* (stoner e doom). Lead
        e high gain: *Marshall JCM900 - lead* (hard rock e assoli), *Splawn
        Pro Mod* (hard rock e metal anni '80), *Mesa Boogie Mark IV - lead*,
        *Peavey 5150* e *6505+*, *Engl Savage* (metal) e *Meshuggah - djent*
        (metal moderno). *Orange Rockerverb* ed *Engl Savage* sono catture
        del modello di un Axe-FX II, non dell'amplificatore vero;
      - amplificatori **con cassa** (pronti, niente IR): *Bugera 333*
        (pulito e crunch) e *Marshall JVM* (pulito e distorto);
      - pedali, da mettere **prima** di un amplificatore (interno o
        profilo): gli overdrive *Ibanez TS9 Tube Screamer*, *Maxon OD808*
        (l'originale del Tube Screamer), *Boss SD-1*, *Klon Centaur (clone)*
        ed *EarthQuaker Plumes (clone)*; *Boss OS-2* (overdrive e
        distorsione) e *Boss DS-1* (distorsione); i boost per il metal *MXR
        M77*, *Horizon Precision Drive* e *Fortin Grind*; *Boss HM-2 -
        svedese* (death metal), e per il basso *Tech 21 dUg DP3X*. *Maxon
        OD808*, *Boss SD-1*, *MXR M77* e *Precision Drive* sono reti
        "feather", le più leggere: circa metà del tempo di calcolo.
    - **Motore NAM veloce:** i profili NAM si calcolano dentro SoundText;
      con il plugin **Neural Amp Modeler** (LV2, GPL-3.0, voce *Motore NAM
      veloce* della finestra **Suoni → Scarica e installa...**,
      per Linux e Windows a 64 bit) il calcolo è 4-6 volte più veloce, e il
      primo ascolto di un brano con chitarre NAM parte molto prima. Il suono
      è lo stesso (differenza dello 0,2% circa). Senza il plugin, o se non
      risponde, SoundText calcola i profili da sé come prima.
    - **Casse per gli amplificatori senza cassa:** **Suoni → Scarica e installa...**, voce *Casse IR per gli amplificatori NAM*, scarica 20 casse per chitarra
      (risposte all'impulso, meno di 1 MB) nella sottocartella
      **`profili_nam/casse`**, con il testo della licenza e un
      `LEGGIMI.txt`; la finestra "Scegli IR…" si apre già lì. Sono il
      pacchetto *BestPlugins Mega Pack 2* di David Fau Casquel (licenza GNU
      GPL v2 o successiva), preso dal repository di Guitarix
      (github.com/brummer10/guitarix). Ogni file porta il nome
      dell'amplificatore di cui riproduce la cassa (*Mesa Boogie Mark V*,
      *EVH 5150 III*, *Marshall JMP 2203*, *Engl Retro Tube*...). Il
      pacchetto è pensato soprattutto per i suoni distorti: con i profili
      puliti (Fender Twin, Vox AC15) prova più casse, o cercane una adatta
      su Tone3000.
    - **Tone3000** (tone3000.com), il sito di riferimento, con decine di
      migliaia di profili gratuiti (per scaricare può chiedere di creare un
      account gratuito):
      1. cerca l'apparecchio (per esempio "Plexi", "Dumble", "Rectifier",
         "Tube Screamer");
      2. tra i filtri scegli la piattaforma **NAM** e il tipo: *amp* (solo
         amplificatore: serve un IR), *full rig* (amplificatore con cassa,
         pronto) o *pedal*; ordinando per download trovi i più usati;
      3. nella pagina del profilo scarica il file (spesso uno ZIP con più
         varianti: *standard* è la qualità piena, *lite*, *feather* e *nano*
         più leggeri; SoundText li legge tutti, anche A2 e LSTM);
      4. estrai i file `.nam` nella cartella `profili_nam` (o in una
         cartella accanto al progetto) e sceglili dalla card con **Scegli
         profilo…**.
      Su Tone3000 ci sono anche gli **IR** delle casse (tipo *IR*), da usare
      con **Cassa → File IR…**.
    - **Il plugin di Tone3000**, gratuito, porta tutto il catalogo dentro
      SoundText: si sceglie il suono nella finestra del plugin, senza
      scaricare file a mano. È un plugin VST3 e LV2 (anche CLAP, AU e AAX,
      che SoundText non usa) per Linux, Windows e macOS:
      1. scaricalo da tone3000.com/plugin/download e installalo; su Linux
         lo script mette il VST3, l'LV2 e il programma a sé;
      2. nella catena della traccia, **+ Effetto → Plugin → Plugin
         (VST3/LV2)** e scegli il plugin di Tone3000 (scrivi «tone3000»
         nella ricerca); se non compare, indica la sua cartella con
         **Suoni → Cartelle dei plugin VST3...**;
      3. sulla card, **Parametri…** e poi **Interfaccia del plugin…** aprono
         la sua finestra: accedi con l'account gratuito di Tone3000, cerca
         un suono e caricalo.
      Da sapere: per caricare un suono servono l'account e la rete, perché
      il plugin scarica il modello in quel momento; legge solo i profili
      **A2** e gli IR, non i vecchi A1 (che invece il **Profilo NAM** di
      SoundText legge). Come per ogni plugin, il suono lo calcola il
      plugin: prima di un lavoro lungo salva, riapri il progetto e
      controlla che ritrovi il suono scelto.
    - **Tutta la raccolta su GitHub** (circa 260 profili, 108 MB): nella
      pagina github.com/pelennor2170/NAM_models, **Code → Download ZIP**,
      poi estrai i `.nam` che ti interessano in `profili_nam`.
    - **Altri amplificatori a modelli, come plugin**: *AIDA-X*, *Ratatouille*,
      *NeuralRack* e *Proteus* (da **Suoni → Scarica e installa...**) fanno
      lo stesso lavoro del **Profilo NAM**, ma il modello si sceglie nella
      finestra del plugin. Un *modello* è un file con il suono di un
      amplificatore o di un pedale vero: il plugin fa passare la chitarra
      da quel file, e senza un modello caricato non c'è amplificatore.
      Per usarli:
      1. nella catena della traccia, **+ Effetto → Plugin → Plugin
         (VST3/LV2)** e scegli il plugin;
      2. sulla card, **Parametri…** e poi **Interfaccia del plugin…** aprono
         la sua finestra;
      3. lì carica il file del modello (e, se serve, della cassa) dal disco;
      4. chiudi la finestra: la scelta resta nel progetto.

      Che cosa cambia da uno all'altro:
      - **AIDA-X** suona subito: ha già dentro un amplificatore e una
        cassa. Per cambiarli fai clic sul nome del file e scegline un
        altro: modelli `.json` o `.aidax`, casse IR in WAV o FLAC. L'icona
        accanto al nome accende e spegne il modello o la cassa.
      - **Ratatouille** carica uno o due modelli, `.nam` oppure `.json` /
        `.aidax`, e fino a due casse IR. Con due modelli **Blend** li
        miscela; con uno solo non fa nulla. Su Linux c'è in LV2 e in CLAP,
        su Windows in CLAP.
      - **NeuralRack** carica un modello NAM o AIDA-X e la sua cassa IR,
        tutto in un plugin.
      - **Proteus** usa modelli suoi (file `.json` fatti per Proteus: non
        legge i `.nam` né quelli di AIDA-X). **Load Model** fa scegliere la
        *cartella* che li contiene; si scaricano dalla *ToneLibrary* di
        guitarml.com.

      I modelli NAM e AIDA-X si trovano su Tone3000, come i profili qui
      sopra. Tienili in una cartella che non sposti, meglio accanto al
      progetto: di solito il plugin ricorda dove sta il file, e se il file
      sparisce il suono non si ritrova. Se vuoi un amplificatore pronto
      senza scaricare altro, usa *Chameleon* (tre suoni già dentro) o i
      **Profili NAM consigliati**.

    Se un profilo scaricato non suona come ti aspetti: un amplificatore
    senza cassa suona aspro finché non gli dai un IR; un pedale da solo
    suona "piccolo", va messo davanti a un amplificatore; con **Ingresso**
    trovi il punto in cui il profilo reagisce meglio al tuo segnale.

### 19.4 Spazio: delay e riverbero

- **Spazio — Delay** (a tempo, tempo, ripetizioni, mix), **Riverbero** (stanza,
  smorzamento, ampiezza, mix), **Chorus** (velocità, profondità, mix) e
  **Phaser** (velocità, profondità, ritorno, mix).

  Il **Delay a tempo**: nel menu "A tempo" scegli una suddivisione (1/2,
  1/4, 1/4 puntato, 1/4 terzina, 1/8, 1/8 puntato, 1/8 terzina, 1/16) e le
  ripetizioni cadono a tempo col brano, calcolate dal suo BPM; la manopola
  Tempo si spegne e mostra i millisecondi che ne risultano. Cambiando il
  BPM del brano il delay si adegua da solo. Con "Libera (ms)" il tempo si
  regola a mano. Il calcolo usa il tempo **iniziale** del brano: con cambi
  di tempo a metà brano le ripetizioni restano quelle del tempo iniziale.
  L'1/8 puntato (preset "A tempo 1/8 puntato") è il classico eco "a
  cavallo" delle chitarre rock.

### 19.5 Il pannello Effetti

Il **pannello Effetti** si apre dal pulsante FX della traccia (per il
master, dal pulsante FX della riga Master: vedi 20) e resta in
fondo alla finestra (si può ridimensionare trascinando il bordo). Ogni
effetto è una **card** con:
- **⏻** per accenderlo o spegnerlo senza perdere le regolazioni;
- **◀ ▶** per spostarlo prima o dopo nella catena, **✕** per toglierlo;
- i **preset** (es. Compressore "Voce", Delay "Slapback", Riverbero
  "Cattedrale"): scelto un preset puoi ritoccarlo con le manopole, e il
  menu mostra allora **Personalizzato**;
- le **manopole**, con il valore sotto; doppio click sul valore per
  tornare al predefinito.

Finché la catena è vuota il pannello è più basso e al centro c'è **Aggiungi
il primo effetto**.

Nella testata del pannello:
- **Loop** (10 s, da 2 a 30): aprendo il pannello viene scelto un tratto
  da risentire mentre regoli, che diventa anche il loop A-B del brano
  (sul righello). Parte dal box selezionato della traccia, altrimenti dalla
  posizione della testina (o dal primo box della traccia);
- **▶ Ascolta il loop**: ripete il tratto; ogni ritocco si sente **dal
  giro successivo**, senza rifare il resto del brano;
- **Con le altre tracce**: nel loop suona tutto il brano, come nel mix
  finale; togliendolo si sente solo la traccia;
- **Prima / Dopo**: premuto, il loop si sente senza la catena, per
  confrontare (non cambia la traccia);
- **Copia su…**: copia la catena su un'altra traccia;
- **Annulla modifiche**: riporta effetti, riverbero, chorus e ambiente a
  com'erano quando hai aperto il pannello (le singole modifiche restano
  anche in Modifica → Annulla);
- **✕** chiude il pannello: il loop A-B torna quello di prima e la catena
  viene applicata a **tutta la traccia in sottofondo**, così il prossimo
  Play è già pronto (la barra di stato avvisa quando ha finito).

Il pulsante FX mostra quanti effetti sono accesi (es. **FX 3**).

### 19.6 Da sapere

- **Come suona:** una traccia con effetti accesi viene sintetizzata a parte
  e poi elaborata; il risultato resta in memoria, quindi girare una
  manopola rifà solo l'elaborazione (frazioni di secondo), e cambiare
  un'altra traccia non la tocca. Delay e riverbero possono allungare il
  brano con la loro coda.
- **Export:** la catena vale per l'ascolto e l'export WAV; il file MIDI
  non la contiene (il lettore MIDI non ha questi effetti).
- **Salvataggio:** la catena si salva nel file `.st`, in un blocco per
  traccia:
  ```
  Effetti Chitarra:
    compressore: soglia=-20 rapporto=4 attacco=5 rilascio=120 guadagno=4 preset="Voce"
    delay: tempo=250 ripetizioni=25 mix=20 spento
  ```
  (`spento` = effetto presente ma spento). Valori fuori dai limiti vengono
  riportati nei limiti, effetti sconosciuti ignorati.
- **Requisiti:** la catena usa il pacchetto Python `pedalboard`
  (`pip install pedalboard`, già nei requisiti); senza, il pannello mostra
  solo l'Invio rapido e un avviso. L'ascolto del loop richiede lo
  streaming audio (`sounddevice`), come il loop A-B.
- **Un ascolto alla volta:** avviare il loop ferma il brano e l'ascolto
  dei box; premere Play ferma il loop.

## 20. Effetti sul master (mastering)

Oltre alle singole tracce, anche il **mix finale** del brano può passare
per una catena di effetti: è il "mastering", l'ultimo ritocco che rende
il brano più compatto, equilibrato e forte. Il pulsante **FX** della riga
**Master**, in fondo alla colonna delle tracce, apre il pannello Effetti
sul master (etichetta "Master · mix finale"). Si usano gli stessi effetti
e le stesse card delle tracce; quelli più adatti al master sono:
- **EQ a 3 bande:** piccoli ritocchi al tono generale (±1-3 dB);
- **Compressore**, preset **Colla del mix**: compressione leggera
  (rapporto 2:1, attacco lento) che amalgama le tracce;
- **Limiter**, preset **Più forte**: alza il volume del brano senza che i
  picchi superino il tetto di −1 dB. È di solito l'ultimo della catena.

Il pulsante **+ Catena di mastering** aggiunge in un colpo questi tre
effetti, come punto di partenza da regolare a orecchio. Il pulsante FX
del master si accende e mostra quanti effetti sono attivi (es. **FX 3**).

Come per le tracce:
- il **loop di calibrazione** (10 s, dalla testina) fa risentire il mix
  di tutto il brano a ogni ritocco; **Prima / Dopo** confronta il mix con
  e senza la catena del master;
- **Annulla modifiche** riporta la catena a com'era all'apertura, e ogni
  modifica è anche in Modifica → Annulla;
- **Copia su…** copia la catena del master su una traccia; da una traccia
  si può copiare la sua catena sul master ("Master (mix finale)").

Da sapere:
- **Dove vale:** il master si applica all'ascolto del brano, all'export
  WAV del brano e alla base che si sente mentre si registra. Non si
  applica all'export di una singola traccia né all'export MIDI.
- **Anche il loop delle tracce passa per il master:** calibrando una
  traccia la senti già con la catena del master, cioè come nel brano
  finito.
- **Veloce:** il mix prima del master resta in memoria, quindi dopo un
  ritocco al solo master il Play successivo rielabora il mix già pronto,
  senza risintetizzare il brano.
- **Volume master e catena:** lo slider Master (18.2) agisce prima della
  catena, sul volume delle tracce: con un limiter sul master, alzarlo
  rende il brano più "schiacciato" ma non più forte oltre il tetto.
- **Salvataggio:** nel file `.st` la catena del master sta nel blocco
  ```
  Catena master:
    compressore: soglia=-14 rapporto=2 attacco=30 rilascio=200 guadagno=1 preset="Colla del mix"
    limiter: guadagno=6 tetto=-1 rilascio=80 preset="Più forte"
  ```
  (parola diversa da `Effetti`, così non si confonde con una traccia che
  si chiami "Master"). Senza catena il blocco non si scrive.

## 21. Plugin esterni (VST3, AU e LV2)

SoundText può usare i **plugin audio installati sul computer**, sia come
**effetti** nella catena di una traccia o del master, sia come
**strumenti virtuali** che suonano le note di una traccia al posto del
SoundFont.

- **VST3**: su Linux, Windows e macOS. SoundText li cerca nelle cartelle
  standard del sistema (su Linux `~/.vst3` e `/usr/lib/vst3`, su Windows
  `C:\Program Files\Common Files\VST3`, su macOS
  `/Library/Audio/Plug-Ins/VST3`); altre cartelle si aggiungono da
  **Suoni → Cartelle dei plugin VST3...**

  **Plugin VST3 gratuiti consigliati**, per Linux, Windows e macOS: la voce
  *Plugin VST3 gratuiti* di **Suoni → Scarica e installa...** li scarica
  dalle pagine ufficiali e li copia nella cartella VST3 dell'utente, senza
  diritti di amministratore (da terminale: `scarica_strumenti vst3`):
  - **Dexed**: sintetizzatore FM che emula lo Yamaha DX7 (strumento);
  - **Airwindows Consolidated**: oltre 400 effetti Airwindows in un solo
    plugin;
  - **Dragonfly Reverb**: riverberi di sala, stanza e piastra;
  - **LSP Plugins**: compressori, equalizzatori, limiter e delay da studio
    (solo su Linux: non esistono versioni per Windows e macOS).
- **VST2**: SoundText non li carica. pedalboard, la libreria che usa per i plugin, non li supporta e Steinberg non concede
  più l'SDK. Su Windows e macOS [Carla](https://kx.studio/Applications:Carla) incapsula un VST2 come VST3; su Linux
  yabridge carica i VST2 di Windows.
- **Audio Unit (AU)**: solo su macOS. SoundText li cerca in
  `/Library/Audio/Plug-Ins/Components` e `~/Library/Audio/Plug-Ins/Components`
  (i file `.component`, quelli che installano anche GarageBand e Logic), più
  le cartelle aggiunte in **Suoni → Cartelle dei plugin VST3 e AU...**.
  Nell'elenco dei plugin hanno l'etichetta **AU** e si usano come i VST3:
  parametri, finestra del plugin, stato salvato nel brano. Nel file il
  riferimento comincia con `au:` (per esempio
  `ref="au:/Library/Audio/Plug-Ins/Components/TAL-Reverb-4.component"`).

  Un brano con un AU, aperto su Linux o Windows, si apre e suona senza quel
  plugin, con un avviso; il riferimento resta nel file e sul Mac il plugin
  torna. Per questo, **quando un plugin esiste anche in VST3, conviene il
  VST3**: l'opzione **Nascondi gli AU che esistono anche in VST3** (attiva
  all'inizio) nella finestra di scelta lascia nell'elenco solo il VST3. Gli
  AUv3 (estensioni dentro un'app) per ora non compaiono nell'elenco.

  **Effetti Apple.** Ogni Mac ha gratis gli effetti Audio Unit di Apple, e
  SoundText li mette nell'elenco con il produttore *Apple*: **Riverbero**,
  **Riverbero a matrice**, **Delay**, **Equalizzatore a bande**, **EQ
  parametrico**, **EQ grafico**, i filtri (passa-basso, passa-alto,
  passa-banda, shelving, multiplo), **Dinamica**, **Compressore
  multibanda**, **Limiter**, **Distorsione**, **Pitch** e, fra gli
  strumenti, il **Sintetizzatore General MIDI**. Per raggiungerli SoundText
  scrive nella sua cartella delle impostazioni (`Apple AU`) un piccolo file
  per ciascuno, che rimanda all'effetto di sistema: non si installa niente.

- **CLAP**: su Linux, Windows e macOS. SoundText li cerca nelle cartelle
  standard (`~/.clap` e `/usr/lib/clap` su Linux, `Common Files\CLAP` su
  Windows, `/Library/Audio/Plug-Ins/CLAP` su macOS), in quelle della
  variabile `CLAP_PATH` e in quelle aggiunte in **Suoni → Cartelle dei
  plugin VST3...**. Nell'elenco hanno l'etichetta **CLAP**; un file `.clap`
  può contenere molti plugin (LSP ne ha più di cento) e ognuno compare con
  il suo nome. Funzionano effetti e strumenti, con i parametri nella
  finestra **Parametri…** e la latenza del plugin compensata. Nel file il
  riferimento comincia con `clap:` e finisce con l'identificativo del plugin
  (per esempio `ref="clap:/usr/lib/clap/ZamComp.clap|com.zamaudio.ZamComp"`).

  **Interfaccia del plugin…**, nella finestra dei parametri, apre la
  finestra grafica del plugin, come per i VST3: quello che si regola o si
  sceglie lì (anche i preset interni, che non sono parametri) resta nel
  progetto quando la si chiude. Su Linux serve X11 (con Wayland si passa da
  XWayland). Quando un plugin esiste anche in VST3 nell'elenco compare una
  volta sola: l'opzione **Nascondi i CLAP che esistono anche in VST3**
  (attiva) lascia solo il VST3.

- **LV2**: solo su Linux, e serve la libreria di sistema `lilv` (su
  Debian/Ubuntu il pacchetto `liblilv-0-0`, già presente se sono
  installati Ardour, Carla o Guitarix). I plugin LV2 si trovano da soli.
  Per esempio, con `guitarix-lv2` si hanno decine di amplificatori e pedali.

  **Plugin LV2 consigliati su Linux** (gratuiti, nei pacchetti della
  distribuzione):
  - `dragonfly-reverb-lv2`: riverberi di sala, stanza e piastra di ottima
    qualità;
  - `guitarix-lv2`: amplificatori, pedali (Tube Screamer, fuzz, wah,
    tremolo), casse ed effetti per chitarra;
  - `calf-plugins`: Leslie (Rotary Speaker), riverbero, delay, phaser,
    chorus, compressori, equalizzatori, simulatore di nastro;
  - `lsp-plugins-lv2`: compressori, equalizzatori, limiter e delay da
    studio, più campionatori come strumenti;
  - `x42-plugins`: strumenti di misura, equalizzatori e la batteria AVL
    Drums (strumento plugin);
  - `setbfree`: l'organo Hammond con il Leslie, come strumento plugin.

  Su Debian, Ubuntu e derivate si installano tutti insieme con:

  ```bash
  sudo apt install dragonfly-reverb-lv2 guitarix-lv2 calf-plugins lsp-plugins-lv2 x42-plugins setbfree
  ```
- Il formato **VST2** non è supportato.

**Un plugin come effetto**: nel pannello Effetti (19) **+ Effetto →
Plugin (VST3/LV2)** apre l'elenco dei plugin di effetti installati, con la
ricerca per nome. La card del plugin ha:
- le manopole **Mix** (quanto suono elaborato mescolare a quello
  originale) e **Livello** (il volume in uscita), come gli altri effetti;
- **Parametri...**, che apre una finestra con tutti i controlli del
  plugin; le modifiche si sentono subito nel loop di ascolto del
  pannello;
- **Cambia...** per sostituirlo con un altro plugin.

Nella finestra dei parametri, **Interfaccia del plugin...** apre la
finestra grafica del plugin stesso (solo VST3). Quando la chiudi, le
regolazioni fatte lì restano nel progetto.

**Un plugin come strumento**: **Traccia → Strumento plugin → Scegli (VST3/LV2)...**,
oppure il tasto destro sul nome della traccia. Scegli uno strumento
virtuale (synth, pianoforte campionato...) e poi regola i suoi parametri.
Le note della traccia le suona il plugin: il **volume** della traccia
agisce sulla forza delle note, il **pan** sulla posizione nello stereo, e
gli effetti della traccia si applicano dopo il plugin. Per tornare al
SoundFont scegli **Nessuno: usa il SoundFont**. Sotto il nome della
traccia compare il nome del plugin.

Alcuni plugin LV2 caricano un file: per esempio sfizz LV2 suona un
**file SFZ**. Nella finestra dei parametri queste proprietà hanno una
riga con **Sfoglia...** e **Togli**; il file scelto resta nel progetto.

**Scarica e installa.** **Suoni → Scarica e installa...** apre
una finestra con tutto quello che SoundText sa scaricare: gli strumenti
campionati SFZ (piano, Rhodes, sax, batterie, bassi, archi e altri), i
plugin VST3 gratuiti, i profili NAM e le casse IR, il motore NAM veloce e
il motore SFZ interno. Per ogni voce dice dimensione, licenza e se è già
installata; si spuntano le voci e **Installa** le scarica in sottofondo,
con l'avanzamento e un registro; **Ferma** interrompe (il download
riprende la volta dopo). È lo stesso lavoro di `scarica_strumenti.py` dal
terminale. Il motore SFZ interno arriva già compilato (pochi MB) per
Linux x86_64, Windows e macOS; solo dove non c'è (per esempio Linux su ARM)
si compila sul computer: se mancano git, cmake o il compilatore la finestra
chiede se installarli, e se rispondi sì li installa prima di compilare (apt
su Linux, winget su Windows, gli strumenti di Xcode su macOS). Su Linux
7-Zip e Surge XT si installano con apt: la password di
amministratore la chiede una finestra del sistema, una volta sola (se il
sistema non ha pkexec, la voce si installa dal terminale con
`./scarica_strumenti.sh host`).

Altre cose che la finestra sa fare:
- **Tutto un gruppo con un clic:** le righe *Strumenti campionati (SFZ)*,
  *Orchestra* e *Altri strumenti SFZ (grandi)* hanno una casella propria che
  spunta o toglie tutti gli strumenti del gruppo (è spuntata a metà se ne
  hai scelti solo alcuni).
- **Orchestra:** gli archi, i legni, gli ottoni e le percussioni di *VSCO 2
  CE* e il vibrafono, i clavicembali e le percussioni di *VCSL*, di Versilian
  Studios (CC0, da circa 100 a 670 MB per gruppo). Si scaricano solo i file
  `.sfz` del gruppo e i campioni che usano, uno per uno e senza git. I file
  vanno in `~/Strumenti/sfz/vsco-archi`, `vsco-legni`... e si suonano con lo
  strumento SFZ interno (per esempio `FluteSusVib.sfz` per un flauto): la
  finestra **Strumento plugin (VST3/LV2)...** di una traccia propone da
  sola il file adatto al suo strumento (*Orchestra: FluteSusVib.sfz* per
  una traccia `[Flauto]`), o dice quale gruppo scaricare se non c'è. I
  file di VSCO sono alzati di 8 dB, perché suonino forti come i suoni
  General MIDI, e nei timpani i campioni piani del tamburo più grave e del
  più acuto sono alzati, e il grave passa al campione forte da dinamica 61
  come gli altri: in VSCO a dinamica media quasi non si sentivano, e
  crescendo la dinamica il suono saltava; quelli con i keyswitch non ci sono, perché cambiano
  articolazione con note che la notazione non manda.
- **SoundFont General MIDI:** *FluidR3 GM* (MIT, ~150 MB, quello che
  SoundText propone al primo avvio), *MuseScore General* (MIT, ~38 MB, il
  più completo), *TimGM6mb* (GPL-2.0, ~6 MB, leggero) e il kit di batteria
  *FreePats GM, percussioni* (GPL-3.0, ~15 MB). Vanno nella cartella dei
  SoundFont di SoundText, con il file della licenza accanto: si scelgono da
  **Suoni → SoundFont** o per un singolo strumento.
- **Plugin VST3 gratuiti:** oltre a Dexed, Airwindows e Dragonfly Reverb,
  il sintetizzatore *OB-Xf*, il waveshaper *Wolf Shaper* e, per la
  chitarra, *ChowTapeModel*, *ChowCentaur* e *ChowMatrix*. Su Windows i
  plugin Chow esistono solo con il loro installer: la finestra lo avvia e
  Windows chiede di confermare. Sempre per la chitarra, tre amplificatori
  a reti neurali (GPL-3.0): *Chameleon*, con tre suoni pronti, *AIDA-X*,
  con un amplificatore e una cassa già dentro, e *Proteus*; negli ultimi
  due altri modelli si caricano dalla loro finestra (**Interfaccia del
  plugin…**, vedi **19.3**). *BYOD* compone una catena di
  distorsioni, pedali e amplificatori, e *NeuralRack* (Linux e Windows)
  suona un modello NAM o AIDA-X con la sua cassa. Su Windows Chameleon,
  Proteus, BYOD e ChowKick hanno solo l'installer. Ci sono poi i
  sintetizzatori *JC-303* (clone del TB-303), *Six Sines* (FM) e
  *ChowKick* (cassa), e gli effetti *Zam* (compressori, equalizzatori,
  delay, gate).
- **Plugin CLAP gratuiti (senza un VST3)**: *Ratatouille* (Linux e
  Windows), un amplificatore per chitarra che carica e miscela modelli NAM
  e AIDA-X, scelti dalla sua finestra. Va nella cartella CLAP dell'utente.
- **Plugin LV2 gratuiti** (solo Linux): *Dragonfly Reverb*, *LSP Plugins*,
  *Wolf Shaper*, il sintetizzatore di batteria *Geonkick* e *Ratatouille*,
  nella cartella `~/.lv2`. Se manca la libreria lilv, la finestra chiede se
  installarla.
- **Sorgenti...** (anche da **Opzioni → Sorgenti dei download...**): gli
  indirizzi da cui si scarica ogni voce, modificabili con un doppio clic,
  per esempio per usare un mirror. Quelli cambiati sono in grassetto;
  **Ripristina l'originale** e **Ripristina tutti** tornano a quelli di
  SoundText. Valgono per le installazioni avviate da SoundText.

**Strumento SFZ interno.** Un file `.sfz` (strumento campionato, come
quelli di **Suoni → Scarica e installa...**) si può suonare anche senza
plugin: nell'elenco degli strumenti scegli **Strumento SFZ (interno)...**
e poi il file. Lo suona la libreria del motore **sfizioso** (o di
**sfizz**), che si installa una volta da **Suoni → Scarica e installa...**,
voce *Motore SFZ interno*: è già compilato (pochi MB, e negli installer e
nell'AppImage c'è già); dove non c'è pronto si compila sul computer in
circa 5 minuti e, se mancano git, cmake o il compilatore, la finestra
propone di installarli. Senza la libreria, la voce compare in grigio. Da
terminale, `scarica_strumenti.py libreria --compila` la compila comunque. Questo strumento non ha parametri:
"Parametri dello strumento plugin..." fa scegliere un altro file. Sotto il
nome della traccia compare il nome del file con "(SFZ)"; se modifichi il
file `.sfz`, il brano viene ricalcolato.

**Note che lo strumento SFZ non suona.** Un file `.sfz` suona solo i tasti
(e le dinamiche) per cui ha dei campioni: i timpani di VSCO 2 CE, per
esempio, solo da `c*2` a `c*4`, mentre il SoundFont General MIDI suona
qualunque nota. Se una traccia ha note che il suo `.sfz` non suona,
SoundText lo dice: il nome dello strumento sotto la traccia diventa ambra
con ⚠, e il tooltip dice quante note restano mute, quali e da dove a dove
suona il file; la riga sotto l'editor lo ripete per la traccia aperta, e
premendo Play la barra di stato elenca le tracce con note mute. Per farle
suonare, scegli un altro file o sposta le note con **Ottava della
traccia...** (menu ⋯ della traccia, o un clic sull'avviso sotto l'editor):
sposta di una o più ottave tutte le note della traccia, in tutti i box,
dice mentre scegli da dove a dove vanno e quante ne restano mute, e
**Ottava consigliata** sceglie quella con meno note mute. I pattern
richiamati non cambiano: il box li richiama un'ottava sopra o sotto
(`%nome+12`), così restano com'erano per le altre tracce. Annulla
(Ctrl+Z) torna indietro.

Il progetto `.st` ricorda il plugin di ogni traccia e di ogni effetto,
con i suoi parametri. Aprendo il progetto su un altro computer, i VST3
vengono cercati per nome del file nelle cartelle dei plugin.

**Se un plugin non funziona.** I plugin girano in un processo separato da
SoundText: se uno si blocca o si chiude in modo anomalo, SoundText resta
aperto. Il plugin viene segnato come **"non risponde"** fino al prossimo
avvio dell'app. Un effetto che non funziona lascia passare il suono
invariato. Una traccia il cui strumento plugin non funziona suona con il
SoundFont, e il motivo finisce nel file di log (Aiuto). Alcuni plugin non
si possono proprio caricare: nell'elenco compaiono in grigio, con il
motivo accanto: passa il mouse sul nome per leggerlo (per esempio "non
risponde", o un plugin che accetta solo audio mono). Un plugin che non ha
risposto o si è chiuso alla prima ricerca (succede con plugin grandi,
come Surge XT, su un computer lento) si riprova da solo alla ricerca
seguente; per gli altri errori usa **Aggiorna elenco**.

**Limiti**:
- gli strumenti plugin suonano nell'ascolto del brano, nel loop del
  pannello Effetti e nell'export WAV; le anteprime veloci (nota della
  tastiera, ascolto di un pattern, accordo scelto con il doppio click)
  usano ancora il SoundFont;
- l'export MIDI e MusicXML contiene le note, non il suono del plugin;
- dei plugin LV2 si salvano i valori dei parametri e i file scelti, non
  il resto dello "stato" interno;
- alla prima ricerca SoundText deve sapere che cosa è ogni VST3: lo legge
  dal bundle quando il bundle lo dice (file `moduleinfo.json`, come in
  Dexed, Airwindows e LSP), altrimenti carica il plugin una volta, e può
  volerci un po'; intanto la finestra mostra già i plugin noti. Poi l'elenco si ricorda finché un plugin non cambia
  (**Aggiorna elenco** rifà la ricerca).

## 22. Re-amping: un simulatore esterno

Per chitarra e basso SoundText ha già tutto dentro:
- l'**Amplificatore** e la **Distorsione** (19.2), per bozze e basi;
- i **Profili NAM** (19.3), catture di amplificatori e pedali veri, con le
  casse IR: la strada per un suono da studio;
- i **plugin VST3 e LV2** come effetti (21): per esempio gli amplificatori
  e i pedali di Guitarix (`guitarix-lv2`, su Linux) o un simulatore VST3,
  su ogni sistema.

Il **re-amping** serve quando il simulatore che vuoi usare non si può
caricare in SoundText: un programma a sé (Guitarix completo, GarageBand),
un plugin in un formato che SoundText non apre (AU su macOS, CLAP, VST2),
oppure quando preferisci rifinire la chitarra in un altro programma di
registrazione. La traccia esce da SoundText senza effetti, passa dal
simulatore e rientra nel brano come traccia audio.

**Il flusso, su qualunque sistema:**
1. Registra la chitarra **pulita** (ingresso INST/Hi-Z della scheda audio,
   senza amplificatore) in una traccia audio, oppure scrivila a note.
2. Tasto destro sul nome della traccia → **Esporta WAV asciutto (per il
   re-amping)...**
3. Nel programma esterno applica al file il simulatore scelto e salva il
   risultato in un nuovo WAV.
4. In SoundText crea una **traccia audio** (es. "Chitarra ampli") e
   **Importa file audio...**: su una traccia vuota la clip va all'inizio,
   quindi a tempo col brano. Metti in **Mute** la traccia originale (o
   tienile entrambe, per mescolare pulito e amplificato).

Se il simulatore aggiunge un ritardo (succede in tempo reale, non
nell'elaborazione offline), sposta di poco la clip o accorciane l'inizio
trascinandone il bordo.

**Linux — Guitarix** (gratuito, simulazione dei circuiti a valvole di
amplificatori e pedali, casse e IR). I suoi plugin LV2 si usano
**direttamente in SoundText** come effetti (21), senza re-amping: sono nel
pacchetto `guitarix-lv2` su Debian e Ubuntu, insieme al programma
(`guitarix`) su altre distribuzioni (`sudo dnf install guitarix`,
`sudo pacman -S guitarix`). Il re-amping serve per il programma Guitarix
completo, in due modi:
- **offline (consigliato):** apri il WAV asciutto in **Audacity** o in
  **Ardour** e applica i plugin di Guitarix come effetto, poi esporta;
  nessun collegamento audio da configurare;
- **in diretta:** avvia Guitarix (con PipeWire, se serve, `pw-jack
  guitarix`), collega con **qpwgraph** o **Helvum** la chitarra all'ingresso
  di Guitarix e la sua uscita al registratore; per registrare
  direttamente in SoundText scegli come scheda audio l'ingresso di PipeWire.

**Windows e macOS** (Guitarix funziona solo su Linux):
- **Neural Amp Modeler (NAM)**: i profili `.nam` si usano già in SoundText
  (19.3), su tutti i sistemi. Il plugin NAM (VST3/AU) e il programma a sé
  servono per suonare in diretta, con la chitarra collegata;
- **AIDA-X**: gratuito, simile a NAM e più leggero, anche su Linux;
- **GarageBand** (macOS): gratuito, amplificatori e pedali già inclusi;
- per applicare un plugin al WAV asciutto va bene **Audacity** (gratuito,
  VST3 su tutti i sistemi, AU su macOS), oppure un programma di
  registrazione come **Reaper**.

In diretta, NAM e AIDA-X funzionano anche come programmi a sé: la chitarra
entra nel simulatore e SoundText registra l'uscita (con un collegamento
audio virtuale, o registrando in un altro programma e importando il file).

---

# Parte 5 — Suonare, registrare, importare ed esportare

## 23. Suona con la tastiera (tastiera del computer o tastiera MIDI)

Menu **Traccia → Suona con la tastiera in questa traccia...** (anche come
voce "Suona con la tastiera..." del menu **⋯** della traccia, e come
**Suona con la tastiera...** nel dialogo **Componi →
Gestisci libreria pattern**): registra una performance suonata dal vivo con
la tastiera del computer — usata come se fosse un piccolo strumento
musicale — e la converte in notazione, con lo stesso flusso finale
(anteprima modificabile, **▶ Ascolta**, Inserisci/Annulla) del dialogo di
importazione audio (sezione 25), di cui è il pendant "strumento suonato
dal vivo" invece che "audio registrato/caricato".

- **Disposizione tastiera** (layout italiano): tre righe di 12 tasti
  ciascuna, ognuna un'ottava sopra la precedente, percorse cromaticamente a
  partire da Do — riga numerica (`1`...`0`, `'`, `ì`) sull'ottava scelta col
  selettore "Ottava" del dialogo, riga `Q`...`P`, `è`, `+` un'ottava sopra,
  riga `A`...`L`, `ò`, `à`, `ù` due ottave sopra. La legenda esatta (con
  l'ottava effettiva di ciascuna riga) è sempre visibile nel dialogo.
- **Indipendenza dalla lingua della tastiera**: le note (tre righe sopra) e
  la fila qualità accordi (`Z X C V B N M , . /`, sezione successiva) sono
  agganciate alla POSIZIONE fisica del tasto premuto, non al carattere che
  produce — cambiando la lingua/il layout di sistema (es. da italiano a
  US/UK/tedesco) gli stessi tasti fisici continuano a suonare le stesse
  note, anche se il carattere stampato sul tasto (o prodotto digitando
  altrove) è un altro. Copre 45 dei 46 tasti coinvolti: l'unico escluso è
  l'ultimo tasto della riga `A`...`L` (quello che produce `ù` su layout
  italiano — un tasto "extra" dei layout ISO europei senza equivalente
  univoco su tastiera US, la cui posizione fisica esatta non è determinabile
  in modo affidabile su tutti i layout). Per quel tasto è comunque
  disponibile un ripiego: **Invio** (sia quello principale sia quello del
  tastierino numerico) suona sempre la stessa nota di `ù`, qualunque sia il
  layout attivo — Invio non è un tasto-carattere, quindi la sua posizione è
  già di per sé indipendente dal layout. Verificato su Linux (X11 e
  Wayland); su Windows e macOS si basa sugli stessi standard documentati ma
  non è stato possibile verificarlo interattivamente in fase di sviluppo —
  se un tasto risultasse fuori posto su quelle piattaforme, segnalalo.
- **Accordi al volo**: tenendo premuto un tasto della fila `Z X C V B N M , . /`
  insieme al tasto-nota (una qualunque delle tre righe sopra) si suona
  l'accordo corrispondente invece della nota singola:

  | Tasto | Qualità | Intervalli |
  |---|---|---|
  | `Z` | Maggiore | 1 - 3 - 5 |
  | `X` | Minore | 1 - ♭3 - 5 |
  | `C` | 7ª Dominante | 1 - 3 - 5 - ♭7 |
  | `V` | Minore 7 | 1 - ♭3 - 5 - ♭7 |
  | `B` | Maggiore 7 | 1 - 3 - 5 - 7 |
  | `N` | Sospeso (sus4) | 1 - 4 - 5 |
  | `M` | Aggiunta 9ª (add9) | 1 - 3 - 5 - 9 |
  | `,` | Diminuito 7 | 1 - ♭3 - ♭5 - 𝄫7 |
  | `.` | Power Chord | 1 - 5 - 8 |
  | `/` | Basso profondo | nota + ottava sotto (non un vero accordo) |

  Il tasto-qualità va tenuto premuto PRIMA/insieme al tasto-nota (premerlo
  dopo non "aggiorna" retroattivamente una nota già suonata); se si tengono
  premuti più tasti-qualità insieme, vince l'ultimo premuto ancora attivo.
  Come per le note, questa fila non dipende dal layout scelto (Cromatica/
  Scala della tonalità/Jankó): funziona identica in qualunque modalità.
- **Tasti esecutivi**:
  - `Bloc Maiusc` (**Sustain**, tenuto premuto): la nota/accordo resta
    udibile e la sua durata nella traccia registrata resta aperta anche dopo
    aver rilasciato il tasto-nota, finché non si rilascia anche
    `Bloc Maiusc` — utile per accordi tenuti mentre si preme già la nota
    successiva. Nota: il LED di Bloc Maiusc della tastiera potrebbe comunque
    accendersi/spegnersi ad ogni pressione (dipende da sistema/driver): non
    influisce sul funzionamento, è solo un effetto collaterale innocuo.
  - `L-Alt` (**Strumming**, tenuto premuto): quando si preme un tasto-nota
    con un accordo attivo (fila qualità), le note dell'accordo non partono
    più tutte insieme ma in rapidissima sequenza (circa 20 ms l'una
    dall'altra), come una pennata di chitarra — restano comunque tutte
    udibili finché il tasto-nota non viene rilasciato (solo l'attacco è
    scaglionato, non la fine).
  - `L-Maiusc` (**Bending**, tenuto premuto): imita un vero bending
    chitarristico su una nota singola — dal vivo si sente la nota salire
    gradualmente di un tono intero (rampa di ~120 ms, non un salto secco) e,
    al rilascio, ridiscendere altrettanto gradualmente prima di fermarsi
    (~80 ms), proprio come rilasciare la piegatura di una corda. Nella
    traccia registrata viene catturato come un vero portamento/slide (stessa
    sintassi di `c*4>d*4`), che viene riprodotto/esportato in MIDI con un
    pitch bend continuo, non due note distinte. Si applica in questa forma
    solo a una nota singola (nessun accordo della fila qualità né basso
    profondo attivi, e non insieme all'Arpeggiatore): su un accordo, o con
    l'Arpeggiatore attivo, ricade su un più semplice scarto fisso di 2
    semitoni applicato subito a tutte le note.
  - `L-Ctrl` (**Inversione**, tenuto premuto): sposta la nota più grave
    dell'accordo un'ottava sopra (1ª inversione), per passaggi armonici più
    fluidi. Si applica solo agli accordi (fila qualità attiva), non alle
    note singole.
  - `Tab` (**Piano/Forte**): commuta la dinamica delle note suonate da quel
    momento in poi — attivo = Piano (velocity 60), disattivo = Forte
    (velocity 110, stato di partenza). A differenza degli altri tasti
    esecutivi non va tenuto premuto: un tocco commuta lo stato.
  - **Barra spaziatrice** (**Arpeggiatore**, tenuta premuta): ogni
    tasto-nota premuto DA QUEL MOMENTO IN POI (uno già suonato prima di
    premere la barra continua invece normalmente, senza essere arpeggiato
    retroattivamente) entra in un pool condiviso le cui altezze vengono
    suonate una alla volta, in ciclo continuo, a un sedicesimo del tempo
    del progetto — tenendo premuti più tasti-nota (o un accordo con la fila
    qualità) si sente/registra un arpeggio che attraversa tutte le loro
    note. Il pool si aggiorna dal vivo se si aggiungono/tolgono tasti-nota
    mentre la barra resta premuta.

  Tutti i tasti esecutivi tenuti premuti (Sustain/Strumming/Bending/
  Inversione/Arpeggiatore) vanno tenuti PRIMA o insieme al tasto-nota:
  premerli dopo non ha effetto retroattivo su una nota già in corso.

  Nota tecnica: Qt non distingue in modo portabile il tasto sinistro da
  quello destro di Ctrl/Alt/Maiusc, quindi questi rispondono a Ctrl/Alt/
  Maiusc in generale (qualunque lato), non solo alla copia sinistra
  descritta sopra.
- **Traccia percussiva**: se lo strumento di destinazione è percussivo, le
  tre righe fisiche (numerica, Q, A - le stesse usate per le note, vedi
  sopra) suonano invece i 36 identificatori percussivi elencati nella
  sezione 12, nello stesso ordine con cui compaiono nella legenda del
  dialogo (che mostra a video quale tasto produce quale suono), senza
  ottava.
- **Feedback sonoro immediato**: mentre si registra o si preme **Suona senza registrare**, ogni tasto premuto si sente subito, sintetizzato
  in tempo reale con lo strumento di destinazione — a differenza del resto
  della riproduzione dell'app, sempre offline (vedi sezione 3), qui serve
  latenza minima. Se la traccia ha uno strumento plugin (Strumento SFZ
  interno, LV2 o VST3), i tasti li suona quello, con il suono che avrà la
  traccia; lo strumento si comincia a caricare all'apertura del dialogo e,
  se non si apre, si usa il SoundFont (il dialogo lo segnala). Se la libreria FluidSynth o un SoundFont non sono disponibili, si
  può comunque registrare/suonare, semplicemente senza sentire i tasti (il
  dialogo lo segnala).
- **Tempo, Metrica, Metronomo e Quantizzazione**: stessi controlli e stesso
  significato del dialogo di importazione audio (sezione 25) — il
  metronomo (sezione 3.3) è particolarmente utile qui per suonare a tempo
  prima della quantizzazione.
- **Tonalità**: mostra la tonalità del progetto (sezione 8.3) già
  all'apertura del dialogo, e si può cambiare direttamente da qui — stesso
  campo `project.key` della toolbar principale (non una copia): modificarla
  nel dialogo si riflette anche nella toolbar una volta chiuso il dialogo, e
  viceversa. Cambiarla aggiorna subito il layout "Scala della tonalità" (vedi
  sotto), se attivo.
- **Disposizione**: selettore della disposizione dei tasti-nota, disattivo se lo
  strumento è percussivo (le percussioni usano sempre i tasti `1`-`9`).
  Si può cambiare anche a registrazione o prova già in corso, come l'Ottava.
  Opzioni disponibili:
  - **Cromatica** (predefinita): comportamento descritto sopra, 12 semitoni
    per riga, 3 ottave totali.
  - **Scala della tonalità (diatonica/pentatonica/blues)**: richiede una
    tonalità impostata nella toolbar principale (sezione 8.3) — se non
    impostata (o non valida), ricade automaticamente sulla cromatica, senza
    bloccare la selezione. Ogni riga di tasti percorre solo le note della
    scala scelta invece delle 12 cromatiche, così i tasti suonano sempre
    "in tonalità", utile per improvvisare senza dover scegliere a orecchio
    le note giuste: **diatonica** usa le 7 note della scala maggiore o
    minore naturale della tonalità; **pentatonica** le sue 5 note maggiori
    o minori (più "sicura" per l'improvvisazione, quasi impossibile suonare
    una nota stonata); **blues** le 6 note della scala blues (pentatonica
    minore + quinta diminuita di passaggio), sempre le stesse a partire dalla
    tonica indipendentemente dal modo maggiore/minore. Più corta è la
    scala, più ottave copre la tastiera con gli stessi 12 tasti per riga
    (la diatonica arriva a ~3,6 ottave, la blues a ~3,8, la pentatonica a
    ~4,2).
  - **Jankó (isomorfa)**: disposizione a toni interi alternati tra le righe
    (riga numerica e riga A suonano le stesse note, la riga Q le note
    intermedie un semitono sopra), indipendente dalla tonalità: una data
    forma di accordo/intervallo suona sempre identica ovunque sulla
    tastiera, comoda per chi la conosce già da altri strumenti/software.
    Copre 2 ottave piene (meno della cromatica): è il prezzo
    dell'isomorfismo, non un difetto.
- **Con le altre tracce** (rispetta Solo/Mute): casella
  facoltativa (non spuntata di default). Se spuntata, sia mentre si suona
  dal vivo (Registra/Suona) sia mentre si riascolta l'anteprima registrata
  si sentono anche le altre tracce del progetto, con lo stesso stato
  Solo/Mute che hanno in quel momento nel mixer — utile per suonare o
  valutare la nuova parte nel contesto dell'arrangiamento invece che in
  isolamento. La traccia di destinazione stessa non viene mai duplicata: se
  il dialogo è stato aperto per una traccia già esistente, il suo
  contenuto attuale resta escluso dall'ascolto di sottofondo, così non si
  sovrappone a quanto si sta registrando/riascoltando al suo posto. Se non
  spuntata: comportamento di sempre, si sente solo lo strumento corrente.
  La casella è disattivata durante la registrazione/prova stessa (va
  decisa prima di premere Registra o Suona).
- **Registra** avvia/ferma la cattura della performance; **Suona senza
  registrare** la prova soltanto. Fermare la registrazione genera l'anteprima
  quantizzata, disegnata e (con **Modifica come testo**) modificabile, riascoltabile come nell'importazione
  audio, prima di confermare con Inserisci. Nella traccia (a differenza dei
  pattern, dove sostituisce sempre il corpo) il risultato viene accodato al
  contenuto già presente invece di sovrascriverlo, per non perdere musica
  scritta a mano o importata in precedenza.

### Tastiera MIDI

Nello stesso dialogo si può suonare con una **tastiera MIDI** vera
(collegata via USB o con un'interfaccia MIDI), insieme o al posto della
tastiera del computer:

1. collega la tastiera **prima** di aprire il dialogo (se la colleghi dopo,
   premi **⟳** accanto al menu **Tastiera MIDI**);
2. nel menu **Tastiera MIDI** scegli la tastiera: con una sola tastiera
   collegata è già scelta, e SoundText si ricorda l'ultima usata;
3. premi **Registra** (o **Suona**, per provare) e suona. Come per la
   tastiera del computer, le note contano solo mentre Registra o Suona
   sono attivi.

Rispetto alla tastiera del computer:
- **dinamica vera**: la velocity di ogni tasto (quanto forte lo premi)
  diventa il `@` della nota;
- **accordi** suonati direttamente, un tasto per nota (la fila degli
  accordi al volo resta per la tastiera del computer);
- **pedale del sustain**: tiene le note come il tasto del sustain; la
  durata registrata arriva fino al rilascio del pedale;
- **leva del pitch bend**: si sente dal vivo; se durante una nota sale o
  scende di almeno un semitono, la nota viene registrata come slide
  (`a*4>b*4`) verso l'altezza raggiunta (escursione standard ±2 semitoni);
- **percussioni**: su una traccia di batteria le note seguono la mappa
  General MIDI (36 cassa, 38 rullante, 42 hihat chiuso, 46 hihat aperto...),
  come i pad delle tastiere e delle batterie elettroniche; le note fuori
  mappa si ignorano;
- l'**arpeggiatore** (barra spaziatrice tenuta sulla tastiera del computer)
  arpeggia anche le note della tastiera MIDI.

Serve il pacchetto Python **python-rtmidi** (nei requisiti: lo installano
già gli script di installazione; a mano `pip install python-rtmidi`). Se
manca, o se il sistema MIDI non risponde, il menu è disattivato e accanto
c'è il motivo. Se la tastiera non compare nell'elenco: controlla il cavo e
che sia accesa, premi **⟳**; su Linux `aconnect -l` elenca i dispositivi
MIDI visti dal sistema. Una tastiera aperta da un altro programma (per
esempio un sequencer) su Windows può risultare occupata: chiudi l'altro
programma.

## 24. Tracce audio (voce, chitarra, tastiera registrate)

Oltre alle tracce con notazione, un brano può contenere **tracce audio**:
file audio veri (una voce registrata al microfono, una chitarra elettrica
o una tastiera collegate con il jack alla scheda audio) che suonano insieme
alle altre tracce. A differenza dell'importazione audio (25) il file
**non viene convertito in note**: si sente così com'è.

Una traccia audio si riempie in due modi: **registrando** direttamente in
SoundText mentre suona il resto del brano (vedi "Registrare" qui sotto),
oppure **importando** file registrati con un altro programma.

- **Creare una traccia audio**: **+ Aggiungi traccia → Traccia audio...**,
  o menu **Traccia → Aggiungi → Traccia audio...**. Nella sua testata compare
  come "Audio", con Volume/Pan/Mute/Solo come le altre (volume 100%
  = livello originale del file, fino a 200% ≈ +6 dB).
- **Importare un file**: menu **Traccia → Importa in questa traccia → File audio come clip...** (o **⋯ → Importa file audio...** sulla traccia audio)
  aggiunge il file come **clip** in coda alla traccia.
  Nella vista Struttura brano: doppio click su un punto vuoto della riga,
  oppure tasto destro → **Importa file audio qui...** per metterla in un
  punto preciso. I `.wav` si leggono sempre (anche a 32 bit float); mp3,
  m4a, flac, ogg e aiff li legge il decodificatore di Qt Multimedia
  incluso in PySide6 (o `ffmpeg`, se c'è), e si ricampionano a 48 kHz
  senza perdite sugli acuti.
- **Clip nella vista Struttura brano**: ogni clip è un box con la forma
  d'onda, largo quanto la parte del file che suona. Si trascina come i box
  di notazione (agganciandosi al beat); doppio click per rinominarla; tasto
  destro per Play (anteprima della sola clip), Rinomina, **Guadagno clip
  (dB)**, Duplica, Taglia/Copia/Incolla (una clip audio si incolla solo in
  una traccia audio) ed Elimina. Tutto si annulla con Ctrl+Z.
- **Tagliare inizio e fine**: porta il mouse su un bordo del box (il
  cursore diventa ↔) e trascinalo. L'audio resta dov'è nel tempo: si
  nasconde (o si ritrova) solo l'inizio o la fine del file. Il taglio si
  aggancia al sedicesimo (1/4 di beat); tenendo premuto **Shift** è libero.
  Trascinando il bordo sinistro verso sinistra si ritrova anche l'audio
  registrato durante il conteggio (utile per una nota d'attacco suonata in
  anticipo). Per valori esatti: tasto destro → **Taglio preciso
  (secondi)...**. Il file non viene mai modificato.
- **Dividere una clip**: tasto destro nel punto in cui dividerla →
  **Dividi qui**: diventa due clip consecutive dello stesso file, che si
  possono spostare, tagliare o eliminare separatamente (per esempio per
  togliere un errore a metà ripresa).
- **Dissolvenze**: con il mouse sul box compaiono due maniglie bianche
  agli angoli in alto; trascina quella di sinistra verso destra per la
  dissolvenza in entrata, quella di destra verso sinistra per quella in
  uscita. La forma d'onda e una curva scura mostrano l'effetto. Per valori
  esatti e per la forma (**Lineare** o **Equal power**, senza calo di volume
  a metà, adatta alle dissolvenze incrociate): tasto destro →
  **Dissolvenze...**. Anche senza dissolvenze, ogni bordo di clip ha una
  microdissolvenza di 5 ms che toglie il clic di un taglio a metà di un
  suono (anche nel punto di una divisione).
- **Quantizza l'audio...** (tasto destro): per una ripresa suonata un po'
  fuori tempo (batteria, chitarra ritmica). SoundText trova gli attacchi,
  taglia la clip poco prima di ognuno e sposta i pezzi verso la griglia
  scelta, con **Forza**, **Finestra** e **Swing** come per le note (vedi
  "Regola la quantizzazione"). Dove un pezzo spostato finisce sopra il
  successivo si accorcia fino a lì, con una dissolvenza incrociata breve;
  dove si apre un vuoto resta silenzio. Il file non cambia, e un solo
  Ctrl+Z annulla tutto.
- **Rimuovi i silenzi...** (tasto destro): per una ripresa con lunghe pause
  (voce, assolo). Dove il livello resta sotto la **Soglia** (−45 dB) per
  almeno la durata scelta (300 ms), la clip si divide e il pezzo vuoto
  sparisce: niente fruscio, respiri o rumori fra una frase e l'altra. Ogni
  pezzo comincia poco prima del suo attacco (**Margine**, 50 ms) e resta
  dove suonava. Il dialogo mostra subito quanti pezzi restano e quanti
  secondi si tolgono. Il file non cambia, e un solo Ctrl+Z annulla tutto.
- **Unisci i pezzi in una clip (N)** (tasto destro su uno dei pezzi):
  quantizzazione, comping e tempo fisso lasciano tanti box. Questa voce
  mette i pezzi vicini della stessa ripresa in un file nuovo, che suona
  esattamente come loro (dissolvenze, guadagno e time-stretch compresi),
  al loro posto: la vista torna leggera. I file di partenza restano.
- **Spostare il contenuto (slip)**: **Alt+trascina** il box per far
  scorrere l'audio dentro la clip, lasciandone fermi inizio e lunghezza (per
  esempio per allineare un attacco al beat dopo averla tagliata). Se il
  desktop usa Alt+trascina per spostare le finestre (succede su alcuni
  desktop Linux), usa **Ctrl+Alt+trascina**.
- **Normalizza (picco a −1 dB)** (tasto destro): imposta il guadagno della
  clip perché il suo picco arrivi a −1 dB.
- **Dissolvenza incrociata automatica**: dove una clip comincia prima che
  la precedente della stessa traccia finisca, le due si incrociano per
  tutta la sovrapposizione (a potenza costante), e la zona è disegnata a
  X. Vale per sovrapposizioni fino a 2 secondi: oltre, le due clip suonano
  insieme (come con **Tienile entrambe** dopo una registrazione). Una
  dissolvenza della clip più lunga resta la sua.
- **Ripeti in loop**: **Ctrl+trascina il bordo destro** di una clip e la
  clip si ripete fin dove arrivi (una linea segna ogni giro); trascinando
  di nuovo il bordo destro si allunga o si accorcia la ripetizione. Dal
  tasto destro: **Ripeti in loop...** (quante volte) e **Togli la
  ripetizione**. Dividere una clip che si ripete toglie la ripetizione.
- **Curva del volume** dentro la clip: **Ctrl+clic** sulla clip aggiunge un
  punto (o tasto destro → **Curva del volume: punto qui**); trascina i punti
  su e giù (lo 0 dB si aggancia), **doppio clic** su un punto lo toglie,
  **Togli la curva del volume** le toglie tutte. Fra un punto e l'altro il
  volume cambia gradualmente; la forma d'onda lo mostra. I punti restano
  sull'audio a cui si riferiscono anche tagliando o dividendo la clip.
- **Editor della clip...** (tasto destro): una finestra con la forma d'onda
  grande. La rotella fa lo zoom (fino al singolo campione), Shift+rotella
  scorre; trascinando si sceglie un tratto, che si può **ascoltare**,
  **silenziare**, **attenuare** di qualche dB, riportare com'era (**Togli
  le modifiche nel tratto**) o staccare dal resto (**Dividi ai bordi del
  tratto**). Silenziare e attenuare scrivono la curva del volume: il file
  non cambia e Ctrl+Z annulla.
- **Silenzia clip** (tasto destro): la clip resta al suo posto, disegnata in
  grigio, ma non suona; si riattiva con la stessa voce.
- **Trasponi...** (tasto destro): alza o abbassa la clip di qualche
  semitono senza cambiarne la velocità. Accetta i decimali (0,1 = 10 cent),
  per correggere una ripresa un po' scordata.
- **Controlla l'accordatura...** (tasto destro): misura di quanti cent la
  clip è sopra o sotto il La a 440 Hz e, se si sente, propone di
  correggerla tutta con Trasponi. Lo stesso controllo parte da solo dopo
  ogni registrazione, e tace se la ripresa è intonata o se è batteria.
- **Suona al contrario** e **Inverti la fase** (tasto destro): la clip
  suona dalla fine all'inizio, o con la fase rovesciata (per due microfoni
  sullo stesso strumento che si cancellano a vicenda). Dividere e tagliare
  una clip al contrario segue quello che si sente.
- **Canale** (tasto destro, solo per i file stereo): **Solo sinistro**,
  **Solo destro** o **Mono (somma dei due)**, per esempio quando la
  chitarra è entrata solo nell'ingresso 1 di una ripresa stereo.
- **Correggi l'intonazione...** (tasto destro): ogni nota si avvicina alla
  nota più vicina della scala del brano (Tonalità; se non è impostata,
  stimata dalle note), di quanto dice la forza: 100% esattamente sulla
  nota, 50% a metà strada. Lavora nota per nota, quindi vibrato e
  inflessioni restano. Il file non cambia; la prima volta la clip si
  prepara per qualche secondo.
- **Tonalità del brano da questa traccia...** (menu **⋯** della traccia
  audio): riconosce gli accordi della traccia e propone la tonalità che
  ne viene come tonalità del brano, utile al giro armonico e alla melodia.
  Tutte queste voci non toccano il file e si annullano con Ctrl+Z.
- **Converti in notazione...** (tasto destro su una clip): trasforma in note
  la parte che suona della clip, con lo stesso motore di "Importa audio"
  (25), in una **nuova traccia** con lo strumento scelto
  (proposto in base a cosa hai registrato: chitarra, tastiera, voce) e un
  box che parte dove parte la clip. Funziona bene con parti monofoniche
  (voce, linea di chitarra o basso); la clip audio resta.
- **Converti la traccia in notazione...** (menu **⋯** della traccia audio):
  tutte le clip in una volta, con le stesse scelte (melodia, percussioni o
  accordi, quantizzazione), in **una sola** traccia di note con un box per
  clip, alla posizione della clip e con il suo nome. Le clip silenziate
  vengono saltate. Il risultato va in una nuova traccia oppure, con
  **Aggiungi alla traccia**, in una traccia di note esistente: dove c'è
  già un box, quello nuovo va nello spazio libero più vicino.
  La nuova traccia di note **ricorda da quale traccia audio viene** e con
  quali scelte (nel file, dalla versione 2.10 del formato). Dopo una
  modifica all'audio (silenzi tolti, quantizzazione, una ripresa nuova)
  basta **Riconverti da 'Nome'** dal menu **⋯** della traccia di note, o
  **Riconverti le tracce collegate** da quello della traccia audio: la
  conversione si rifà con le stesse scelte e i box nuovi prendono il posto
  dei vecchi (Ctrl+Z riporta quelli di prima, comprese le modifiche fatte a
  mano). Per cambiare le scelte, riapri **Converti la traccia in
  notazione...**: propone la traccia collegata con la destinazione
  **Sostituisci il contenuto della traccia**. I box aggiunti con **Aggiungi
  alla traccia** non creano il collegamento.
- **Melodia e accordi insieme**: nella conversione della traccia, con
  **Melodia** si può spuntare **Anche gli accordi, in un'altra traccia
  nuova**: dalla stessa ripresa (voce e chitarra, un brano intero) escono
  in un passaggio solo due tracce, la melodia e gli accordi.
- **Nell'editor classico** una traccia audio mostra, in sola lettura,
  l'elenco delle sue clip: le azioni sulla notazione (Genera, Suona con la
  tastiera, Importa MIDI, Congela accordi, Esporta MIDI) non valgono per le
  tracce audio e lo spiegano con un messaggio.
- **Tempo**: una clip resta ancorata al beat in cui inizia. Una ripresa
  registrata in SoundText **segue il tempo del brano**: se cambi il BPM si
  allunga o si accorcia (time-stretch, senza cambiare l'intonazione) e resta
  a tempo. Un file importato invece dura gli stessi secondi; tasto destro →
  **Segui il tempo del brano** per farlo seguire da lì in poi. Fa eccezione
  un WAV che porta scritto il suo tempo (i WAV esportati da SoundText, i
  loop delle altre DAW, nel blocco "acid"): segue subito il tempo del brano
  e dura le stesse battute, per esempio un box di 4 battute esportato a 126
  BPM e importato in un brano a 120. Se l'allungamento supera il 25% la
  barra di stato lo avverte. Se il tempo
  cambia dentro la clip (per esempio dopo **Ricava il tempo dalla
  ripresa**), ogni tratto segue il tempo della sua battuta. **Velocità (time-stretch)...** la cambia a mano, in
  percentuale; il box mostra la velocità quando non è 100%. Il primo
  ascolto di una clip stirata richiede qualche secondo, poi resta in
  memoria.
- **Ricava il tempo dalla ripresa...** (tasto destro su una clip): per chi
  suona libero, senza click. SoundText trova il battito della ripresa e ne
  mostra il tempo battuta per battuta (media, minimo, massimo e la curva);
  scegli la battuta su cui cade il primo battito e **Applica il tempo**: il
  brano prende un cambio di tempo per battuta (riga `Tempo:` del file, con un
  decimale, per esempio `101.4`) e la
  clip si sposta perché i battiti cadano sui beat. Dopo la ripresa torna il
  tempo di prima. Le note scritte, il metronomo, i generatori e la
  conversione in notazione della ripresa seguono quel tempo. Il primo
  battito suonato è preso come inizio di battuta; nelle metriche composte
  (6/8, 12/8) il battito è la semiminima puntata. In alternativa,
  **Tempo fisso, la ripresa si adatta**: il brano resta al tempo scelto e
  la ripresa si divide a ogni battuta, con ogni pezzo allungato o
  accorciato per durare una battuta giusta (dissolvenze incrociate di
  10 ms fra i pezzi).

### Registrare

Pulsante rosso **●** sulla testata della traccia audio, menu
**Traccia → Registra nella traccia audio...** (Ctrl+R), oppure nella vista
Struttura brano tasto destro sulla riga della traccia → **Registra da
qui...** (parte da quel punto). Si apre il dialogo di registrazione:

- **Scheda audio**: l'ingresso da cui registrare (su Windows compaiono
  prima i driver a bassa latenza, ASIO e WASAPI). Viene ricordato.
- **Cosa registri**: Voce/microfono, Chitarra o basso (jack), Tastiera
  (uscita line). Sceglie l'ingresso più probabile e spiega cosa impostare
  sulla scheda: phantom +48V per un microfono a condensatore, ingresso
  INST/Hi-Z per la chitarra (si registra il suono pulito, senza
  amplificatore), ingressi 1+2 su LINE per una tastiera stereo.
- **Ingresso**: un ingresso mono (1, 2, ...) o una coppia stereo (1+2).
  Tipo di sorgente e ingresso restano salvati nella traccia.
- **Livello**: il misuratore si muove appena il dialogo è aperto: regola
  il gain sulla scheda audio perché le parti più forti arrivino verso
  -12/-6 dB senza accendere la spia rossa (saturazione).
- **Accordatore**: sotto il misuratore, la nota che arriva dall'ingresso e
  di quanti cent è sopra o sotto quella giusta (La a 440 Hz), in verde
  quando è intonata entro 5 cent. Suona una nota alla volta.
- **Parti da**: posizione corrente, inizio del loop A (se impostato) o
  inizio del brano.
- **Conteggio** (0-4 battute di click prima che parta il brano) e
  **Metronomo durante la ripresa**. Il click continua anche oltre la fine
  del brano, quindi si può registrare anche in un brano ancora vuoto.
- **Ascolta le clip già presenti in questa traccia**: toglilo per rifare
  una parte senza sentire la ripresa precedente.
- **Compensazione latenza**: la latenza dichiarata dalla scheda viene già
  compensata; se la ripresa risulta comunque in ritardo rispetto al brano,
  aumenta questo valore (in anticipo: diminuiscilo). Viene ricordato per
  ogni scheda. **Calibra...** lo misura da solo: collega con un cavo
  un'uscita della scheda all'ingresso scelto (o avvicina il microfono alle
  casse), SoundText fa suonare 8 click, li registra e imposta il ritardo
  misurato. Basta farlo una volta per scheda audio (e ogni volta che cambi
  le impostazioni di buffer/latenza del driver).

**● Registra** prepara la base (il brano come in riproduzione, senza
SoundFont solo tracce audio e metronomo), fa il conteggio e registra finché
non premi **■ Ferma**. Il dialogo mostra durata e picco della ripresa (e
avvisa se è saturata): **Tieni la ripresa** la aggiunge alla traccia come
clip al punto di partenza; **Registra** di nuovo la sostituisce. Se la
ripresa si sovrappone a clip già presenti, SoundText chiede cosa farne:
**Come nuova ripresa** (proposta: la clip tiene tutte le riprese e si sceglie
dopo), **Sostituisci** (elimina le clip sotto) o **Tienile entrambe**
(suonano insieme).

**Modalità** (con i punti A e B del loop impostati, menu **Riproduzione →
Loop**):
- **In loop fra A e B**: il tratto A-B si ripete senza fermarsi finché non
  premi Ferma (il conteggio solo all'inizio). Si registra un file solo, e
  ogni giro completo diventa una ripresa della stessa clip ("Giro 1",
  "Giro 2"...); resta attivo l'ultimo. Un giro interrotto da Ferma non
  conta.
- **Punch-in fra A e B**: il brano suona dal **pre-roll** (le battute
  scelte prima di A), ma della ripresa si tiene solo il tratto A-B, con
  dissolvenze brevi ai due capi. Va come nuova ripresa della clip che c'è
  lì: la clip si divide in A e in B e solo quel tratto riceve la ripresa,
  quindi l'originale resta sempre disponibile. La registrazione si ferma
  da sola un secondo dopo B. Una ripresa normale più lunga della clip su
  cui va la allunga (fino alla clip successiva).

**Riprese di una clip**: una clip con più riprese mostra nel box quale
suona (es. `[2/3]`); tasto destro → **Riprese** per sceglierne un'altra,
**Comping...** o **Tieni solo la ripresa attiva** (i file delle altre
restano nella cartella del progetto).

**Comping**: la finestra mostra le riprese una sotto l'altra con la forma
d'onda; trascinando su una ripresa la si usa in quel tratto (agganciandosi
al sedicesimo; Shift: libero), un click la sceglie per tutto il tratto sotto
il mouse. La riga **Comp** in cima mostra il risultato, **▶ Ascolta il
comp** lo fa sentire. **Applica il comp** divide la clip nei tratti scelti,
con una dissolvenza incrociata di 10 ms in ogni punto di cambio; ogni tratto
tiene tutte le riprese, così il comping si può rifare. Un solo Ctrl+Z lo
annulla.

Per sentirti mentre suoni usa il **monitoraggio diretto** della scheda audio
(manopola o tasto "direct monitor"): è senza ritardo. SoundText manda in
cuffia solo il brano. Il file della ripresa contiene anche il conteggio,
nascosto dal taglio iniziale della clip (trascinando il bordo sinistro lo si
può ritrovare).

### Dove finiscono i file

Le riprese e i file importati (di cui SoundText fa una copia a 48 kHz, la
stessa frequenza della riproduzione: l'originale non viene mai toccato)
finiscono nella cartella **`<NomeProgetto>_audio/`**, accanto al file `.st`.
Se il progetto non è ancora stato salvato vanno nella cartella di recupero
di SoundText, che un riavvio del computer non svuota, e il primo salvataggio
li copia nella cartella del progetto. Quelli di un progetto mai salvato e non
più recuperabile si tolgono da soli dopo 30 giorni. **Salva con nome** copia i file
audio nella cartella del nuovo progetto. Per spostare un progetto su un
altro computer copia insieme il file `.st` e la sua cartella `_audio`.

Nel file `.st` una clip è scritta così (percorso relativo al file):

```
Audio Voce "Strofa" |8:
  file="Canzone_audio/voce.wav" trim=0.35,0 gain=-2

Traccia Voce [Audio]:
```

`|8` è il beat di inizio; `trim` sono i secondi saltati all'inizio e alla
fine del file, `gain` il guadagno della clip in dB (entrambi facoltativi).
Se un file non si trova più la clip resta nel progetto, disegnata in rosso,
e non suona: tasto destro → **Ritrova file...** per indicarlo di nuovo.

**Congela in audio** (menu della traccia, anche per le tracce di note): la
traccia diventa una clip audio in una traccia nuova "Nome (congelata)",
calcolata una volta sola come si sente in Solo (note, strumento plugin o
SFZ, effetti, NAM, volume e pan). La traccia di partenza resta nel brano,
silenziata e con ❄ sotto il nome; **Scongela** toglie la traccia audio e la
fa tornare a suonare. Serve sui computer lenti: il Play non ricalcola più
le tracce pesanti.

**Cache su disco**: le tracce elaborate dagli effetti, gli strumenti plugin
e il time-stretch si salvano in `<Progetto>_audio/cache/` e si riusano alla
riapertura del progetto, invece di rifarli. Una modifica (note, clip,
effetti, file) li fa ricalcolare; la cartella non supera 2 GB e le cache di
tutti i progetti insieme non superano 5 GB (o il 10% dello spazio libero, se
è meno): oltre, si tolgono i rendering usati meno di recente. **Progetto →
Cache su disco...** mostra quanto occupano e ha i pulsanti **Svuota la cache
di questo progetto** e **Svuota tutte le cache**: il brano non perde niente,
si ricalcola al prossimo ascolto.

### Esportare

- **Progetto → Esporta → Mix audio (WAV, MP3, FLAC, OGG)...** esporta il
  brano come si sente (tracce udibili, audio compreso) in un file audio. Il
  formato si sceglie nel dialogo di salvataggio (o scrivendo l'estensione
  nel nome), e SoundText ripropone l'ultimo usato:
  - **WAV** (48 kHz / 24 bit): senza perdita, per lavorarci ancora in un
    altro programma; se il tempo non cambia, il file lo porta con sé.
  - **MP3** (VBR alta qualità, circa 10 volte più piccolo): per far
    ascoltare il brano, mandarlo con un messaggio o una email.
  - **FLAC** (24 bit): senza perdita come il WAV, ma circa la metà; per
    archiviare o caricare su siti di musica.
  - **OGG Vorbis** (256 kbps): compresso come l'MP3.

  Serve un SoundFont per le tracce con note; un brano di sole tracce audio
  si esporta anche senza. Su alcuni processori senza AVX il codificatore
  MP3 interno non funziona: SoundText usa allora `lame` o `ffmpeg`, se sono
  installati, altrimenti lo dice e si può esportare in WAV, FLAC o OGG.
- **Progetto → Esporta → Tutte le tracce, una per file (stem)...** scrive
  un file audio per ogni traccia non silenziata in una cartella "Nome -
  tracce", con gli effetti o asciutte, nel formato scelto nella stessa
  finestra (WAV, MP3, FLAC o OGG). Partono tutte dall'inizio del brano e sono
  lunghe uguale: in un altro programma (o da un altro musicista) si
  allineano da sole.
- **Traccia → Esporta questa traccia → Audio (WAV, MP3, FLAC, OGG)...**, o
  **tasto destro sul nome di una traccia → Esporta audio (solo questa)...**,
  esporta in un file audio solo quella traccia, con notazione o audio, come si
  sentirebbe in Solo (Solo/Mute delle altre tracce non contano). Per le
  tracce con notazione lo stesso menu ha anche **Esporta MIDI (solo
  questa)...**.
- **Traccia → Esporta questa traccia → WAV asciutto (per il re-amping)...**,
  o lo stesso comando col tasto destro sul nome della traccia, esporta la traccia **senza** catena di effetti, senza
  riverbero/chorus del synth, con il pan al centro e senza master (il
  volume resta): è il suono "pulito" da far passare in un simulatore di
  amplificatore esterno (vedi 22). Il file parte dall'inizio del brano,
  così reimportandolo all'inizio di una traccia audio resta a tempo.
- **Esporta MIDI** contiene solo note: le tracce audio non ci sono, e un
  messaggio lo ricorda.
- Salvataggio ed esportazioni propongono come nome del file quello del
  progetto (le esportazioni di una sola traccia quello della traccia), nella
  cartella in cui il progetto è salvato.

## 25. Importazione audio (voce/microfono/file)

Menu **Traccia → Importa in questa traccia → Audio → notazione (microfono o file)...**
(anche dal menu **⋯** della traccia, voce "Importa audio → note...", e
come **Importa audio...** nel dialogo **Componi →
Gestisci libreria pattern**, per catturare direttamente un pattern
riutilizzabile invece che una traccia): converte un'idea musicale
catturata via microfono o file audio (`.wav`/`.mp3`/`.m4a`) direttamente
in notazione testuale, inserita nella traccia (o nel corpo del pattern)
dopo un'anteprima testuale e un ascolto opzionale.

La finestra procede in tre passi: **1. Cosa riconoscere** (Melodia,
Percussioni o Accordi, con sotto solo le opzioni di quella modalità),
**2. Audio** (registrazione o file, tempo e metrica) e **3. Risultato**.

- **Sorgente**: pulsante di registrazione (Start/Stop) dal microfono,
  oppure trascina un file nell'area dedicata (drag-and-drop) o usa
  "Scegli file...". Registrando con il **Metronomo** acceso, il click
  riparte insieme alla registrazione: il primo battito coincide con
  l'inizio del file e la trascrizione segue il metronomo (una pausa prima
  della prima nota resta una pausa). Senza metronomo la trascrizione parte
  dalla prima nota, qualunque sia il momento in cui hai premuto Registra. Il microfono richiede
  `libportaudio2` installato a livello di sistema su Linux (capitolo 30); i file mp3, m4a, flac e ogg li legge il decodificatore
  di Qt Multimedia, già incluso in PySide6 (o `ffmpeg`, se il PySide6
  della distribuzione non lo include). Se manca qualcosa il dialogo lo
  segnala con un messaggio esplicito invece di fallire silenziosamente.
- **Quantizzazione**: selettore con Off, 1/4, 1/8, 1/16 (predefinito),
  1/32, più una casella "Ternario" (terzine 8T/16T) abilitata solo per
  1/8 e 1/16. "Off" non introduce un nuovo tipo di timing libero: usa
  internamente una griglia finissima (1/64), sotto la soglia di
  quantizzazione percepibile, restando comunque dentro la normale
  sintassi `N:`. L'ultima combinazione usata viene ricordata alla
  riapertura del dialogo.
- **Regola la quantizzazione** (sotto la griglia, chiuso di base; c'è
  anche in "Suona con la tastiera" e in "Converti la traccia in
  notazione"), per chi suona impreciso senza voler perdere il suo modo di
  suonare:
  - **Forza**: di quanto ogni nota si sposta verso la griglia (100% =
    tutta, 50% = a metà strada);
  - **Finestra**: si correggono solo le note vicine alla griglia; quelle
    più lontane (anticipi e ritardi voluti) restano dove sono;
  - **Swing** (griglie da 1/8 e 1/16): la seconda suddivisione di ogni
    coppia va più tardi, 66% = shuffle in terzine, così un'esecuzione
    swing non viene raddrizzata;
  - **Scarta le note più corte di** e **Unisci le note uguali entro**:
    tolgono le corde sfiorate e gli attacchi riconosciuti due volte.
  Se le note non finiscono esattamente sulla griglia (forza o finestra
  sotto il 100%, swing), il testo si scrive a 1/64, come con "Off". I
  valori si ricordano come la griglia.
- **Modalità di analisi**: Melodica (pitch detection, per voce o
  strumenti che suonano una nota alla volta; per gli accordi c'è la
  modalità Accordi, qui sotto) oppure Percussiva (rilevamento transienti per
  batteria/beatbox, classificati automaticamente in `kick`/`snare`/
  `hihat`). Precompilata in base allo strumento della traccia corrente,
  ma sempre modificabile manualmente. In modalità Percussiva la
  quantizzazione scelta conta anche per il rilevamento: due colpi più
  vicini di circa metà slot della griglia vengono considerati un colpo
  solo (con 1/16 a 120 BPM, 75 ms), quindi scegli una griglia fine almeno
  quanto le note più veloci che hai suonato (1/8 per hihat in crome, 1/16
  per i sedicesimi).
- **Accordi (armonia)**: riconosce gli accordi di una chitarra, di un
  pianoforte o di un brano intero e li scrive come sigle, un accordo per
  quarto al tempo del brano (impostalo prima), a battute con le
  legature: `4: 4G | 2C 2D | 4G~ | 4G`. Riconosce triadi maggiori,
  minori, diminuite e sus4, i rivolti (`C/E`, dal basso) e scrive le
  alterazioni secondo la tonalità (D#dim in Mi, Bb in Fa). Le settime
  (7, maj7, m7) si cercano solo con **Riconosci le settime**: si
  confondono con gli armonici delle altre note, e qualcuna si perde.
- **Algoritmi**: gli attacchi si trovano con SuperFlux (flusso spettrale
  che non scambia il vibrato per una nota nuova), l'altezza con YIN;
  sono scritti dentro SoundText (in numpy), senza librerie da installare.
- **Parametri avanzati del pitch tracking** (solo modalità Melodica), in
  **Opzioni → Import audio**: valgono per tutti gli import e di solito non
  servono. Permettono di adattare il riconoscimento a un audio specifico —
  cambia i valori e la conversione riparte da sola per riprovare
  sullo stesso file, ripeti finché il risultato non convince. La finestra
  di import dice se sono in uso valori personalizzati:
  - **Frequenza minima**: automatica (dedotta dall'estensione grave dello
    strumento di destinazione) oppure un valore in Hz scelto a mano.
  - **Finestra di analisi**: numero di campioni per stima — più ampia
    aiuta sui bassi/note gravi ma peggiora la risoluzione temporale
    (attacchi/note brevi meno precisi).
  - **Passo di analisi (hop size)**: distanza in campioni tra una stima e
    la successiva — più piccolo dà più risoluzione temporale ma
    un'analisi più lenta.
  - **Soglia di confidenza**: confidenza minima per accettare una stima.
  - **Durata minima nota**: scarta le note più brevi di questa soglia,
    quasi sempre artefatti (onset spuri ravvicinati, tipici del vibrato
    marcato).
  - **Ripristina valori standard**: riporta tutti i valori ai default.
- **Sorgente: voce/beatbox**: casella da attivare quando si sta cantando/
  canticchiando la parte (basso, melodia...) o imitando la batteria con la
  bocca, invece di registrare lo strumento vero. La voce umana ha
  caratteristiche acustiche diverse da uno strumento reale: intonazione
  meno stabile nota per nota (frammenta facilmente in note brevi ed
  erratiche) e, per la batteria, nessuna vera risonanza grave come quella
  di una cassa (il tratto vocale è fisicamente troppo corto per
  produrla). Con la casella attiva: per la parte melodica non si allarga
  la finestra di analisi sull'estensione grave dello strumento di
  destinazione (inutile se si sta comunque cantando nella propria
  estensione vocale, e dannosa per la risoluzione temporale); per la
  batteria le soglie kick/snare/hihat vengono ricalibrate su un "boom" di
  bocca invece che su una cassa vera.
- **Conversione**: parte da sola appena scegli o registri l'audio, e si
  rifà da sola quando cambi modalità, opzioni, tempo o metrica. Gira in
  background, con la barra di avanzamento e "Annulla" accanto, e mostra il
  risultato in un'anteprima con evidenziazione sintattica, prima di un
  eventuale inserimento; il testo generato viene sempre validato e non
  viene mai inserito se risultasse sintatticamente non valido. "Converti
  di nuovo" la rifà a comando.
- **Anteprima modificabile**: una volta completata la conversione,
  l'anteprima non è più di sola lettura: si può correggere a mano una
  nota sbagliata o provare un'alternativa direttamente nel testo, prima di
  confermare. "Ascolta" riproduce sempre il contenuto ATTUALE
  dell'editor (comprese le modifiche fatte a mano, non il testo originale
  generato dall'analisi); se le modifiche rompono la sintassi, sia
  "Ascolta" sia "Inserisci nella traccia" segnalano l'errore invece di
  procedere. Un'anteprima modificata a mano non viene sovrascritta dalla
  conversione automatica: per rifarla si preme "Converti di nuovo" (lo
  stesso succede scegliendo un altro audio).
- **Ascolta**: il pulsante "▶ Ascolta" (che diventa "■ Ferma"), abilitato dopo una conversione riuscita, riproduce il
  contenuto attuale dell'anteprima con lo strumento di destinazione prima
  di confermare con "Inserisci nella traccia" — utile per verificare a orecchio la conversione
  (o una propria variante) prima di sostituire il contenuto della
  traccia/pattern.
- **Confronto**: accanto ad "▶ Ascolta" si sceglie cosa sentire: **solo il
  risultato**, **prima l'audio, poi il risultato** oppure **audio e
  risultato insieme** (a metà volume ciascuno), per sentire cosa la
  conversione ha lasciato fuori.

Nota sulla qualità del riconoscimento: il rilevamento delle note melodiche
segmenta l'audio con un rilevatore di attacchi dedicato (affidabile anche
in registro grave e sulle transizioni "legato" tipiche del canto, senza
silenzio tra una nota e l'altra) e stima l'altezza di ciascuna nota con la
mediana delle misure nell'intervallo — più robusta al vibrato e alle
piccole imprecisioni di intonazione di una voce non professionale rispetto
a una singola misura istantanea. Ogni nota finisce quando il suono si
spegne (non per forza all'attacco successivo), quindi le note staccate
lasciano le pause; la stessa nota suonata più volte di fila (tipica del
basso) resta una serie di note distinte, anche senza pausa in mezzo,
mentre una nota tenuta con vibrato o tremolo resta una nota sola. La
dinamica è relativa: la nota (o il colpo) più forte della registrazione
diventa `110@` e le altre scendono in proporzione, a passi di 10, così
anche una registrazione a volume basso suona piena e il testo non si
riempie di piccoli cambi di `@`. Per le note più gravi (es. basso) la
finestra di analisi si allarga automaticamente in base all'estensione
minima dello strumento di destinazione, per una stima di altezza più
precisa (non incide sul rilevamento dell'attacco, gestito a parte). La
classificazione percussiva automatica riconosce solo `kick`/`snare`/
`hihat` dallo spettro del "corpo" del colpo (subito dopo il transiente
d'attacco, non tom/crash/ride/hihat_open, inaffidabile senza un modello
dedicato); il testo generato resta comunque modificabile a mano come
qualunque altro token. Le soglie della modalità "voce/beatbox" sono una
stima ragionata sul comportamento acustico del tratto vocale, non
calibrata su registrazioni reali: se i risultati non sono soddisfacenti,
lo script `diagnose_audio.py` (nella cartella del programma) permette di
ispezionare i dati grezzi usati dalla classificazione su una tua
registrazione, per una calibrazione mirata invece che a tentativi;
correggere a mano il testo generato resta comunque sempre possibile.

### Da un'intera registrazione a un brano

**Progetto → Da audio a brano...**: da una registrazione con più strumenti (.wav, .mp3, .m4a) ricava melodia,
accompagnamento, accordi, basso e batteria, da correggere ascoltando. È un punto di partenza, non una copia: basso e
batteria riescono meglio, l'accompagnamento è la parte più incerta. Funziona con i brani in 4/4 a tempo costante; swing e
terzine non riescono bene.

1. **Tempo e battute**: **Senti il clic** suona un clic sopra la registrazione; deve cadere sui battiti, quello più forte
   sull'inizio della battuta. Se non torna, si scrive il tempo, lo si dimezza o raddoppia, o si sposta l'inizio della
   battuta di un quarto alla volta: l'analisi riparte da sola. Un clic sulla registrazione fa ascoltare da quel punto.
2. **Accordi**: uno per mezza battuta; quelli col bordo tratteggiato sono incerti. Un clic lo corregge, anche in tutti i
   punti con lo stesso accordo: l'accompagnamento e la parte degli accordi lo seguono.
3. **Le parti**: per ognuna se metterla nel brano, lo strumento e **Solo**. Le note piene si tengono, quelle col solo
   contorno sono scartate: un clic le toglie o le rimette. Il cursore dell'accompagnamento va dalle note più sicure a
   tutte; una nota scelta a mano resta com'è. La parte **Accordi** non è una trascrizione: tiene gli accordi riconosciuti.

**Registrazione**, **Trascrizione** e **Insieme** si confrontano senza perdere il punto, e ogni modifica si sente mentre la
musica continua. **Crea il brano** apre un brano nuovo con le parti scelte. Chiudendo la finestra il lavoro resta: si ritrova
riaprendola, finché il programma è aperto.

## 26. Import/Export MIDI

- **Progetto → Esporta → MIDI**: l'intero ensemble (tracce udibili secondo
  Solo/Mute) in un unico file MIDI multitraccia.
- **Progetto → Importa → MIDI**: crea un nuovo progetto con una traccia per
  ogni canale del file MIDI; il canale 10 diventa sempre Batteria.
- **Traccia → Esporta questa traccia / Importa in questa traccia → MIDI**: esporta solo la
  traccia selezionata, oppure importa un file MIDI (con scelta del canale,
  se il file ne contiene più di uno) sostituendo il contenuto della
  traccia corrente; viene proposto di aggiornare anche lo strumento in base
  al riconoscimento automatico.

**Riconoscimento/creazione automatica dello strumento**: per ogni canale,
se uno strumento già disponibile (predefinito o personalizzato) ha
esattamente il Program Change GM del canale, viene usato quello;
altrimenti viene **creato e registrato automaticamente un nuovo strumento
personalizzato** con quel programma esatto (nome derivato dal nome
ufficiale General MIDI, es. programma 81 → `Lead2sawtooth`; parametri di
ottava/estensione/voicing suggeriti in base alla famiglia, come nella
creazione manuale da **Suoni → Gestisci strumenti**), così la traccia
importata riflette sempre fedelmente lo strumento originale invece di
limitarsi al più vicino approssimato. Al termine dell'import, se sono
stati creati nuovi strumenti, un avviso ne mostra l'elenco (sono comunque
sempre modificabili a posteriori da **Suoni → Gestisci strumenti**).
Questa creazione automatica avviene solo per un import effettivamente
confermato (non per la sola anteprima nel selettore canale, che continua a
mostrare il nome dello strumento già disponibile più vicino).

**Canali che cambiano strumento**: se un canale cambia strumento a metà
brano (un Program Change fra le note: in *Layla* il riff dell'intro è in
chitarra overdrive e poi passa al pianoforte, sullo stesso canale),
l'import multitraccia crea **una traccia per ogni strumento**, ciascuna con
le sole note suonate con quello strumento e con il volume e il pan in
vigore quando attacca. Se il canale torna più volte allo stesso strumento,
quelle parti stanno nella stessa traccia. Il canale della batteria non si
divide (lì il programma sceglie il kit).

Nota sulla precisione dell'import: la notazione supporta note cromatiche
(`c#`, `eb`, ecc.), quindi l'altezza viene preservata; la ritmica viene
quantizzata su una griglia di sedicesimi, oppure, battuta per battuta, su
una griglia a **terzine** quando gli attacchi lo richiedono (vedi sotto).

**Terzine e tuplet**: per ogni beat l'import sceglie la suddivisione che
spiega meglio gli attacchi. La griglia binaria (sedicesimi) vince se li
spiega tutti; altrimenti una terzina di ottavi (`8T:`, sezione 4.5) viene
usata quando li spiega e la binaria no — tipico di shuffle, swing 2:1 e
blues in 12/8, dove prima le note venivano spostate sul sedicesimo più
vicino. Sestine (`16T:`), quintine (`16Q:`) e settimine (`16S:`) hanno soglie
molto più severe (servono più attacchi nel beat e uno scarto molto
ridotto), altrimenti un suonato umano poco preciso verrebbe scambiato per
una tuplet. Gli attacchi quasi simultanei (kick e ride con qualche tick di scarto) contano
come un solo punto ritmico, e le quintine/settimine sono di fatto
riconosciute solo su passaggi molto regolari. Il comando griglia viene
scritto solo quando cambia. Una nota
che partendo da una griglia finirebbe dentro un beat con un'altra griglia,
in un punto che non è un confine di beat, viene chiusa sul confine: può
quindi risultare leggermente più corta dell'originale, ma il resto della
traccia non si sposta mai. Un file solo binario produce gli stessi token di
prima.

**Note sovrapposte e voci**: in ST le uniche note simultanee sono quelle di
uno stesso blocco `[...]` (stessa durata), mentre nel MIDI una nota tenuta
sotto una melodia, o un accordo che continua sotto una voce, si
sovrappongono. Prima l'import saltava ogni attacco che cadeva dentro una nota
più lunga: in una libreria di prova circa l'8% delle note spariva, e in
alcuni file quasi la metà. Ora l'**import di un file intero** separa ogni
canale in **voci monofoniche** (al massimo 2 per canale, sempre: se a uno
stesso attacco iniziano più gruppi di durate diverse che voci, i gruppi in
eccesso si fondono con quello dalla durata più vicina; la batteria mai): le note che iniziano insieme e finiscono (entro un sedicesimo) insieme
restano un unico blocco, ogni gruppo va nella prima voce libera, e una
sovrapposizione minima (legato entro un sedicesimo) accorcia la nota
precedente invece di aprire una voce. Le voci restano **nella stessa
traccia**: dove suona solo la prima il testo è quello di sempre, dove
suonano anche le altre diventa un **blocco di voci** `{ ; }` (sezione 4.8)
su una riga a sé, che comincia e finisce sulle stanghette quando non
taglia nessuna nota; il testo unito suona esattamente come le voci
separate. (Fino alla versione precedente ogni voce diventava una traccia a
parte, `Piano voce 2`.) Vale anche per l'import di un **singolo canale** in
una traccia. Il tempo (`tempo=N`) sta nella prima voce. Quando le voci sono
esaurite la nota precedente viene **accorciata** all'attacco successivo: si
perde la durata tenuta, mai la nota.

**Testo cantato**: gli eventi *lyrics* del file, e il testo dei file
karaoke (`.kar`, eventi di testo in una traccia senza note), diventano
testo fra virgolette (sezione 4.9) sulla prima voce del canale che li
canta (quello delle note nella stessa traccia MIDI, oppure quello le cui
note attaccano dove cadono le sillabe): una riga per battuta dopo le sue
note, `*` per una nota senza sillaba e `""` prima di un tratto cantato che
segue un passaggio strumentale.

 **Canali MIDI con molte tracce**: un file MIDI ha solo 15 canali melodici
(il 10 è della batteria) e su ogni canale c'è un solo strumento, un solo
volume/pan e un solo pitch bend. Con più di 15 tracce (facile con le voci
dell'import) l'export assegna prima un canale a ogni strumento *diverso*,
poi i canali che avanzano alle voci extra, e le restanti condividono il canale
del proprio strumento: nessuna traccia suona mai con lo strumento di
un'altra. Le voci dello stesso strumento che condividono un canale hanno il
pitch bend in comune (uno slide di una si sente anche sulle note dell'altra
mentre suonano insieme).

Note identiche allo stesso tick (raddoppi) e attacchi
sulla stessa altezza dentro lo stesso sedicesimo si fondono in una.

**Velocity delle note simultanee**: in ST ogni token (nota, accordo o
blocco `[...]`) ha una sola velocity, quindi le velocity diverse delle note
di uno stesso gruppo (per esempio un accento sul cantabile di un accordo, o
kick e hi-hat della batteria colpiti insieme) non si possono conservare una
per una: il gruppo importato prende la **media arrotondata** delle velocity,
che mantiene l'intensità complessiva. Con velocity tutte uguali non cambia
nulla.

**Dinamiche da volume ed espressione (CC7/CC11)**: crescendo, diminuendo e
fade del file MIDI sono automazioni continue, che ST esprime solo come
velocity delle note (sezione 7.1). L'import calcola il livello CC7 x CC11 al
momento di ogni attacco, lo normalizza al massimo del canale e lo applica
alla velocity della nota: la nota più forte del canale mantiene la velocity
originale, le altre scendono in proporzione, e il risultato compare come
serie di `N@` (a scalini, uno per ogni nota che cambia, non come rampa
`>>`). Un volume costante (tipicamente CC7 = 100) o una variazione sotto il
15% del massimo non è una dinamica e viene ignorata. Il volume *assoluto*
del canale rispetto agli altri non viene importato (si regola dal mixer).

**Articolazioni (`!`, `x`, `_`)**: per le note singole e gli accordi
impliciti (opzione "Riconosci accordi") l'import confronta la durata reale
della nota con l'intervallo fino all'attacco successivo: circa la metà
→ staccato `!` (sezione 4.7), meno del 30% → mute `x`, oltre il 105% (nota
che si sovrappone alla successiva) → legato `_`. In quel caso il token
occupa tutto l'intervallo fino alla nota successiva (es. `2c*4!`) invece di
una nota corta seguita da pause, così resta modificabile come la scrisse
un musicista. Una nota corta seguita da una lunga pausa (oltre un beat, o
mezzo beat per il mute) resta nota + pausa: non è un'articolazione. Le
note normali (circa 70%-105%), i blocchi espliciti `[...]` (senza
modificatore finale, sezione 4.7), gli slide e la batteria non cambiano.

**Tempo, metrica e pedale**: i cambi di tempo del file diventano marcatori
`tempo=N` (sezione 8.1) — in **una sola** traccia, perché il tempo è globale in
ST: viene scelta quella su cui i marcatori slittano meno (in genere la
batteria, fatta di colpi brevi; un marcatore che cadrebbe dentro una nota
lunga viene emesso alla sua fine). Il tempo iniziale resta quello del
progetto e le oscillazioni piccole (meno di 2 BPM o del 2%: il rumore di un
tempo registrato dal vivo) non sono cambi di tempo e vengono ignorate.
La metrica (evento *time signature*) imposta il campo **Metrica** del
progetto; se cambia lungo il brano diventa l'elenco per battuta
(`Metrica: 1: 3/4, 3: 4/4`, sezione 8.2). Il pedale del sustain (CC64,
acceso da 64 in su) diventa `SON`/`SOFF` (sezione 7.3), solo alle
transizioni effettive; un pedale ancora premuto a fine canale viene chiuso
con un `SOFF` finale. L'export MIDI scrive ora anche la metrica, così un
giro export→import la conserva. Nell'import di un singolo canale in una
traccia esistente i cambi di tempo e di metrica NON vengono importati
(sono globali al progetto), il pedale sì.

**Bending (pitch bend)**: una nota singola (mai un accordo) il cui pitch
bend raggiunge almeno un semitono pieno durante la sua durata viene
importata come uno **slide** (`c*4>d*4`, sezione 4) dall'altezza di
partenza al picco del bending, invece di essere appiattita all'altezza
nominale — utile in particolare per i MIDI di chitarra blues/rock, dove il
bending è spesso parte integrante della frase. Se il pitch wheel rientra
poi in modo significativo verso un semitono diverso prima della fine della
nota (bend-and-release, tecnica comune: sale e poi rilascia), lo slide
importato ha una terza tappa (`c*4>d*4>c*4`, sezione 7.2) invece di
fermarsi al solo picco. Le durate delle singole tappe (sezione 7.2)
riflettono il timing REALE del bending rilevato nel MIDI sorgente — quando
il picco viene raggiunto rispetto alla durata della nota — invece di
assumere sempre una divisione a metà fra rampa e mantenimento/rilascio:
un bend rapido seguito da un lungo mantenimento (es. `1c*4>3d*4`) suona
perciò diverso, e più fedele all'originale, da un bend lento che
raggiunge il picco solo verso la fine (es. `3c*4>1d*4`). La sensibilità del pitch bend dichiarata nel file
(RPN 0, Pitch Bend Sensitivity) viene rispettata; se il file non la
dichiara si assume il default General MIDI (±2 semitoni). Un bending che
arrotonda a 0 semitoni (vibrato o imprecisioni di registrazione), troppo
piccolo rispetto al fondo scala del pitch wheel (un'automazione continua
di espressione/umanizzazione, non un bending deliberato) o implausibilmente
ampio (oltre 12 semitoni: i bending chitarristici reali restano
quasi sempre entro 2-3 semitoni, e un salto più ampio non è un bending su
nessuno strumento — sarebbe una nota diversa, non una piegatura della
stessa; capita quando la sensibilità RPN dichiarata riflette una capacità
tecnica del canale, non l'intenzione di bending di quella nota specifica)
resta una nota normale, per evitare uno slide senza senso musicale.

**Slide guitar (Opzioni → Import MIDI → Slide nell'import MIDI...)**: su un canale con
sensibilità del pitch bend ampia (12 semitoni, tipica dei MIDI di chitarra
slide) la soglia di sempre è di circa 1,2 semitoni, e i bend brevi di un
semitono restano note normali. Spuntando **Riconosci anche gli slide più piccoli** si attiva il
campo **Soglia** (0,5-1,2 semitoni, predefinito 0,8): l'import riconosce come
slide anche i bend più piccoli. La soglia può solo scendere, quindi sui
canali con sensibilità stretta (es. 2 semitoni) non cambia nulla. Più è
bassa, più slide si trovano ma più cresce il rischio di scambiare per uno
slide un'espressione del pitch wheel (visto su brani jazz): tienila alta per
i brani non slide. L'impostazione vale dal prossimo import e senza la spunta
l'import resta identico a prima.

**Bottleneck: curva esatta del pitch bend** (nello stesso dialogo): con il
bottleneck la nota scivola di continuo, si ferma fra due semitoni e fa più
movimenti dentro la stessa nota, che gli slide da un semitono all'altro non
possono seguire. Con la spunta le note si importano senza slide e il pitch
bend diventa la sua curva vera, un'automazione `bend=` (sezione 7.4) in una
voce di pause parallela, in sessantaquattresimi, con decimali e rampe:
`{ 4a*3 g*3 ; 64: bend=0 12r bend=-0.5 >> 6r bend=-1 }`. I box tagliati
all'import hanno ciascuno il proprio pezzo di curva. Il suono è quasi
identico all'originale; il testo è più lungo e meno leggibile di uno
slide. Vale per i canali il cui pitch wheel si muove di almeno un quarto di
semitono.

**Ritmo fedele all'esecuzione (trentaduesimi)** (nello stesso dialogo): di
norma l'import scrive le note a sedicesimi e passa ai trentaduesimi solo in un
battito che li richiede davvero (ribattuti, o un abbellimento preciso sul
trentaduesimo). Con la spunta li usa in ogni battito in cui spiegano gli
attacchi meglio dei sedicesimi: un brano suonato dal vivo (blues, slide)
resta più vicino all'esecuzione, ma il testo cambia griglia più spesso.

Il **timing del rilascio** è quello reale del file: un bend che sale
subito, resta sul picco per quasi tutta la nota e rilascia solo alla fine
diventa una catena a 4 tappe con la tenuta come rampa piatta
(`1f*5>11g*5>1g*5>3f*5`: sale, tiene il sol, rilascia, resta sul fa); uno
che rilascia subito e poi resta sull'altezza scritta ha la lunga tenuta
finale (`1e*5>1d#*5>2e*5`), invece di essere steso linearmente su tutta la
nota (che faceva scivolare l'intonazione per tutta la durata). Se il
rilascio inizia solo nell'ultimo istante, la nota finisce mentre sta ancora
rilasciando e si scrive un semplice bend con tenuta (`1f*5>3g*5`). Una
**coda di rilascio** della nota precedente (il wheel sta ancora scendendo
verso il centro quando la nota inizia) non è un bend: il riferimento resta
il centro.

**Bend che parte tardi e bend a due direzioni** (tipici dello slide/
bottleneck): se il wheel resta quasi fermo per un tratto (almeno il 15% della
nota, con piccole derive) prima di muoversi, lo slide ha una tenuta iniziale
(`7d*4>1d*4>8c#*4`: sta fermo, poi scende) invece di partire dall'attacco.
Se il wheel ha escursioni significative da *entrambi* i lati della nota
scritta (sale di un tono e poi scende sotto), il bend viene importato come
percorso a tappe — la curva del wheel semplificata (scarto massimo 0,7
semitoni) e arrotondata ai semitoni — invece di tenere solo l'escursione più
grande. Su note di pochi sedicesimi la griglia limita la precisione: ogni
rampa occupa almeno un sedicesimo.

**Bend ampi (fino a un'ottava)**: prima il limite era di 4 semitoni; ora è
di **12** (un'ottava), perché con una sensibilità del wheel dichiarata
(RPN) ampia esistono glissando e piegature vere di 5-12 semitoni — slide/
bottleneck, il calo a nastro degli archi in *Strawberry Fields Forever*, i
"dive" di leva. Oltre l'ottava resta una nota normale (non è una
piegatura). Se un canale parte già piegato (scoop) e dentro la nota il
wheel si tuffa **più lontano** dal centro di dove era partito di almeno
1,5 semitoni (parte a -4, scende a -12, poi risale), il tuffo si conserva:
percorso a tappe con il centro come riferimento, non un semplice scoop. Un
tuffo tardivo (oltre metà nota, con almeno 3 eventi nella discesa) lascia
la nota ferma fin lì.

**Pre-bend della nota successiva**: quando il wheel si allontana dal centro
negli ultimi tick di una nota (entro un decimo di beat) ed è ancora fuori
centro all'attacco della successiva, quel movimento è il pre-bend
dell'ALTRA nota e non un bend fantasma in coda alla prima. Se invece torna a
0 proprio all'attacco successivo (un fall-off che si azzera), appartiene alla
nota che sta finendo.

Un **pre-bend / scoop** (il pitch wheel è già fuori centro *prima*
dell'attacco e rientra sul centro durante la nota: corda già piegata e poi
rilasciata, o nota "presa dal basso", tipico dei MIDI di chitarra e di
voce) viene importato come slide dall'altezza di partenza *reale* verso la
nota scritta: un wheel a -1 semitono che risale a 0 su un re diventa
`c#*4>d*4` (do# che sale a re), e uno a +1 che scende diventa `d#*4>d*4`.
L'altezza scritta nel MIDI è sempre quella d'arrivo. Un wheel fuori centro
che NON rientra mai sul centro durante la nota resta un offset statico del
canale (nota normale). Attenzione: gli slide di ST lavorano a semitoni
interi, quindi una piegatura reale di circa mezzo tono viene arrotondata al
semitono più vicino.

**Opzione "Riconosci accordi nell'import MIDI"** (**Opzioni** → casella
omonima, disattivata per default): quando un gruppo di note simultanee
corrisponde a una qualità di accordo standard (es. Do maggiore), viene
importato nella forma implicita equivalente (`C*4`) invece che come blocco
esplicito (`[c*4 e*4 g*4]`) — più leggibile e facile da trasporre a mano.
Un accordo non riconoscibile (es. una semplice quinta, ambigua tra
maggiore e minore) resta comunque un blocco esplicito. **Attenzione**: a
differenza del blocco esplicito, che riproduce sempre fedelmente il
voicing e il registro originali del MIDI, la forma implicita viene
**ri-vocalizzata automaticamente dal motore** in base allo strumento della
traccia al successivo export — utile per adattare l'accordo allo
strumento di destinazione, ma un giro import→export non riprodurrà più
necessariamente le stesse identiche note del file originale. Il
comportamento predefinito (blocco esplicito) resta quindi il più fedele.

## 27. Partiture: MusicXML, ABC e stampa

### 27.1 Esportare la partitura (MusicXML)

**Progetto → Esporta → Partitura MusicXML...** salva il brano come
partitura in formato **MusicXML** (`.musicxml`), che si apre con i
programmi di notazione: MuseScore (gratuito), Finale, Sibelius, Dorico e
molti altri. Da lì si può stampare, esportare in PDF, correggere la
grafica o aggiungere il testo. Come l'export MIDI, contiene le **tracce
udibili** (tiene conto di Solo e Mute); le tracce audio non hanno note e
restano fuori.

Cosa c'è nella partitura:

- **una parte per traccia**, con il nome della traccia;
- **le note** esattamente come le suona SoundText: gli accordi compaiono
  con le note scelte dal motore di voicing, i blocchi `[...]` come
  accordi scritti;
- **le sigle degli accordi** (`Am7`, `C/E`...) sopra il pentagramma,
  scritte solo quando l'accordo cambia, come in un lead sheet;
- **la tonalità** del progetto (sezione 8.3) come armatura di chiave;
  le note degli accordi usano i bemolle nelle tonalità con i bemolle;
- **metrica e tempo**, compresi i cambi per battuta (sezione 8.2) e i
  marcatori di tempo nelle tracce;
- **terzine, quintine e settimine** con la loro parentesi;
- **dinamiche** ricavate dalla velocity (`p`, `mf`, `f`...), scritte solo
  quando il nuovo livello dura almeno quattro note, **articolazioni**
  (staccato, stoppato, legato) e **pedale** del sustain.
- **le voci** dei blocchi `{ ; }` (sezione 4.8) come voci dello stesso
  pentagramma, con i gambi in su e in giù;
- **il testo cantato** (sezione 4.9) sotto le note, con trattini e
  linee di estensione.

Le chiavi seguono le convenzioni delle parti stampate: pianoforti e organi
su due pentagrammi (violino e basso, divisi al Do centrale), chitarre in
chiave di violino e bassi in chiave di basso con l'**8 sotto** (suonano
un'ottava sotto lo scritto), gli altri strumenti in chiave di violino o di
basso secondo il registro. La batteria usa il pentagramma a percussione
con le posizioni usuali (cassa in basso, rullante al centro, piatti in
alto con la testa a **x**).

Una durata che non corrisponde a un valore di nota (per esempio 5 crome)
viene scritta come note **legate**, e una nota che scavalca la stanghetta
prosegue legata nella battuta successiva.

**Limiti**: dentro una stessa voce due note che si sovrappongono
(succede nei brani importati da MIDI) non possono convivere: la prima
viene accorciata fino all'attacco della seconda. Per scrivere davvero più
voci si usano i blocchi `{ ; }`. Gli slide compaiono con la sola nota di
partenza.

### 27.2 Vedere e stampare la partitura (Vista → Partitura)

**Vista → Partitura...** (`Ctrl+Shift+P`) apre una finestra con le tracce
su pentagramma, impaginate in pagine A4: le stesse note, sigle, voci e
testo dell'esportazione MusicXML, **senza programmi esterni**. La finestra
resta aperta accanto all'editor e si **aggiorna mentre scrivi** (dopo una
breve pausa nella digitazione).

- **Tutte le tracce udibili** oppure **Solo la traccia selezionata**.
- **−** / **+**: zoom.
- **Esporta PDF...** salva la partitura in PDF (vettoriale, stampabile a
  qualsiasi dimensione); **Stampa...** la manda alla stampante.
- Se una traccia ha un errore di sintassi resta visibile l'ultima
  partitura valida, con l'avviso dell'errore.

**Progetto → Esporta → Partitura PDF...** fa lo stesso senza aprire la
finestra.

La partitura della **traccia selezionata** si vede anche **al posto del
testo**, senza aprire un'altra finestra: pulsante **Partitura** nella barra
dei comandi, accanto a **Struttura** e **Testo**. Selezionando un'altra
traccia nella colonna a sinistra cambia la partitura; **Testo** torna alla
notazione. Zoom, PDF e stampa sono gli stessi della finestra. In entrambe,
durante l'ascolto, le note che suonano diventano **rosse** e la pagina le
segue.

L'impaginazione è di **Verovio**, una libreria libera di incisione
musicale (LGPL) installata insieme a SoundText. Se manca, la finestra
spiega come installarla (`pip install verovio`); l'esportazione MusicXML
funziona comunque. Per ritocchi grafici (spaziature, testo libero sulla
pagina) resta la via MusicXML → MuseScore.

### 27.3 Importare una partitura (MusicXML)

**Progetto → Importa → MusicXML...** crea un nuovo progetto da una partitura
**MusicXML** (`.musicxml`, `.mxl` compresso o `.xml`), il formato di
scambio di MuseScore, Finale, Sibelius, Dorico e di quasi tutti i
programmi di notazione; molte partiture gratuite online si scaricano in
questo formato. Si può anche aprire direttamente dalla riga di comando
(`soundtext brano.musicxml`).

Cosa diventa la partitura:

- **una traccia per parte**, con il nome della parte ("Flauto",
  "Violino I"...) e lo strumento indicato nella partitura (o riconosciuto
  dal nome della parte); due voci sullo stesso pentagramma diventano voci
  della stessa traccia (blocchi `{ ; }`, sezione 4.8), come nell'import
  MIDI (sezione 26);
- **le note all'altezza reale**: gli strumenti traspositori (sax,
  clarinetto, tromba in Si♭, chitarra scritta all'ottava) suonano come si
  sentono, non come sono scritti;
- **tempo, metrica e tonalità**, con i cambi di tempo e di metrica, e le
  **dinamiche** (`p`, `mf`, `f`...) come velocity;
- **ritornelli, finali 1./2., D.C., D.S., Fine e Coda** restano scritti
  come nella partitura (`|:`, `|1.`, `$dc`...) e si suonano; dopo un D.C. o un D.S. i ritornelli non
  si ripetono e si suona l'ultimo finale, come d'uso;
- **le note legate** diventano una nota sola; una battuta **in levare**
  all'inizio diventa il levare del brano (`Levare:`);
- **le sigle degli accordi** (`Am7`, `G7b9`, `C/E`...) diventano una
  traccia **Accordi**: in un lead sheet (melodia e sigle) si sente e
  accompagna la melodia; se la partitura ha già altre parti che suonano
  l'armonia, la traccia è muta (basta togliere il Mute per sentirla).

La batteria scritta sul pentagramma a percussione diventa una traccia di
percussioni, con i suoni indicati nella partitura. Le note di
abbellimento (acciaccature, appoggiature scritte piccole) si leggono. Il
**testo cantato** diventa testo fra virgolette (sezione 4.9), con
trattini ed elisioni; le altre strofe restano sotto le stesse note (`"2: ..."`).
Quello che non si può scrivere in ST viene elencato in un avviso alla fine
dell'importazione.

### 27.4 Notazione ABC (importare ed esportare)

L'**ABC** è una notazione musicale in solo testo (standard 2.1), usata
dalle grandi raccolte di musica tradizionale e folk e da programmi come
abcjs, EasyABC, abcm2ps e abc2midi: un brano `.abc` si legge e si scrive
anche a mano.

**Progetto → Esporta → Partitura ABC...** salva le tracce udibili come un
brano ABC:

- ogni traccia è una **voce** (`V:`) con il suo nome e lo strumento
  (`%%MIDI program`); pianoforte e organo hanno due pentagrammi uniti da
  una graffa, le voci dei blocchi `{ ; }` stanno sullo stesso pentagramma
  (`%%score`); la batteria è sul canale 10, con le note dei suoni General
  MIDI;
- **tonalità** (`K:`), **metrica** (`M:`, con i cambi in tutte le voci),
  **tempo** (`Q:`), **sigle degli accordi** fra virgolette, **dinamiche**
  (`!mf!`), staccato e tenuto, **terzine** e le altre tuplet, le note
  legate da una battuta all'altra e il **testo cantato** (`w:`);
- chitarre e bassi usano la chiave all'ottava bassa (`treble-8`,
  `bass-8`), con le note scritte un'ottava sopra come vuole lo standard.

Gli slide diventano la loro prima nota; il pedale e le automazioni
(`vol=`, `pan=`... sezione 7.4) non si scrivono (non sono nello standard).

**Progetto → Importa → ABC...** crea un nuovo progetto da un brano ABC; se
il file ne contiene più d'uno, chiede quale (si può anche aprire dalla riga di comando: `soundtext brano.abc`).
Si leggono note, pause, accordi `[CEG]`, unità di nota (`L:`, o quella
che deriva dalla metrica), ritmo puntato (`>` `<`), tuplet `(3`,
`(p:q:r`, legature (anche fra battute, con le alterazioni), alterazioni
che valgono fino alla stanghetta, tonalità con i modi (`Dmix`, `Ador`...:
diventano la tonalità con la stessa armatura), cambi `[K:]` `[M:]` `[L:]`
`[Q:]`, **ritornelli e finali 1./2.**, la battuta **in levare**,
dinamiche, sigle degli accordi (nella traccia **Accordi**, come per il
MusicXML) e testo cantato con più strofe. Ogni voce è una traccia; le
voci sullo stesso pentagramma (`%%score (S A)`) stanno in una traccia
sola, e così i due pentagrammi del pianoforte (`{RH | LH}`). Lo
strumento viene da `%%MIDI program` (`%%MIDI channel 10` o `clef=perc`
per la batteria), altrimenti dal nome della voce. Le chiavi all'ottava,
`transpose=` e `octave=` suonano all'altezza reale. Si leggono anche le note
di abbellimento; quello che non si può scrivere viene elencato in un avviso.
Si ignorano le parti (`P:`) e le decorazioni che non cambiano il
suono.

---

# Parte 6 — Riferimento

## 28. Informazioni su SoundText

Menu **Aiuto → Informazioni su SoundText...** mostra nome e numero di
versione del programma, l'autore (Sergio Scolaro) e la licenza
(GPL-3.0), insieme a chi decodifica i file mp3/m4a/flac/ogg (il decodificatore di Qt Multimedia o `ffmpeg`, sezione 25) con
un'icona di spunta verde se disponibile, una croce grigia altrimenti:
utile per verificare rapidamente l'installazione senza dover aprire un
terminale.

### 28.1 File di log

Quando qualcosa non va come previsto (la riproduzione ripiega su un motore
di qualità inferiore, un SoundFont non si carica, un errore imprevisto),
SoundText lo annota con i dettagli tecnici nel file `soundtext.log` della
cartella di configurazione (`~/.config/soundtext` su Linux,
`%APPDATA%\SoundText` su Windows, `~/Library/Application Support/SoundText`
su macOS). **Aiuto → Apri il file di log** lo apre direttamente: è la
prima cosa da allegare se segnali un problema. Un errore imprevisto viene
anche mostrato in una finestra, senza chiudere l'app.

## 29. Tecnologie, ringraziamenti e licenze

### 29.1 Le tecnologie usate

SoundText è scritto in **Python 3** e si appoggia a queste librerie e a
questi programmi:

| Componente | A cosa serve in SoundText | Licenza |
|---|---|---|
| Python | il linguaggio del programma | PSF License |
| Qt 6 con PySide6 | l'interfaccia grafica | LGPL-3.0 |
| NumPy | il calcolo sull'audio: effetti, amplificatore, profili NAM, analisi | BSD-3-Clause |
| FluidSynth | la sintesi delle note con i SoundFont (SoundText la usa direttamente) | LGPL-2.1 |
| mido | lettura e scrittura dei file MIDI | MIT |
| python-rtmidi (RtMidi) | le tastiere MIDI esterne | MIT |
| sounddevice e PortAudio | l'ascolto e la registrazione | MIT |
| pedalboard (Spotify) | la catena di effetti e i plugin VST3 | GPL-3.0 |
| JUCE (dentro pedalboard) | il motore audio di pedalboard e l'host VST3 | GPL-3.0 (nella forma usata da pedalboard) |
| VST3 SDK di Steinberg (dentro pedalboard) | il formato dei plugin VST3 | GPL-3.0 nella versione inclusa in pedalboard (le versioni più recenti dell'SDK sono passate alla licenza MIT) |
| lilv e LV2 | i plugin LV2 su Linux (libreria di sistema, facoltativa) | ISC |
| FFmpeg (dentro Qt Multimedia) | la lettura di mp3, m4a, flac, ogg | LGPL-2.1 |
| ffmpeg (programma esterno, facoltativo) | la lettura dei file audio se il PySide6 in uso non ha il decodificatore di Qt | LGPL-2.1 o GPL, secondo come è stato compilato |
| Neural Amp Modeler | il formato dei profili `.nam`: SoundText ne rifà il calcolo con NumPy | MIT (il progetto NAM) |
| SoundFont FluidR3 GM, MuseScore General, TimGM6mb, FreePats | i suoni General MIDI, scaricati con Scarica e installa (non inclusi nelle build) | MIT, MIT, GPL-2.0, GPL-3.0 |

Alcuni formati e idee vengono da standard aperti o dalla letteratura:
**General MIDI** e il file MIDI standard, **MusicXML** (W3C Music Notation
Community Group) per l'export della partitura (27.1), l'algoritmo di
**Krumhansl-Schmuckler** per riconoscere la tonalità, i circuiti dei tone
stack Fender e Marshall per l'amplificatore (19).

Per costruire e verificare il programma servono anche **PyInstaller** (le
versioni portabili; la sua licenza GPL-2.0 ha un'eccezione per cui non si
estende al programma impacchettato), **pytest** (i test) e **reportlab**
(la guida PDF).

### 29.2 Ringraziamenti

SoundText esiste grazie al lavoro, quasi sempre volontario, di chi ha
creato e mantiene i progetti open source su cui si appoggia. Siamo in
debito in particolare con:

- la comunità di **FluidSynth**, che da oltre vent'anni fa suonare i
  SoundFont su ogni sistema, e **Frank Wen**, autore del SoundFont
  **FluidR3_GM**;
- **The Qt Company** e la comunità di **Qt for Python (PySide6)**;
- **Spotify** e gli sviluppatori di **pedalboard**, e il team di **JUCE**
  su cui pedalboard è costruito;
- il **RISM Digital Center** e gli sviluppatori di **Verovio**, che
  impagina la partitura (Vista → Partitura);
- **Alain de Cheveigné** e **Hideki Kawahara** (algoritmo YIN) e
  **Sebastian Böck** e **Gerhard Widmer** (SuperFlux), i cui articoli
  sono alla base del riconoscimento delle note dall'audio;
- gli autori di **mido**, di **RtMidi** (Gary P. Scavone) e di
  **python-rtmidi**, di **PortAudio** e di **sounddevice**;
- la comunità di **NumPy**;
- **Steven Atkinson** e la comunità di **Neural Amp Modeler**, con chi
  cattura e condivide i profili degli amplificatori (fra gli altri la
  raccolta di **pelennor2170** e il sito **Tone3000**);
- **David Robillard** e la comunità di **LV2** e **lilv**, e gli autori
  dei plugin di **Ardour** e **Guitarix**;
- **David Fau Casquel** (BestPlugins), che ha rilasciato le sue casse IR
  con licenza libera, e la comunità di **Guitarix**, che le conserva;
- **Steinberg**, che ha aperto il formato **VST3**;
- chi sviluppa i plugin gratuiti e open source, come **Surge XT**, e il
  **W3C Music Notation Community Group** per MusicXML.

Se usi SoundText e ti è utile, il modo migliore per ricambiare è
sostenere questi progetti: segnalare i problemi, contribuire, o fare una
donazione a quelli che la accettano.

### 29.3 Licenze e limiti alla distribuzione

Usare SoundText sul proprio computer, per qualunque scopo (anche
commerciale, anche per vendere la musica che ci si fa), **non ha limiti**:
le licenze qui sotto riguardano solo chi **distribuisce il programma** ad
altri (ne copia l'installazione, pubblica una build, lo vende o lo
include in un altro prodotto). La musica creata con SoundText è di chi la
crea: nessuna di queste licenze si applica ai brani, ai file `.st`, MIDI,
MusicXML o WAV prodotti.

**Il vincolo principale: la GPL-3.0.** **pedalboard** (con JUCE) è
distribuito con la licenza **GNU GPL versione 3**. Un programma che lo
include, come le build di SoundText, si può distribuire
solo alle condizioni della GPL-3.0:
- tutto SoundText va distribuito con la **licenza GPL-3.0** (o una
  compatibile), e chi lo riceve ha gli stessi diritti di usarlo,
  studiarlo, modificarlo e ridistribuirlo;
- insieme al programma (o su richiesta, secondo le regole della licenza)
  va reso disponibile il **codice sorgente completo** della versione
  distribuita, comprese le modifiche;
- non si possono aggiungere **restrizioni**: niente versioni a codice
  chiuso, niente divieti di copia o di modifica, niente sistemi che
  impediscano di installare una versione modificata;
- si può **vendere** una copia o chiedere un compenso per la
  distribuzione, ma chi la compra la può poi ridistribuire liberamente.

Una versione **a codice chiuso** di SoundText sarebbe possibile solo
togliendo pedalboard (e quindi la catena di effetti e i plugin VST3),
oppure sostituendolo o acquistando le licenze commerciali dei componenti
che le offrono (JUCE, Steinberg...).

**Le librerie LGPL: Qt/PySide6 e FluidSynth.** Si possono usare anche in
programmi non GPL, purché chi riceve il programma possa **sostituirle con
una propria versione**. Le build portabili di SoundText le tengono come
file separati accanto all'eseguibile, quindi la condizione è rispettata.
Vanno inclusi il testo della licenza LGPL e le indicazioni su dove avere
i sorgenti di queste librerie (per esempio un link alla versione usata).

**Le licenze permissive (MIT, BSD, ISC, PSF).** NumPy, mido, RtMidi,
PortAudio, sounddevice, lilv e il progetto NAM
chiedono solo di **conservare gli avvisi di copyright e il testo della
licenza** nella distribuzione.

**Marchi.** VST è un marchio registrato di Steinberg Media Technologies
GmbH, Qt di The Qt Company: i nomi si possono citare per dire che il
programma supporta quei formati o usa quelle librerie, non per far
credere che SoundText sia un loro prodotto. L'uso del logo VST ha regole
proprie di Steinberg.

**Contenuti scaricati e plugin di altri.**
- I **profili NAM consigliati** (Suoni → Scarica e installa..., voce *Profili NAM consigliati*) vengono dalla raccolta di pelennor2170, con licenza
  GPL-3.0: SoundText li scarica sul computer dell'utente, non li include
  nelle build. Chi li ridistribuisce deve rispettarne la licenza.
- Le **casse IR consigliate** (Suoni → Scarica e installa..., voce *Casse IR per gli amplificatori NAM*) sono il pacchetto BestPlugins Mega Pack 2 di David Fau
  Casquel, con licenza GPL v2 o successiva: anche queste SoundText le
  scarica sul computer dell'utente, insieme al testo della licenza, e non
  le include nelle build.
- I **plugin VST3 e LV2** (21) sono programmi di terzi, ciascuno con la
  propria licenza, anche a pagamento: SoundText li carica, ma non li
  include. Per distribuirli insieme a SoundText serve il permesso dei
  loro autori.
- I **SoundFont** non sono inclusi nelle build: quelli di **Scarica e
  installa** (FluidR3 GM e MuseScore General: MIT; TimGM6mb: GPL-2.0;
  FreePats percussioni: GPL-3.0) si scaricano sul computer dell'utente,
  con il testo della licenza accanto. Quelli scelti dall'utente hanno
  ciascuno la propria licenza: prima di includerne uno in una
  distribuzione, va controllata.

**La licenza di SoundText.** SoundText (Copyright © 2026 Sergio
Scolaro) è distribuito con la licenza **GPL-3.0**: il testo è nel file `LICENSE`. Autori, licenze e testi
integrali dei componenti di terze parti sono in `THIRD_PARTY_NOTICES.md`
e nella cartella `licenses/`. Gli script di build (versioni portabili per
Linux e Windows, AppImage, installer per Windows) li copiano accanto al
programma, e l'installer per Windows mostra la licenza durante
l'installazione.

**In pratica, per chi distribuisce una build di SoundText:**
1. lasciare accanto al programma `LICENSE`, `THIRD_PARTY_NOTICES.md` e la
   cartella `licenses/` (gli script di build lo fanno da soli);
2. rendere disponibile il **codice sorgente** della versione distribuita
   (per esempio il repository, con il riferimento esatto alla versione);
3. se si aggiunge alla build un componente nuovo, aggiungerne autori e
   licenza in `THIRD_PARTY_NOTICES.md` e il testo in `licenses/`;
4. non includere plugin, SoundFont o profili di terzi senza aver
   controllato che la loro licenza lo permetta.

Queste indicazioni riassumono le licenze dei componenti per aiutare a
orientarsi: **non sono una consulenza legale**. Per una distribuzione
commerciale o in un contesto particolare conviene rivolgersi a un
esperto di licenze software. I testi completi delle licenze sono sui siti
dei rispettivi progetti.

## 30. Installazione su Linux

Tre strade, dalla più semplice:

### Pacchetto pronto: AppImage o portable

Dalle [Release](https://github.com/openssound/soundtext/releases/latest) scarica uno dei due:
- **AppImage**: `SoundText-linux-<versione>.AppImage` e, nella stessa
  cartella, `setup-appimage.sh`. Lancia `./setup-appimage.sh`: installa con
  `sudo` le librerie di sistema che l'AppImage non contiene (FUSE 2,
  FluidSynth, PortAudio, lilv e le librerie grafiche di Qt) e rende
  eseguibile l'AppImage; con `--integra` aggiunge anche la voce nel menu
  delle applicazioni e il comando `soundtext`.
- **Portable**: `SoundText-linux-portable-<versione>.tar.gz`. Estrailo,
  lancia `./setup-portable-linux.sh` (le stesse librerie, senza FUSE; anche
  qui c'è `--integra`) e poi `./SoundText`.

### Con lo script install.sh

Dal codice (`git clone https://github.com/openssound/soundtext.git`, oppure
anche il solo `install.sh`: i sorgenti li scarica da sé) lancia
`./install.sh`. Installa le librerie di sistema con il gestore di pacchetti
(apt, dnf, pacman o zypper), copia il programma in
`~/.local/share/soundtext`, crea il virtualenv con le librerie Python, il
comando `soundtext` e la voce di menu. Rilanciato, aggiorna
l'installazione. `--yes` non fa domande; `--uninstall` toglie comando e
voce di menu ma lascia i tuoi progetti; `--purge` cancella anche quelli
(chiede conferma).

### A mano, dal codice

Le librerie di sistema:

```bash
# Debian, Ubuntu, Mint e derivate
sudo apt install python3-venv python3-pip fluidsynth libportaudio2 liblilv-0-0
# Fedora e derivate
sudo dnf install python3-pip fluidsynth portaudio lilv-libs
# Arch, CachyOS, Manjaro e derivate
sudo pacman -S --needed python-pip fluidsynth portaudio lilv
# openSUSE
sudo zypper install python3-pip fluidsynth portaudio liblilv-0-0
```

Poi il programma, in un virtualenv (le versioni giuste delle librerie
Python sono in `requirements.txt`, compresa la notazione `st-language`):

```bash
git clone https://github.com/openssound/soundtext.git
cd soundtext
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

Al posto delle ultime righe va bene anche `./run.sh`, che crea il
virtualenv da sé e lo aggiorna quando `requirements.txt` cambia.

### Note comuni

- **SoundFont**: al primo avvio SoundText propone di scaricare FluidR3 GM
  (**Suoni → Scarica e installa...**). Trova da solo anche quelli della
  distribuzione, per esempio `/usr/share/sounds/sf2/FluidR3_GM.sf2`
  (pacchetto `fluid-soundfont-gm` su Debian, Ubuntu e Fedora).
- **ffmpeg** non serve: i file mp3/m4a/flac/ogg li legge Qt Multimedia,
  incluso in PySide6. **Aiuto → Informazioni su SoundText...** mostra chi
  decodifica i file audio.
- Su un processore senza istruzioni AVX, `install.sh` e `run.sh` installano
  una versione di `pedalboard` (la libreria degli effetti) che ne fa a
  meno.
- In assenza di qualunque synth di sistema, il programma esporta comunque
  MIDI standard riproducibile con qualsiasi altro player.
- Gli strumenti personalizzati vengono salvati in
  `~/.config/soundtext/instruments.json` e sono quindi condivisi tra tutti
  i progetti dell'utente su quella macchina.
- Se `settings.json` o `instruments.json` sono rovinati SoundText parte lo
  stesso coi valori predefiniti, lo dice all'avvio e tiene una copia del file
  accanto all'originale, con `.rovinato` in fondo al nome.

## 31. Installazione su Windows

### Installer o versione portable

Dalle [Release](https://github.com/openssound/soundtext/releases/latest) scarica uno dei due:
- **Installer**: `SoundText-setup-<versione>.exe`. Installa SoundText fra i
  programmi, con le voci nel menu Start e il disinstallatore. Nell'ultima
  pagina una casella lancia `setup-windows.bat`, che controlla il Microsoft
  Visual C++ Redistributable (serve a Qt) e propone di installarlo con
  winget se manca. Il disinstallatore toglie il programma e lascia i tuoi
  file (brani, MIDI, SoundFont, profili).
- **Portable**: `SoundText-windows-<versione>.zip`. Estrailo, lancia
  `setup-windows.bat` e poi `SoundText.exe`.

FluidSynth è già dentro il pacchetto. `setup-windows.bat` propone anche
Python, che serve solo a `scarica_strumenti.bat` da riga di comando: la
finestra **Suoni → Scarica e installa...** non ne ha bisogno.

### Dal codice

```powershell
# Python 3.10+ da python.org (installer ufficiale, spunta "Add python.exe to PATH")
git clone https://github.com/openssound/soundtext.git
cd soundtext
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

**FluidSynth**: scarica i binari Windows dalla pagina delle release del
progetto
([github.com/FluidSynth/fluidsynth/releases](https://github.com/FluidSynth/fluidsynth/releases),
archivio `-win10-x64.zip`) e metti la cartella `bin\` (contiene
`libfluidsynth-3.dll`) nel `PATH` di sistema, oppure copia il suo
contenuto nella cartella di SoundText. In alternativa, con
[Chocolatey](https://chocolatey.org/): `choco install fluidsynth`.

### Note

- **SoundFont**: Windows non ne ha uno. Al primo avvio SoundText propone
  di scaricare FluidR3 GM con **Suoni → Scarica e installa...**; se ne hai
  già uno, impostalo da **Suoni → SoundFont → Scegli SoundFont
  (.sf2/.sf3)...**.
- **Importazione audio e microfono**: niente da installare. I file
  mp3/m4a/flac/ogg li legge Qt Multimedia, incluso in PySide6; il
  pacchetto `sounddevice` contiene già PortAudio.
- **Riproduzione**: se non c'è un player audio da riga di comando,
  SoundText usa il modulo `winsound` di Python. **Suoni → SoundFont →
  Mostra SoundFont in uso** mostra quale motore è attivo.

## 32. Installazione su macOS

Il modo più semplice è l'app pronta, **SoundText.app** in un'immagine disco
`.dmg`: non servono Homebrew, Python né il Terminale. Lo script
`install-macos.sh` resta per chi preferisce installare dal codice.

### Pacchetto pronto: SoundText.app

Dalle [Release](https://github.com/openssound/soundtext/releases/latest)
scarica la `.dmg` per il tuo Mac (menu Apple → **Informazioni su questo
Mac**):

| Il tuo Mac | Cosa scaricare |
|---|---|
| Chip Apple (M1 e successivi) | `SoundText-macos-arm64-<versione>.dmg` |
| Processore Intel | `SoundText-macos-x86_64-<versione>.dmg` |

Serve macOS 13 Ventura o più recente. Apri la `.dmg` e trascina
**SoundText** nella cartella **Applicazioni**. FluidSynth e il motore SFZ
interno sono già dentro l'app; al primo avvio SoundText propone di
scaricare un SoundFont.

**Primo avvio di un'app non firmata.** Finché SoundText non è firmato con
un certificato Apple, la prima volta macOS dice che l'app non può essere
verificata. Apri **Impostazioni di Sistema → Privacy e sicurezza**, scorri
fino a **Sicurezza** e premi **Apri comunque** accanto a SoundText, poi
conferma con la password del Mac. Si fa una volta sola (il «Leggimi» nella
`.dmg` lo spiega passo per passo).

- **I tuoi file**: i brani si salvano in **Documenti/SoundText**, mai
  dentro l'app; impostazioni e strumenti stanno in
  `~/Library/Application Support/SoundText`, il registro degli errori in
  `~/Library/Logs/SoundText.log`.
- **Aprire un brano dal Finder**: doppio clic su un file `.st`.
- **Aggiornare**: scarica la `.dmg` nuova e sostituisci l'app in
  Applicazioni; brani e impostazioni restano.
- **Versione Intel su un Mac con chip Apple**: funziona con Rosetta, ma è
  più lenta e non carica i plugin solo arm64: scegli la versione arm64.
- **Se usavi install-macos.sh**: l'app nuova legge le stesse impostazioni
  e gli stessi strumenti. I brani salvati prima stanno in
  `~/Library/Application Support/SoundText/songs` (aprili da **Progetto →
  Apri**). Il comando `soundtext` e la vecchia SoundText.app in
  `~/Applications` si tolgono con `./install-macos.sh --uninstall`, che non
  tocca brani e impostazioni.

### Con lo script install-macos.sh

Dal codice (`git clone https://github.com/openssound/soundtext.git`, oppure
anche il solo `install-macos.sh`: i sorgenti li scarica da sé) lancia
`./install-macos.sh`. Installa Homebrew se manca (chiede conferma), poi con
Homebrew FluidSynth, PortAudio e Python; copia il programma in
`~/Library/Application Support/SoundText`, crea il virtualenv, il comando
`soundtext` e **SoundText.app** in `~/Applications` (visibile in Launchpad
e Spotlight). Rilanciato, aggiorna l'installazione. `--yes` non fa
domande; `--uninstall` toglie comando e app ma lascia i tuoi progetti;
`--purge` cancella anche quelli (chiede conferma).

### A mano

```bash
brew install python@3.12 fluidsynth portaudio
git clone https://github.com/openssound/soundtext.git
cd soundtext
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

### Note

- **FluidSynth**: Homebrew mette `libfluidsynth` in `/opt/homebrew/lib`
  (Apple Silicon) o `/usr/local/lib` (Intel); SoundText la trova da solo.
- **SoundFont**: macOS non ne ha uno. Al primo avvio SoundText propone di
  scaricare FluidR3 GM con **Suoni → Scarica e installa...**; se ne hai
  già uno, impostalo da **Suoni → SoundFont → Scegli SoundFont
  (.sf2/.sf3)...**, oppure mettilo in
  `~/Library/Audio/Sounds/Banks/FluidR3_GM.sf2`.
- **Importazione audio**: i file mp3/m4a/flac/ogg li legge Qt Multimedia,
  incluso in PySide6; niente `ffmpeg` da installare.
- **Riproduzione**: SoundText usa `afplay`, incluso in macOS.
- **Permessi del microfono**: alla prima registrazione macOS chiede il
  permesso per il programma da cui hai avviato SoundText (SoundText.app o
  il terminale): va concesso da **Impostazioni di Sistema → Privacy e
  sicurezza → Microfono**, altrimenti la registrazione resta muta. Se il
  permesso è negato, SoundText lo dice prima di registrare, con un pulsante
  che apre quell'impostazione.


---

## 33. Uso con lo screen reader

SoundText si scrive come testo: è la forma più adatta a chi non vede. Funziona con **NVDA** e **JAWS** su Windows,
**VoiceOver** su macOS e **Orca** su Linux. Ogni controllo ha un nome (un pulsante con la sola icona prende il nome dal
suo suggerimento) e i messaggi della barra di stato (salvato, esportato, plugin caricato, errore) vengono annunciati.

**Scrivere e muoversi**

- Il testo della traccia è un normale campo di testo: le frecce lo percorrono, `|` separa le battute.
- **Ctrl+K** cerca un comando per nome, senza passare dai menu.
- **Dove sono?** (Ctrl+Maiusc+W): dice traccia, battuta, tempo, nota o accordo e box del cursore («Melodia, battuta 5,
  terzo tempo, accordo La minore, box Ritornello»).

**Ascoltare quello che si è scritto**

- **Suona la nota o l'accordo sotto il cursore** (Ctrl+Alt+1), **Suona la battuta corrente** (Ctrl+Alt+2) e **Suona dal
  cursore** (Ctrl+Alt+3), nel menu Riproduzione: il modo più veloce per controllare l'ultima riga.
- **F5** suona il brano, **F6** lo ferma.

**Correggere**

- **Vai all'errore successivo** (F8) e **precedente** (Maiusc+F8), nel menu Modifica: il cursore si sposta sul punto e il
  messaggio viene annunciato («battuta 5: manca un quarto»). Senza errori lo dice.

**Esportare**: il menu **Progetto → Esporta** si apre con Alt+P e si percorre con le frecce; ogni finestra si chiude con Esc.

Per i pulsanti delle viste grafiche (Struttura, Partitura) il testo del brano resta la via più accessibile: tutto
quello che si fa con il mouse si può scrivere nel testo. Sul telefono SoundText Mobile ha il comando «Leggi», che dice
a voce la battuta del cursore.
