# Guida di stile — Steal&Sleeve

> Direzione approvata dall'utente il 2026-12-19 (#90) sul prototipo `prototype/cartoon-style` (commit 3b79d9e). Questa guida vale per **tutto** quello che si vede nel gioco: mondo, personaggi, negozi, retrobottega e creature delle carte. Lo SPEC rimanda qui (§1, §7.2, §13).

**In una riga:** cartoon 3D curato, forme morbide e smussate, materiali che si distinguono al tatto (plastica, tessuto, legno, metallo, vernice), luce d'interno calda con ombre morbide. Niente texture dipinte per gli oggetti, niente palette unica. **La leggibilità viene prima di tutto:** da 5 m devi capire cos'è un oggetto e dove guarda un commesso.

| | |
|---|---|
| ![Angolo di negozio](art-style/1_angolo.png) | ![Espressioni del commesso](art-style/2_espressioni.png) |
| L'angolo di negozio con tutti gli effetti | Tranquillo, sospettoso, arrabbiato |
| ![Scaffale](art-style/3_scaffale.png) | ![Bancone](art-style/4_bancone.png) |
| Scaffale con le bustine di stagnola | Bancone con cassa e campanello |

Senza effetti, per confronto (la forma deve reggere anche così, è la qualità grafica "Bassa"):

![Senza effetti](art-style/1_angolo_senza_effetti.png)

---

## 1. Forme

- **Niente spigoli vivi.** Ogni scatola ha un **bevel** (modificatore *Bevel*, `segments = 3`, *Clamp overlap* attivo) e lo *Shade smooth by angle* a 35° (40° per i cilindri). Raggio del bevel in proporzione alla grandezza:

  | Oggetto | Esempi | Raggio del bevel |
  |---|---|---|
  | Piccolo (< 20 cm) | bustina, targhetta, chiave, campanello | 0,5–1 cm |
  | Medio (20 cm – 1 m) | cassa, ripiani, box, scarpe | 1–2 cm |
  | Grande (> 1 m) | scaffale, bancone, macchinari, veicoli | 2–4 cm |
  | Architettura | muri, cornici, marciapiedi | 1–2 cm solo sugli spigoli che si vedono |

- **Proporzioni un po' esagerate**, mai realistiche: le cose che si usano (maniglie, pulsanti, campanello, chiavi) sono **più grandi del vero di circa 1,5 volte**, così si vedono e si mirano.
- **Silhouette prima dei dettagli:** un oggetto si riconosce dalla sagoma nera. Pochi dettagli grossi, non tanti piccoli.
- **Budget di triangoli** (misurato nel prototipo, regge decine di personaggi a schermo):

  | Cosa | Triangoli |
  |---|---|
  | Personaggio | ≤ 12.000 (LOD ~3.000 per la folla della Fiera) |
  | Mobile grande (scaffale, bancone, macchinario) | ≤ 4.000 |
  | Veicolo di vendita col carico; mezzo del corriere; drone | ≤ 4.000 |
  | Nastro trasportatore (una cella, dritta o in curva) | ≤ 600: nel capannone ce ne sono centinaia |
  | Oggetto piccolo (bustina, box, chiave, granata) | ≤ 600 |
  | Telecamera; Aspiratore coi due bocchettoni; nascondiglio della chiave; vortice | ≤ 1.100; ≤ 1.800; ≤ 1.600; ≤ 2.000 |
  | Kit di pareti di un angolo di negozio | ≤ 10.000 |
  | Stanza del retrobottega con la stradina del veicolo | ≤ 10.000; il capannone (dal livello 5) ≤ 16.000 |
  | Pezzo di palazzina (piano terra o piano; tetto) | ≤ 1.100; ≤ 400 |
  | Negozio visto da fuori (facciata, insegna, tende e arredo) | ≤ 8.000 fino al livello 3; ≤ 10.000 al 4; ≤ 12.000 al 5 e al Megastore |
  | Lampione; arredo di tutta la strada (panchine, cestini, buche…); cordoli e strisce; nastro da inaugurazione | ≤ 600; ≤ 7.500; ≤ 3.000; ≤ 2.300 |
  | Ferramenta Industriale, interno compreso | ≤ 11.000, più 1.500 per le luci |
  | Una traversa intera (passaggio, insegna e via) | ≤ 12.000 le fumetterie; ≤ 17.500 la Galleria, che ha anche la volta, la piazza e la transenna |
  | Tenda e insegna di un negozio delle traverse | ≤ 1.200 |
  | Tendone della Fiera (tetto, teli e luci); piazza davanti (insegna, ingresso, bancarelle) | ≤ 9.000; ≤ 11.000 |
  | Creatura di una carta (corpo + parti) | ≤ 3.000 |
  | Obiettivo finale (villa, yacht, castello, isola) col suo paesaggio | ≤ 40.000: ce n'è uno solo per città |
  | Cancello di un tema con ante e termometro | ≤ 12.000 |
  | Piazzetta della Statua (selciato, alberi, panchine), senza le case | ≤ 12.000 |
  | Arredi di un tema lungo la strada; tetti degli edifici ai bordi | ≤ 12.000; ≤ 12.000 |
  | Statua del giocatore | ≤ 5.000 |

- Le cose ripetute tante volte (bustine sugli scaffali, carte a terra) vanno in `MultiMeshInstance3D` con il colore per istanza.

## 2. Personaggi

Tutti i personaggi (commessi, controllori, clienti, Banda, agente immobiliare, il ladro nelle Polaroid) seguono le stesse regole; cambiano proporzioni, vestiti e colori.

- **Corpo a fagiolo:** busto a capsula schiacciata, gambe e braccia a capsula, **niente dita** (mano a pallina), scarpe a scatola smussata. Si deforma bene con uno scheletro semplice.
- **Proporzioni:** testa grande (circa **1 testa ogni 3,8**). Il commesso è alto 1,86 m con gli occhi a 1,62 m, l'altezza del cono visivo (le forme del prototipo, alto 1,67 m, scalate di 1,11). Il commesso è il riferimento; i clienti variano altezza (±15%) e pancia, la Banda è più bassa e magra, il controllore più alto e squadrato.
- **Testa come nodo separato** con il perno al collo: il cono visivo la segue (§4 dello SPEC), e gira prima del corpo.
- **Cappellino con visiera** e **nasone**: servono a leggere **da lontano dove guarda**, anche di spalle. Ogni personaggio che sorveglia li ha; i clienti possono avere altri copricapi, ma sempre uno che punta in avanti.
- **Divisa del colore del negozio:** grembiule (o gilet), cappellino e targhetta riprendono il colore del negozio (§5). Camicia crema, pantaloni blu scuro, scarpe scure: la base è sempre neutra, il colore del negozio spicca.
- **Chi è chi:** ogni ruolo si riconosce da lontano dal colore e dal copricapo. Commesso: grembiule e cappellino del colore del negozio (rosso pomodoro col papillon nel tuo); controllore: giubba blu notte a doppio petto, cappello rigido con la visiera, distintivo e mazzo di chiavi; agente immobiliare: completo petrolio, cravatta rossa e cappello a falda; corriere: giacca a vento arancione, casco e borsa a tracolla; Banda: maglia a righe blu notte, bandana rossa e sacco, il Capobanda in impermeabile e cappello a falda; incappucciati: tunica scura, faccia in ombra e occhi che brillano; Riccone: cilindro, pelliccia e panciotto dorato; Influencer: piumino rosa e coda alta.
- **I commessi sono dodici persone**, scelte dal seed: tre corporature, capelli, baffi, barbe e occhiali diversi. Nello stesso negozio non se ne vedono due uguali.
- **I clienti sono altre dodici persone** su quattro corpi (felpa, polo con la pancia, giacca aperta, tunica), alte da 0,87 a 1,12 volte il commesso. Lontano dalla camera usano una versione leggera, sotto i 3.100 triangoli.
- **Scheletro condiviso** da 16 ossa: radice, bacino, busto, testa, 2 × (braccio, avambraccio, mano), 2 × (coscia, gamba, piede). Nomi delle ossa e delle animazioni, pesi ed export sono in `blender/README.md` ("Personaggi"), fissati dal commesso (#95).

### 2.1 La faccia

**Niente visiera nera né occhi luminosi** (scartati dall'utente). La faccia è **dipinta sulla pelle della testa da uno shader** (forme a distanza, nessuna texture): occhi bianchi con pupille e un riflesso, palpebre, sopracciglia e bocca. È il materiale `skin` della libreria, con lo shader `assets/shaders/skin.gdshader`; la posizione la leggono le UV del modello (`blender/README.md`, "Pelle e faccia").

Parametri dello shader, guidati dal codice:

| Parametro | Valori | Cosa fa |
|---|---|---|
| `expression` | 0 tranquillo, 1 sospettoso, 2 arrabbiato (i valori in mezzo sfumano) | forma di palpebre, sopracciglia e bocca |
| `blink` | 0–1 | chiude le palpebre (sbattere ogni 3–6 s, a caso) |
| `look` | vec2 in metri | sposta le pupille verso dove guarda |
| `skin` | colore | tono della pelle |
| `hair` | colore | sopracciglia, dello stesso colore di capelli e baffi |

Le espressioni e quando si usano (stati di §4.2 dello SPEC):

| Espressione | Com'è | Stato del commesso |
|---|---|---|
| **Tranquillo** | occhi aperti, sorriso | Distratto, Girovago, al telefono o alla cassa |
| **Sospettoso** | palpebre basse, un sopracciglio alzato, sguardo di lato, bocca storta | Curioso, sospetto che sale, indaga |
| **Arrabbiato** | sopracciglia a V, palpebre inclinate, broncio | flagrante, richiamo, cacciata |

- Le espressioni **non** usano blend shape: cambiano solo i parametri dello shader. Il cambio dura ~0,15 s (interpolato), così non scatta.
- **Toni della pelle:** almeno 6, dal chiaro allo scuro, scelti dal seed del personaggio; nessun tono è legato a un ruolo.

## 3. Materiali condivisi

Al posto della palette 256×256 c'è una **libreria di materiali condivisi** in `res://assets/materials/` (elenco dei nomi in `blender/README.md`). In Blender ogni parte usa un materiale **chiamato come uno della libreria**; all'import Godot lo sostituisce con quello condiviso, così non nascono copie. Un nome sconosciuto dà un avviso.

| Famiglia | Ruvidità | Metallo | Altro | Esempi |
|---|---|---|---|---|
| **Plastica** | 0,3–0,4 | 0 | clearcoat 0,3 per la plastica lucida | cassa, pulsanti, box, targhette, giocattoli |
| **Tessuto** | 0,8–0,9 | 0 | — | vestiti, cappellini, tende, tendoni |
| **Legno** | 0,45–0,55 | 0 | clearcoat 0,4 per il legno scuro verniciato | scaffali, bancone, pavimenti, casse |
| **Vernice** | 0,45 | 0 | — | parti dipinte del colore del negozio, insegne |
| **Metallo** | 0,25–0,3 | 1 | acciaio, oro, ottone, rame | gambe dei mobili, campanello, macchinari, chiavi |
| **Stagnola** | 0,28 | 0,85 | colore per istanza | la pellicola delle bustine |
| **Vetro** | 0,05 | 0 | trasparente o leggermente emissivo | vetrine, finestre, lampade |
| **Carta** | 0,6 | 0 | — | etichette, cartelli, Foglietto, Polaroid |
| **Gomma** | 0,7 | 0 | — | scarpe, ruote, nastri trasportatori |
| **Emissivo** | — | — | energia 1,5–6 | schermi, lampadine, insegne al neon |
| **Intonaco** | 0,95 | 0 | — | muri, soffitti |

- **Colori della base** (dal prototipo): pelle `#f2c29b`, camicia `#ece6d6`, pantaloni `#3d4a6e`, scarpe `#33303b`, legno chiaro `#d8a06a`, legno scuro `#8a5a3b`, plastica crema `#f4ead2`, plastica scura `#3a3644`, acciaio `#c8ccd4`, oro `#e6c069`, intonaco `#f2e3cb`, boiserie `#5e8f7c`, cornici `#fbf3e1`.
- **Il colore del negozio** (§5) sta in **2–3 materiali** per negozio: `paint_shop`, `fabric_shop`, `plastic_shop`. Per ridipingere un negozio si cambiano solo quelli.
- **Texture solo dove servono davvero:** decalcomanie (§4) e dettagli che lo shader non sa fare. Piastrelle, scacchi, faccia: shader. Nessuna texture dipinta su mobili o personaggi.

## 4. Insegne, scritte e decalcomanie

- **Le scritte sono `Label3D`** (o `Label` nella UI), mai dipinte in una texture: così si traducono (§11 dello SPEC) e restano nitide. Font del gioco, contorno scuro sottile se lo sfondo è chiaro.
- **Le scritte nel mondo sono poche e grandi:** un'insegna ha al massimo 2 righe; da 10 m si legge.
- **Insegne dei negozi:** pannello di vernice del colore del negozio con cornice smussata crema, nome del negozio in `Label3D`. Dal livello 4 l'insegna è luminosa (emissivo), al Megastore è al neon.
- **Decalcomanie** (`Decal` di Godot) per: loghi inventati sui poster, adesivi degli smistatori (§6.4), sporco leggero sui marciapiedi, crepe. Mai brand esistenti.
- **Le bustine** sono stagnola del colore del set con un'etichetta di carta crema; il nome del set è una `Label3D` solo quando la bustina è grande (in mano, sul banco), sugli scaffali basta il colore.

## 5. Colori per negozio e per livello

Ogni negozio ha **un colore principale** che sta su divisa del commesso, insegna, parti verniciate degli scaffali e tende. Il colore dipende dal **livello** del negozio, così si riconosce da fuori quanto è sorvegliato. Il livello cambia anche **i materiali**: più sale, più il negozio è ricco.

| Livello | Colore principale | Materiali e arredo |
|---|---|---|
| 1 | verde acqua `#2f9c8c` | legno chiaro, intonaco, una lampada; bottega di quartiere |
| 2 | arancio `#e07a3a` | legno chiaro e qualche plastica, vetrina più grande |
| 3 | lampone `#c8507e` | legno scuro verniciato, pavimento a scacchi, specchio antitaccheggio |
| 4 | blu petrolio `#2b5f86` | plastica lucida e metallo, insegna luminosa, vetrine dei box |
| 5 | bordeaux `#8c2f4a` con rifiniture in oro | legno scuro, ottone, moquette; negozio di lusso |
| 6 — Megastore | giallo `#f2c230` su nero `#22202a` | metallo, vetro e neon; scaffali alti, luce fredda da centro commerciale |

- **Dentro i negozi (#140)** il pavimento dice subito il livello: doghe chiare (1), doghe larghe e tappeto arancio (2), scacchi lampone (3), lastre lucide (4), moquette bordeaux con la cornice d'oro (5), lastre grigie con la corsia gialla (6). Lo disegna uno shader solo (`shop_floor.gdshader`, un materiale `floor_shop_<n>` per livello). Fino a 1,9 m dietro scaffali e vetrinette niente sporge dal muro più di 2 cm, e i quadri mai più di 10: coni visivi e percorsi non cambiano.
- **Mai usare come colore principale di un negozio i colori puri delle rarità** (grigio, verde, blu, viola, rosso, oro delle carte, §7.2 dello SPEC): sulla strada il colore dice il livello, sulla carta la rarità, e non si devono confondere.
- **Due negozi vicini dello stesso livello** si distinguono per insegna, tende e arredo esterno (dehors, aiuola, parcheggetto), non per colore. Ognuno ha tre varianti, e i negozi accanto e di fronte le hanno tutte diverse (`StreetFront.look_of`).
- **Ferramenta Industriale:** grigio e giallo da cantiere, metallo e lamiera, l'unica con le luci accese la sera.
- **Il tuo negozio:** crema e legno, colore d'accento **rosso pomodoro** `#d9483b` (cartello APERTO/CHIUSO, grembiule del tuo commesso). Cresce con il retrobottega ma resta riconoscibile.
  - **Il locale (#142)** è uguale a ogni livello: tende a righe pomodoro e crema, fascia pomodoro coi semi delle carte, doghe chiare, boiserie crema, travi di legno. I livelli aggiungono l'insegna al neon (2), tappeto, alberelli e lampadario (4) e la targa Boutique (5).
  - **Il retrobottega (#142)** ha tre epoche: doghe e boiserie di legno come il locale (livelli 1–2), magazzino con la fascia pomodoro, i pilastrini e le lastre grandi quanto una cella (3–4), capannone di lamiera con capriate rosse e cemento (dal 5). Neon freddi a ogni livello; attorno al varco del veicolo la baia a strisce gialle e nere. È un kit di moduli larghi come una cella (1,5 m): sotto i 2 m niente sporge dai muri più di 2 cm.
  - `wood_walnut` è il legno scuro **opaco** di questi mobili: `wood_dark` ha uno strato lucido che di giorno riflette il cielo e diventa blu sui piani larghi.
- **Temi delle città** (§3.1 dello SPEC) cambiano solo l'esterno: provincia (intonaci caldi, tegole), mare (bianco e azzurro, legno sbiancato), montagna (pietra grigia, legno scuro, tetti spioventi), tropicale (colori accesi, legno chiaro, palme).

## 6. Luce

Effetti del prototipo (Forward+): **ombre morbide**, **SSAO**, **SSIL**, **bagliore**, tonemapping **AgX**, MSAA 4×. Le ombre morbide in qualità Ultra costano ~4,8 ms: nel gioco qualità **Media o Alta**, ombre solo sulle luci principali. SSAO + SSIL + bagliore insieme costano meno di 1 ms. I preset sono in `res://assets/environments/` (#93): ognuno è un `Environment` più le lampade che accende; li mescola `CityLighting` (SPEC §13). Niente SDFGI né lightmap: il rimbalzo della luce lo fa SSIL.

| Preset | Cielo e ambiente | Luce principale | Note |
|---|---|---|---|
| **Strada di giorno** | cielo azzurro chiaro, ambiente freddo leggero | sole caldo (`#ffebcc`, ~2,4) con ombre morbide | nebbia leggerissima in fondo alla strada, la villa si staglia |
| **Strada di sera** | cielo blu scuro con l'ultimo arancio all'orizzonte | lampioni caldi; solo Ferramenta e tuo negozio illuminati da dentro | finestre dei negozi chiusi spente; bagliore più forte su insegne e lampioni |
| **Interno dei negozi** | ambiente `#c7d1f2` a 0,38, esposizione 1,05 | lampade a sospensione calde (`#ffdba8`, ~1,6) con ombre; sole dalla vetrina | è il preset del prototipo; al Megastore luce più fredda (`#dbedff`, 1,5, gruppo `megastore_lamps`) |
| **Tuo negozio e retrobottega** | ambiente neutro | lampade calde nel locale, neon freddi nel retrobottega | il retrobottega diventa magazzino: luce da capannone ai livelli alti |

- **Tonemapping sempre AgX**: tiene i colori saturi senza bruciarli.
- **Il passaggio giorno→sera** interpola tra i due preset della strada, senza scatti. Entrando da una porta l'ambiente passa a quello dell'interno nello stesso modo; dalla vetrina si vede sempre il cielo dell'ora.
- **I negozi hanno il soffitto:** dentro la luce viene dalla lampada (con ombre morbide), non dal sole.
- **Lampioni** lungo i marciapiedi (`street_lamp.tscn`), spenti di giorno e accesi dal preset della sera.
- **Qualità "Bassa"** spegne SSAO, SSIL, bagliore e ombre morbide: la scena deve restare leggibile (vedi lo screenshot senza effetti). Le ombre hanno una voce loro (SPEC §10.2): si parte da spente in Bassa, ridotte in Media, complete in Alta.

## 7. Creature delle carte

**Decisione (con l'utente, 2026-12-19):** le creature seguono il **cartoon leggero**. Restano le **stesse parti modulari** di §7.2 dello SPEC (8 corpi, 8 paia di occhi, 8 bocche, 8 corna/orecchie, 5 accessori per set), ma:

- **smussate** come il resto del mondo (bevel e smooth, raggi della tabella del §1);
- con i **materiali condivisi** (plastica, tessuto, metallo…) colorati con la **palette del set** invece di colori piatti;
- **occhi e bocche** possono essere modelli o la faccia dipinta dallo shader dei personaggi (§2.1), con un'espressione fissa scelta dal seed;
- **≤ 3.000 triangoli** per creatura, così la foto della carta resta nei tempi di §7.2 (20–45 ms).

**Nuova direzione delle carte, "Figurina" (con l'utente, 2026-12-31, #228; prende il posto della "Scrigno" della #221):** la carta sembra una figurina stampata, disegnata a inchiostro. Layout e regole nello SPEC §7.2.

- **illustrazione** disegnata: colori a tre toni, ombre virate al viola con tratteggio, contorno scuro più spesso sulla creatura e più fine sulla scena;
- **scena a tema:** il mostro sta in un luogo del set e ci fa qualcosa, non è in posa su una pedana;
- **cornice** piatta nello stesso tratto: linee scure un po' tremate, retino a puntini, niente metallo né sfumature;
- **sagome diverse** tra loro prima dei dettagli; niente personaggi che ricordano quelli di altri film o giochi;
- la **rarità si legge** da colore e stelle insieme, mai solo dal colore.

Le illustrazioni si preparano prima in Blender, quindi il limite dei 3.000 triangoli qui sopra vale solo per le creature montate nel gioco.

Prototipo e immagini: `prototypes/card_creatures/`.

**Varianti dell'inchiostro (#227):** Fumetto con ombre a retino e contorni grossi; Pixel a blocchi di 5 px e 44 colori; Neon di notte, con i contorni accesi del colore di ogni cosa; Museo con la creatura di marmo tinto e venato, corna e accessori d'oro; Schizzo a matita e pastello su foglio a quadretti. Sono in `blender/cards/`.

Per le creature 3D di riserva gli stili Fumetto, Pixel, Neon e Schizzo restano **filtri** sulla foto della creatura; il Museo cambia solo i materiali (marmo tinto, oro). Lo stile **Classico** diventa "cartoon a colori pieni" invece di "low-poly a colori piatti".

## 8. Asset del mondo da produrre

Elenco per la milestone di produzione. Ogni asset arriva con la sua **scena visiva** (§12.6 dello SPEC): stessi nomi dei `Marker3D`, stesso ingombro, logica e test non si toccano. ✅ = c'è già un modello o una scena segnaposto da rifare nel nuovo stile.

**Personaggi** (scheletro condiviso, faccia a shader)
- definitivi (#137): commesso ✅ (dodici persone), il tuo commesso ✅, controllore ✅, agente immobiliare ✅, corriere ✅; i suoi mezzi (#144): bicicletta ✅, motorino ✅
- definitivi (#138): clienti ✅ (dodici persone su quattro corpi, più il Riccone e l'Influencer), membri della Banda ✅ (tre, più il Capobanda), incappucciati ✅, giocatore nelle Polaroid ✅
- animazioni comuni fatte in #95: `idle`, `walk`, `phone`, `work` (cassa, scaffale), `surprise`, `shout` ("EHI!"), `grab` (colletto); la testa la gira il codice. Da aggiungere quando servono: spinge fuori, spacchetta al banco

**Negozi da svaligiare** (un kit per livello, 6 livelli)
- definitivi (#139): facciata `shop_facade_l<n>` ✅ per ogni livello, con le vetrine; porta del negozio ✅ nel colore del livello
- definitivi (#140): interno `shop_interior_l<n>` ✅ per ogni livello, con boiserie, cornici, quadri e lampade; mobili ✅ (bancone con cassa, vetrinetta con anta e serratura, specchio antitaccheggio, targa "Vecchie edizioni", serranda), un modello solo per tipo che prende i materiali del livello da `ShopLook`
- scaffale piccolo ✅, scaffale lungo ✅, tavolo dei giocatori ✅, ventaglio di carte ✅, telecamera, bustina, box e chiave (sotto)
- definitivi (#141): bustina ✅ di stagnola con le saldature a zigzag e la pancia gonfia; box ✅ con coperchio, fascia d'oro e bollino «×12»; chiave ✅ d'oro, una volta e mezza il vero, col cartellino rosso; nascondigli `key_spot_*` ✅ (cassetto, giacca, vaso, registratore, zerbino), dove la chiave si vede sempre almeno in parte; telecamera ✅, che dice dove guarda con la visiera, l'anello giallo attorno all'obiettivo e le frecce rosse sui fianchi e sotto

**Attrezzi del ladro**
- definitivi (#141): Aspiratore ✅ (tubo, bocchettone di serie e largo), granata ✅, vortici ✅ (tromba d'aria, gorgo, buco nero): grandi forme piatte a pochi colori, che girano con uno shader
- arredo esterno `shop_front_l<n>` ✅, definitivo (#139): dehors con tavolini, fioriere, parcheggetto delle bici, tende, insegne (con le lampade fino al livello 3, luminosa al 4, con le lampadine al 5, al neon al Megastore)
- definitivi (#145): Fiera, tendone `fair_interior` e `fair_facade` ✅ rosso e crema a tre punte, con le lampadine in fila (dentro usa scaffali e bancone dei negozi); `fair_front` ✅ con insegna a lampadine, pennoni, baldacchino d'ingresso e cinque bancarelle (palloncini, popcorn, carte, zucchero filato, tiro a segno); transenna a strisce col manifesto "Prossima Fiera" ✅ a forma di tendone

**Città** (un set di esterni per tema: provincia, mare, montagna, tropicale)
- definitivi (#145): lampione `street_lamp` ✅ di ghisa col collo di cigno e gli anelli d'oro; `street_furniture` ✅ con panchine, cestini, idranti, buche delle lettere, paletti e alberelli, più cordoli, giunti, linee e strisce pedonali; nastro con palloncini ✅
- palazzine ✅ (kit modulare `palazzine_kit`: piani terra, piani, tetti; colori, persiane e tetti dal tema), grata "Lavori in corso" ✅ (`street_grate`)
- definitivi (#146): villa ✅ sulla collinetta con atrio, giardino e piscina di carte; yacht ✅ al molo, castello ✅ sulla rupe col cortile del tesoro, isola ✅ con la casa di paglia e il vulcano, ognuno col suo orizzonte; cancelli dei quattro temi ✅ con cartellone a termometro; cartonati, coriandoli e fuochi della festa ✅; Statua del giocatore ✅ con basetta e monumento, al centro della sua piazzetta ✅ circondata dalle palazzine
- definitivi (#146): edifici ai bordi ✅ (facciate disegnate da uno shader, tetti veri diversi per tema) e arredi di mare, montagna e tropici ✅
- **come si riconosce un tema da lontano:** la sagoma in fondo alla strada (tetto di tegole tra i cipressi, fumaiolo rosso e pavese, torri a cono, paglia a due piani sotto il vulcano), poi i tetti (coppi, terrazze con cupole azzurre, ardesia con la neve, paglia) e il verde sul marciapiede
- definitivi (#145): Ferramenta Industriale ✅ di lamiera grecata grigia, col giallo da cantiere e le strisce di pericolo; insegna con ingranaggio e chiave inglese, dentro scaffalature pesanti e la parete degli attrezzi. Lampadine, vetri alti e chiarore sul marciapiede stanno sotto `Lamp`: la sera è l'unica accesa
- definitivi (#145): Via delle fumetterie ✅, tutta scoppi e nuvolette: l'eroe mascherato sull'arco, copertine giganti appese, il retino a puntini sull'asfalto, le edicole e il murale a vignette in fondo; tende a strisce e insegne a nuvoletta sui negozi
- definitivi (#145): Galleria coperta ✅, bordeaux e oro: portale con l'orologio e il rosone di vetri colorati, volta di vetro su archi d'oro, colonne, lampadari e marmo intarsiato; in fondo la piazza della Fiera ✅ col portico cieco sui muri
- definitivi (#144): veicoli di vendita pickup ✅, furgone ✅, camion ✅, Tir ✅, elicottero ✅, UFO ✅, Astronave ✅; drone ✅ e drone cargo ✅
- **come si legge la scala dei veicoli:** ognuno ha il suo colore e la sua sagoma. Il pickup è storto, celeste sbiadito e rattoppato; il furgone pulito, bianco e blu; il camion alto e arancione; il Tir rosso, cromato e lunghissimo; poi si vola, sempre più assurdi. Il carico sono scatoloni e confezioni interi, che compaiono uno alla volta: quanto è pieno si vede dal varco

**Il tuo negozio**
- definitivi (#142): facciata e locale `your_shop` ✅, novità dei livelli `home_neon_sign`, `home_luxury`, `home_boutique` ✅
- definitivi (#142): Scivolo ✅, Cartello APERTO/CHIUSO ✅, bancone con cassa e campanello ✅, targhetta ✅, espositori ✅, Scaffale sigillati ✅, piedistallo dell'asta ✅
- definitivi (#142): banco da lavoro con la cassetta del Deposito e il vassoio ✅, album su leggio ✅, Bacheca con puntine e scatola delle foto ✅, Lavagnetta dei traguardi ✅, Mensola dei trofei ✅, Rogito incorniciato ✅, modellini di villa, yacht, castello e isola ✅
- definitivi (#255): telo col cartellino sugli espositori non ancora sbloccati ✅
- definitivi (#252): tablet appeso ✅ col suo gancio ✅, che la sera resta vuoto
- Foglietto

**Retrobottega / magazzino** (a moduli, cresce fino al capannone)
- definitivi (#142): kit `backroom_kit` ✅ di pareti, travi, plafoniere, passaggio e baia di carico attorno al varco, pavimenti `floor_home`, `floor_store`, `floor_hall` ✅
- definitivi (#143): nastri ✅ (normale, veloce, express; dritti e in curva), baia di carico ✅, scrivania ✅ con lo sbustatore ✅ in piedi in mezzo, cassetta delle carte ✅, splitter ✅ e unione ✅, smistatore per rarità ✅ e programmabile ✅, Raccoglitore ✅, Duplicatore ✅, Nastro al veicolo ✅, Alimentatore vetrine ✅, Centralina di spedizione ✅, braccio meccanico ✅ (Mk1, Mk2, Mk3: uno, due, tre bracci), linea automatica ✅
- **come si leggono i macchinari:** uno zoccolo basso nel colore del pulsante del tablet (`MachineData.color`) e sopra una cosa sola, grande, che dice cosa fa (la stella, l'album aperto, il coperchio della fotocopiatrice, il braccio). Dove la merce **entra** c'è una bocca con la tendina di strisce verdi, dove **esce** uno scivolo d'acciaio col labbro arancione; la scrivania, che prende e dà da ogni lato, ha le strisce scure
- **i nastri** sono larghi 0,73 m, sponde comprese, per passare fra i montanti delle bocche (0,75 m): chi cambia una bocca o un nastro cambia anche l'altro
- **i tre nastri** non si distinguono solo dal colore: una, due o tre frecce e altrettanti bulloni sulla sponda, e l'express ha il filo luminoso
- definitivi (#142): stradina sul retro dove aspetta il veicolo ✅, fatta di palazzine, lampione e strisce: ha preso il posto del garage con la saracinesca e dell'eliporto

**Carte**
- 32 parti comuni delle creature + 5 accessori e 1 sfondo per ognuno degli 11 set della prima città (§7.2 dello SPEC)

## 9. Skill e asset esterni

Le skill sono in `.claude/skills/` (provenienza in `CREDITS-grafica-audio.md`). **Se una skill dice una cosa diversa da questa guida o da `blender/README.md`, valgono i nostri documenti**: stile, bevel, triangoli, materiali, nomi e scheletro sono quelli scritti qui.

| Lavoro | Skill |
|---|---|
| Decidere i passi di un modello, stile generale | `blender-director`, `cartoon-style` |
| Oggetti, mobili, macchinari | `prop-artist`, `object-modeling` |
| Negozi, strada, edifici | `environment-artist`, `object-modeling` |
| Personaggi | `character-artist` |
| Veicoli e droni | `vehicle-artist` |
| Versioni leggere (folla della Fiera) | `lod-pipeline` |
| Collisioni, export, controllo finale | `collision-proxy`, `godot-export`, `qa-review` |
| Musica, voci, effetti | `audio-design`, `godot-audio` |
| Misurare gli fps | `performance-optimization` |

Contrasti già noti: `object-modeling` vuole spigoli vivi e niente bevel, noi li smussiamo sempre (§1); i nomi `SM_`, `COL_`, `UCX_` non si usano, le collisioni hanno i suffissi di Godot (`-colonly`).

**Modelli scaricati:** solo riempitivi, da fonti che permettono l'uso commerciale, ricolorati con i nostri materiali e segnati nel [registro delle licenze](licenze.md). Come si importano: `blender/README.md`, "Modelli esterni".
