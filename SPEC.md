# SPEC — "Steal&Sleeve"

> Gioco incrementale 3D in prima persona: rubi (o compri) bustine di carte collezionabili inventate nei negozi della tua strada, le porti nel tuo negozio, le spacchetti nel retrobottega (che diventa un magazzino automatizzato), le vendi con un veicolo (dal pickup fino all'astronave) o ai clienti e reinvesti in potenziamenti, fino a una città intera di negozi da svaligiare.

- **Engine:** Godot 4.8 (Forward+), GDScript
- **Asset 3D:** Blender → export glTF (`.glb`) → Godot
- **Stile grafico:** cartoon 3D curato, forme morbide e smussate, materiali condivisi al posto delle texture, leggibilità prima di tutto (§1, guida di stile in `docs/art-style.md`)
- **Piattaforma:** PC (mouse + tastiera), 1280×720 base, scalabile. Niente controller nella prima versione (§10.1)
- **Lingue:** vedi §11
- **Stato attuale della cartella:** progetto Godot vuoto con una scena di esempio (`scenes/main.tscn`, cubo cliccabile). Verrà sostituita.

---

## 1. Concept e tono

Il giocatore ha un piccolo negozio all'inizio di una strada piena di negozi di carte collezionabili, e zero soldi. Il tono è leggero e comico: commessi impiccioni, carte dai nomi assurdi, un pickup scassato, clienti strambi. Nessuna violenza: se vieni scoperto ti cacciano e ti chiudono la porta in faccia, niente di più.

Le carte **non** si ispirano a nessun brand esistente: sono generate proceduralmente (nomi, creature, rarità, valori) — vedi §7.

**Stile grafico** (approvato sul prototipo di #90; le regole complete, con le immagini, sono nella **guida di stile** [`docs/art-style.md`](docs/art-style.md)):
- **Cartoon 3D curato:** forme morbide, ogni spigolo smussato, proporzioni un po' esagerate (le cose che si usano sono più grandi del vero), silhouette chiare. Leggibilità prima di tutto: da 5 m capisci cos'è un oggetto e dove guarda un commesso.
- **Materiali che si distinguono** (plastica, tessuto, legno, vernice, metallo, stagnola, vetro, carta), presi da una libreria condivisa; niente texture dipinte su mobili e personaggi (§13).
- **Personaggi a fagiolo** con testa grande, cappellino con visiera e nasone per leggere dove guardano. La **faccia è dipinta sulla pelle da uno shader**: occhi con pupille, palpebre, sopracciglia e bocca, con tre espressioni (tranquillo, sospettoso, arrabbiato) guidate dallo stato del commesso (§4.2). Niente visiere nere né occhi luminosi.
- **Ogni negozio ha il colore del suo livello** su divisa, insegna e parti verniciate, e si arricchisce salendo (dal legno chiaro della bottega al metallo e neon del Megastore).
- **Luce calda d'interno** con ombre morbide, occlusione ambientale, illuminazione indiretta, bagliore e tonemapping AgX; la qualità "Bassa" li spegne e la scena resta leggibile.

---

## 2. Core loop

```
┌──────────────────────── GIORNO (a tempo) ────────────────────────┐
│  Si pensa a una cosa: RUBARE (o comprare) bustine e box          │
│  Esci dal TUO NEGOZIO (inizio strada) → entri negli altri negozi │
│  Mano, aspiratore, granate; la Banda ruba con te                 │
│  Tasche piene → torni al tuo negozio → le svuoti nello SCIVOLO   │
│     (o le consegni al Corriere / ai Droni)                       │
│     → finiscono nel DEPOSITO del retrobottega                    │
│  Se ti scoprono 3 volte → cacciato, quel negozio è chiuso a te   │
│  Fine tempo: i negozi chiudono, torni a casa                     │
└──────────────────────────────────────────────────────────────────┘
                               ↓
┌──────────────────────── SERA (senza tempo) ──────────────────────┐
│  Tutto quello che NON è rubare si fa qui:                        │
│  Spacchetti (a mano al banco, o con dipendenti/macchinari)       │
│  Carichi il VEICOLO DI VENDITA → confermi → venduto all'ingrosso │
│  Rifornisci gli espositori per i clienti                         │
│  Compri macchinari alla FERRAMENTA (aperta la sera) e li piazzi  │
│  Compri potenziamenti, allarghi il retrobottega                  │
│  → giri il CARTELLO su APERTO: leggi il resoconto, lo strappi    │
│     e inizia la nuova giornata                                   │
└──────────────────────────────────────────────────────────────────┘

  IN AUTOMATICO (senza che tu faccia niente), una volta comprati:
  macchinari del retrobottega e vendita automatica del veicolo
  (giorno e sera) · clienti serviti dal tuo commesso (solo di giorno)
```

**Regola delle due fasi:**
- **Giorno = furti.** Durante il giorno nel tuo negozio puoi svuotare le tasche nello Scivolo, appena entri dalla porta, e **aprire bustine e box al banco da lavoro** (§6.2): serve solo a divertirsi, e l'orologio intanto scorre. Puoi anche prendere e posare il **mazzetto** al vassoio del banco, riempire gli **espositori** (§5.4) e caricare il **veicolo** e mandarlo a vendere (§5.2): tutto a mano, mentre l'orologio corre. Album, costruzione nel retrobottega, Ferramenta e ogni acquisto di potenziamenti sono disponibili **solo di sera**. Di giorno il tablet è appeso nel retrobottega e si può solo guardare (§9.0).
- **Sera = tutto il resto**, senza timer: finisci quando vuoi girando il **cartello** sulla vetrina del tuo negozio da CHIUSO ad APERTO (con conferma, "Apri il negozio e inizia la giornata?"). Confermato, si legge lo scontrino del resoconto (§5.5): quando lo strappi il tuo negozio apre come gli altri e parte l'orologio. A fine giornata, quando chiudono i negozi, il cartello torna su CHIUSO da solo. Di sera apre anche il casinò nascosto, per chi lo trova (§3.11).
- Le cose **automatiche** che hai comprato (macchinari, vendita automatica, clienti col tuo commesso) continuano a lavorare anche di giorno: non richiedono la tua presenza, quindi non ti distraggono dal rubare. All'inizio della partita non ce n'è nessuna e la sera fai tutto a mano.

Il loop è infinito: ogni giornata fa guadagnare di più, i potenziamenti sbloccano negozi più ricchi (ma più sorvegliati), più automazione nel retrobottega e clienti migliori. All'inizio è tutto manuale; con i potenziamenti il negozio inizia a guadagnare anche mentre sei fuori a rubare (la parte *idle* dell'incrementale).

### 2.1 Obiettivo finale: la Villa
**Lore:** sei partito senza un soldo e vuoi diventare ricchissimo grazie alle carte. Il sogno è la **villa sulla collina** in fondo alla strada.

- **Dove:** in fondo alla strada principale, su una collinetta, c'è la villa con un cartello **"IN VENDITA"**. Si vede già dal primo giorno, uscendo dal tuo negozio: è sempre lì a ricordarti l'obiettivo.
- **Il cancello** è chiuso, ai piedi della collinetta. Oltre il cancello un vialetto a curve di ~40 m sale alla villa: la prima volta si percorre nella scena del finale, poi resta aperto (§3.1).
- **Indicatore:** davanti al cancello c'è un grande **cartellone a termometro** che si riempie in base a quanti soldi hai rispetto al prezzo (es. "Hai il 12% del prezzo"). Lo stesso indicatore compare piccolo in cima al tablet (§9.0).
- **Prezzo:** **60.000.000 €** nella prima città (vedi i conti in §8.1: circa 17 ore di gioco). Nelle città successive vale il moltiplicatore dei costi del prestigio (§9.8).
- **Acquisto:** vai al cancello, parli con l'agente immobiliare, schermata di **conferma** ("Sei sicuro? Spenderai 60.000.000 €"). Comprarla è una scelta: puoi anche continuare ad accumulare prima di farlo. **Si compra solo di sera**, dopo l'eventuale asta illegale: di giorno l'agente c'è ma borbotta e indica il cartello "Torno stasera", perché l'acquisto salva subito e di giorno non si salva (§12.5).

#### Il finale
- **La festa (~45–60 s, Spazio tenuto premuto la salta, anche la prima volta):** dopo la conferma il cancello si apre e **sali a piedi il vialetto** in prima persona (~40 m, 15–20 s), con coriandoli e fuochi già in cielo. Ai lati, **cartonati dei personaggi incontrati** nella partita (il commesso Curioso, il controllore, il Riccone…) che applaudono con il loro borbottio (§10.3); il **termometro** del cancello trabocca e scoppia al 100%; davanti alla villa è parcheggiato **il tuo veicolo di vendita** di adesso. Entri, sbuchi in giardino e salti nella **piscina piena di carte**: lì il controllo si ferma e la camera si alza a guardare la villa con i fuochi.
- **La Polaroid** dell'obiettivo finale (§2.3) è il tuffo visto da fuori: tu a mezz'aria sopra la piscina, la villa e i fuochi dietro ("Giorno 98, è tutta mia"). Si sviluppa mentre sei via: la trovi appesa la mattina dopo.
- **Il rogito (le statistiche):** un foglio Cartoleria intestato "Atto di acquisto", stampato riga per riga come lo scontrino serale (§5.5), ~10 s, Spazio stampa tutto: giorni impiegati, **ore di gioco**, bustine rubate e comprate, volte in cui sei stato cacciato, carta più preziosa trovata, **giornata più ricca**, soldi guadagnati in totale. In fondo il timbro rosso **"VENDUTO"** e la tua firma a scarabocchio. Accanto, su un post-it, le soglie di giorni del bonus velocità con la tua fascia cerchiata e la Notorietà che prenderesti cambiando città (§9.8). Dalla 2ª città il rogito conta **quella città**, con una riga in fondo per tutta la partita ("In tutta la partita: 210 giorni, 34 ore, 41.000 bustine rubate").
- **I titoli di coda:** solo **la prima volta** (dopo la villa), ~60 s: nomi scritti a mano su strisce di nastro adesivo che scorrono sopra la piscina vista dall'alto, con **le tue Polaroid** che passano di lato e la musica della villa; Spazio tenuto premuto li accelera. Dalle città successive non partono da soli: c'è un tasto "Titoli di coda" sul rogito.
- **Il rogito si conserva:** finisce **incorniciato sulla Mensola dei trofei**, accanto al modellino della sua città; con il tasto di interazione va in primo piano e si rilegge. Viene con te nel cambio città, come il modellino.
- **Le altre città** hanno la stessa scena, con la stessa struttura e la stessa durata, adattata al tema (§3.1): **yacht**, si sale dalla passerella e ci si tuffa nella piscina sul ponte; **castello**, si passa il ponte levatoio e ci si tuffa in un mucchio di carte nella sala del tesoro; **isola**, si arriva dal pontile e ci si tuffa in una laguna di carte.
- **Dopo il finale** il giocatore sceglie con **due post-it** attaccati sotto il rogito (se esce prima, al rientro ritrova rogito e post-it, §12.5):
  - **Continua in questa città**: gioco libero, nessun limite. Ti svegli **la mattina dopo** nel tuo negozio, come un giorno normale. Il cartello sulla villa diventa **"VENDUTO"**, il termometro sparisce, il cancello resta aperto e vialetto e villa si visitano a piedi, senza nessun uso. Resta l'agente al cancello, di sera, per il cambio città;
  - **Cambia città**: il prestigio (§9.8); apre i quattro fogli del cambio città, senza altra conferma, perché il punto di non ritorno resta "Parti". **Si sblocca solo comprando l'obiettivo finale.** Chi ha scelto di continuare può cambiare città più tardi parlando di sera con l'agente immobiliare al cancello (§9.8).

**Un obiettivo diverso per ogni città** (ognuno lascia un **modellino 3D** sulla **Mensola dei trofei**, nel locale davanti del tuo negozio, dove la vedono anche i clienti; non è la Bacheca del banco da lavoro, §2.3):

| Città | Obiettivo finale | Tema della città (§3.1) |
|---|---|---|
| 1ª | Villa sulla collina | Città di provincia |
| 2ª | Yacht di lusso (ormeggiato al porto in fondo alla strada) | Città di mare |
| 3ª | Castello | Borgo di montagna |
| 4ª e successive | Isola privata (stesso prezzo della 3ª, come la difficoltà) | Città tropicale |

**I modellini della Mensola dei trofei** sono nello stile del resto del gioco, con i materiali condivisi (§13), su una basetta di legno con una **targhetta**: nome della città e giorno dell'acquisto. Quando la mensola è piena si aggiunge un ripiano. Dalla 4ª città le isole sono tutte uguali: le distingue solo la targhetta.

### 2.2 Il primo giorno: il Foglietto
**Regola:** il gioco dice **cosa** fare e con **quale tasto**, mai come farlo bene. Nessun suggerimento su commessi, richiami, specchi, acquisti, Album o Radar: il giocatore li scopre da solo, e i richiami valgono da subito.

**Inizio partita**
- Si comincia nel retrobottega, davanti alla **Bacheca** appesa sopra il banco da lavoro, con il **Foglietto** attaccato sopra. Una breve animazione te lo fa staccare e prendere in mano.
- È scritto a penna da te stesso ("Cose da fare per diventare ricco"). Con **J** lo abbassi e lo riprendi, e il tasto è scritto in cima al foglio: "Abbassa [J]" quando è alzato, "Riprendi [J]" nel bordo che resta in vista quando è abbassato. Mentre lo leggi puoi camminare e il gioco non va in pausa.
- Ci sono cinque cose, ognuna col suo tasto, che si cancellano con una riga di penna quando le fai:
  1. ruba una bustina;
  2. svuota le tasche nello Scivolo;
  3. apri le bustine al banco da lavoro;
  4. vendi le carte con il pickup;
  5. compra il primo potenziamento.
- Finite tutte e cinque (di solito la prima sera), il Foglietto torna appeso alla Bacheca e J non serve più. Se ne manca qualcuna, resta in mano anche nei giorni dopo.

**Aiuti nascosti, mai dichiarati**
- **Orologio del primo giorno:** fermo sull'ora di apertura finché non svuoti le tasche nello Scivolo per la prima volta, oppure fino alla prima cacciata. Poi parte la giornata intera di 4 minuti, e da lì scorre anche con il Foglietto in mano.
- **Segreta garantita:** il **primo giorno**, una delle prime bustine aperte al banco, di giorno o la sera, contiene sempre una Segreta (40 €, o di più se è una variante) nello slot raro. Una volta sola, ed entro la fine della prima sera: se torni a mani vuote, la perdi.
- **Il potenziamento più economico costa al massimo 40 €.** È la **Giacca con tasche interne** (35 €); la prima sera si possono permettere anche Scarpe da ginnastica o Mani veloci (§9.0). Senza la Segreta, aprendo 16 bustine si resta sotto i 50 € circa 6 volte su 10 (simulazione); con la Segreta quasi mai.

**Partite successive:** una partita nuova ripete tutto uguale, senza tasto "salta" perché niente blocca il giocatore. Dopo il **cambio città** non c'è niente di tutto questo: né Foglietto, né orologio fermo, né Segreta garantita.

### 2.3 Le Polaroid sulla Bacheca
Il gioco fotografa da solo i momenti importanti e appende le **Polaroid** alla **Bacheca** sopra il banco da lavoro. Sono solo ricordi: nessun vantaggio. Il giocatore non ha una macchina fotografica.

**I 15 momenti**, ognuno fotografato **solo la prima volta nella partita** (non di nuovo in ogni città), tranne l'ultimo:

| # | Momento |
|---|---|
| 1 | prima bustina rubata |
| 2 | prima Segreta (garantita il primo giorno, §2.2, se torni con delle bustine) |
| 3 | prima Leggendaria |
| 4 | prima Full art |
| 5 | prima Bustina d'oro |
| 6 | prima cacciata |
| 7 | prima fuga riuscita con la sirena che suona |
| 8 | prima Granata risucchiatutto |
| 9 | primo macchinario acceso |
| 10 | primo Sbustatore |
| 11 | primo Riccone |
| 12 | prima asta illegale |
| 13 | primo set completato |
| 14 | retrobottega all'ultimo livello |
| 15 | **ogni obiettivo finale** (villa, yacht, castello, isola): uno per città |

- **Gli errori di stampa non hanno una foto:** il gioco non li segnala (§7.2) e la foto li svelerebbe.
- **Due momenti insieme** (es. la prima Segreta è anche la prima Full art): una sola foto, quella del momento più raro; l'altro resta disponibile per la prossima occasione.
- **Carte trovate dai macchinari:** valgono anche se non ci sei. In posa c'è chi ha aperto la bustina: lo **Sbustatore con la carta in mano**, tutto fiero, o il macchinario che la regge. Le copie del Duplicatore non valgono.

**Cosa si vede:** una scena in posa **vista da fuori**, preparata per ogni momento, con il tuo personaggio e gli elementi veri della partita (la carta trovata, il negozio giusto). Es. la cacciata è ripresa dalla telecamera del negozio mentre ti trascinano fuori. Sul bordo bianco c'è una scritta a penna con il giorno: "Giorno 6, non volevano farmi uscire".

**Quando compare**
- **Momento di giorno:** nessun avviso mentre rubi; la trovi già appesa la sera.
- **Momento di sera:** clic, un lampo leggero, e la foto si appende e si sviluppa in pochi secondi. Non ferma niente.
- Nessuna riga nel resoconto serale e nessun elenco dei momenti mancanti: si scoprono per caso.

**Posti e scatola**
- Sulla Bacheca ci sono **12 posti**; il Foglietto ha il suo angolo e non ne occupa.
- Le foto nuove si appendono da sole nel primo posto libero. Se la Bacheca è piena finiscono nella **scatola** lì accanto: nessuna foto si perde.
- Con il tasto di interazione la Bacheca va in primo piano: si ingrandisce una foto, la si trascina in un altro posto, la si mette nella scatola o la si scambia con una della scatola. I posti possono restare vuoti.
- Nessuna esportazione sul PC: chi vuole fa uno screenshot.

**Cambio città:** Bacheca e scatola vengono con te. Alla città vecchia non si torna, quindi le foto sono il ricordo che ne resta.

**Salvataggio:** si salvano solo i dati (momento, giorno, città, carta o negozio, chi è in posa, posto), mai le immagini: le foto si ridisegnano al caricamento, come le carte. Se esci di giorno e la giornata ricomincia, spariscono anche le sue foto e quei momenti tornano disponibili (§12.5).

### 2.4 I traguardi e la Lavagnetta
Un **traguardo** è un riconoscimento scherzoso per aver fatto qualcosa di particolare. **Non dà nessun vantaggio** (niente soldi, Notorietà né oggetti).

**Quali sono: 32**, scritti a mano, uno per cosa, senza scalini né contatori:
- i **12 dei set** (§7.4): uno per ognuno degli 11 set della prima città e uno per averli tutti;
- **20 scherzosi:**

| # | Traguardo | Come si sblocca |
|---|---|---|
| 1 | **Cliente onesto** | comprare la prima bustina al bancone |
| 2 | **Ho cambiato vita** | comprare un obiettivo finale con almeno il **70%** dell'incasso della città venuto da merce comprata (§3.5) |
| 3 | **Mani di velluto** | una giornata con almeno 50 bustine rubate da te (mano, guanti, aspiratore, granata; la Banda non conta) e nessun richiamo |
| 4 | **Per un pelo** | farla franca durante la grazia di 0,4 s del commesso (§4.2) |
| 5 | **Faccia nota** | farsi cacciare 25 volte |
| 6 | **Tutto d'oro** | trovare una Bustina d'oro |
| 7 | **Ma è sbagliata!** | trovare un errore di stampa |
| 8 | **Pulizie di primavera** | svuotare un intero scaffale con l'aspiratore in un colpo solo |
| 9 | **Sette secondi** | uscire in tempo dopo una granata sentita (§3.8) |
| 10 | **Chiuso per granata** | far chiudere un negozio fino a domani |
| 11 | **Mercato nero** | vendere all'asta illegale (§5.4) |
| 12 | **Pesce grosso** | vendere al Riccone |
| 13 | **Virale** | vendere all'Influencer |
| 14 | **Ingorgo** | il negozio pieno ferma la linea |
| 15 | **Fabbrica di doppioni** | vendere in un solo giorno 50 copie del Duplicatore della stessa carta (§6.8) |
| 16 | **Ego smisurato** | la tua Statua diventa un monumento (§9.8) |
| 17 | **Lupo solitario** | arrivare alla villa senza la Banda |
| 18 | **Fulmine** | comprare un obiettivo finale qualsiasi nella fascia +40% del bonus velocità (§9.8) |
| 19 | **Turista** | visitare tutte e due le traverse il giorno in cui aprono (§3.1) |
| 20 | **Insonne** | giocare 100 giorni nella stessa partita |

- **Una volta sola per partita:** un traguardo sbloccato resta per sempre e non torna disponibile dopo il cambio città. Una partita nuova riparte da zero (§12.5). Niente traguardi di piattaforma (Steam).
- **Si possono sovrapporre alle Polaroid:** un momento può dare sia una Polaroid (§2.3) sia un traguardo.
- **Quando si sbloccano quelli che possono essere ambigui:**
  - "Mani di velluto" si giudica **a fine giornata**, perché un richiamo può arrivare dopo la cinquantesima bustina. Un box vale 12 bustine, contate quando è nel Deposito.
  - "Ma è sbagliata!" si sblocca quando l'errata **entra nell'Album** (a mano o col Raccoglitore): prima il gioco non segnala gli errori di stampa (§7.2) e il post-it li svelerebbe.
  - "Per un pelo" vuole che molli il tasto: se il commesso ti perde di vista mentre rubi ancora non conta, e nemmeno se intanto ti becca un altro.
  - "Pulizie di primavera": tutte le bustine di uno scaffale senza mai spegnere l'Aspiratore.
  - "Ingorgo": un Alimentatore espositori con una carta da mettere e gli espositori pieni, o una bustina e lo Scaffale sigillati pieno.
  - "Turista": tutte e due le traverse della stessa città.
- **Nei salvataggi di prima** i traguardi che si leggono dalla partita (set completati, cacciate, acquisti, giorni, Statua, Rogiti) sono già sbloccati, senza post-it: un set non si completa due volte.

**La Lavagnetta dei traguardi.** Una lavagnetta da bar in ardesia, scritta a gessetto, appesa nel **locale davanti** del tuo negozio accanto alla **Mensola dei trofei** (§2.1). È un'eccezione voluta alla Cartoleria (§10), ma resta un oggetto disegnato a mano.
- **Da vicino:** con il tasto di interazione la telecamera si avvicina e la lavagnetta riempie lo schermo. Si scorre con la rotella o W/S e si esce con E o Esc. In cima c'è il conteggio ("7 / 32").
- **Ogni riga** ha il nome a gessetto, sotto una frase buffa più piccola e una spunta a cerchio. Ci sono tutti i 32, anche quelli dei set: il timbro "COMPLETO" nell'Album resta, ma l'elenco completo sta solo qui.
- **Quelli da sbloccare** sono una riga di **"???"** sbiadita, senza nome né indizio: si sa quanti ne mancano, ma non quali (così "Cliente onesto" non rivela che si può comprare, §3.5).
- **Quando ne sblocchi uno**, ovunque tu sia, un post-it si appiccica storto in alto a sinistra, sotto l'orologio ("Traguardo: Cliente onesto"), con il suono del timbro e se ne va da solo, senza fermare il gioco. La riga nuova sulla lavagnetta ha un **gessetto colorato** finché non la guardi da vicino, e i raggi attorno alla spunta; aprendola si parte dalla prima nuova.
- **Da lontano** si leggono il conteggio e gli ultimi 5 sbloccati. Se alla chiusura dei negozi la stai guardando, si mette via da sola: comincia la sera.
- **Cambio città:** la Lavagnetta viene con te, come la Mensola dei trofei.

---

## 3. Fase GIORNO — la strada

### 3.1 Layout
- Una **strada centrale** con negozi ai due lati.
- **A inizio strada c'è il tuo negozio** (lotto 0): davanti il locale (bancone, espositori per i clienti — §5.4), dietro il retrobottega/magazzino (§6). Il veicolo di vendita aspetta dietro, su una stradina sul retro, non sulla via dei negozi.
- **In fondo alla strada principale c'è la Villa in vendita**, l'obiettivo finale (§2.1), su una collinetta alta ~8 m che si vede sopra i tetti già dalla tua porta.
- **All'inizio della strada**, accanto al tuo negozio, c'è una **piazzetta** di circa 30 × 28 m, chiusa dalle case e aperta solo sulla strada: da quella parte la città finisce lì. In mezzo sta il monumento della Statua (§9.8).
- Di fronte al tuo negozio, a ~15 m di strada da attraversare, c'è la **Ferramenta Industriale**, il negozio dove si comprano macchinari e nastri per il retrobottega (§6.3). Lì non si ruba: è un fornitore onesto e sorvegliatissimo. È aperta **solo la sera**, quando gli altri negozi sono chiusi: è l'unica con le luci accese.
- All'inizio ci sono **2 negozi** da svaligiare. Ogni potenziamento "Nuovo negozio" occupa il **lotto libero più vicino** a te; la prima strada tiene 8 negozi oltre al tuo. Con le espansioni ai retrobottega 5 e 6 si apre da sola, gratis, una **nuova via**, fino a formare una piccola città (§9.4).
- La città è chiusa da edifici e dalla collina, senza muri invisibili a vista. Dove il giocatore non deve andare ma si vede aperto, come il prato della villa, il limite si legge: cordoli, siepi, muretti. Lì sopra stanno muri invisibili che fermano solo lui (strato 4).
- Visuale: **prima persona** (serve per "mirare" la bustina e per lo stealth).

**Lotti.** La strada principale è dritta, con **8 lotti**, 4 per lato in alternanza. Ogni lotto è largo **20 m** e profondo ~40 m, a 2 m da quello accanto. **La strada è piena di palazzine attaccate l'una all'altra dal primo giorno**: riempiono i lotti senza negozio, i 2 m tra un lotto e l'altro, i lati e i piani sopra dei negozi, gli spazi accanto al tuo negozio, alla Ferramenta e al cancello. Non c'è nessun varco da cui vedere oltre, e non ci si passa attraverso. Hanno 2 o 3 piani, con qualche palazzo di 4 o 5 (mai nella Galleria né accanto al cancello, dove si guarda la villa), e colori e tetti del tema della città; quando arriva un negozio nuovo prende il posto della palazzina del suo lotto.
- **Il negozio è lo stesso spazio dentro e fuori**: si entra dalla porta senza caricamenti, e da fuori si vede grande com'è dentro.
- **Cresce soprattutto in profondità**, verso il retro che dalla strada non si vede (superfici in §3.7). Un negozio piccolo sta al centro del lotto, con ai lati palazzine strette che salendo di livello gli lasciano il posto, finché il Megastore occupa tutto il lotto. Sopra ogni negozio ci sono i piani di una palazzina (uno solo sopra il Megastore, che è già alto due).

**Le nuove vie** sono due **traverse** che incrociano la strada principale; ognuna ha **6 lotti**, 3 per lato, uguali a quelli della strada principale.

**Com'è fatta una traversa.** Parte da un lato solo della strada principale: la Via delle fumetterie a nord, la Galleria a sud (sui due lati i loro lotti, profondi 40 m, finirebbero l'uno sull'altro). L'**incrocio** è largo **10 m**, quasi quanto la strada principale (15 m) e quanto la via: un **passaggio** della stessa larghezza, tra i lotti della strada principale, porta dritto ai suoi lotti, che cominciano dietro gli edifici: 3 file di lotti a destra e a sinistra, ogni 22 m. Anche le traverse sono piene di palazzine: nei lotti senza negozio, lungo il passaggio e attorno all'ingresso della piazza. Finché la via è chiusa una **grata** sbarra l'incrocio, e tra le sbarre si vede già tutta la via, ancora senza negozi.

| Via | Si apre con | Dove | Tema (solo estetico) |
|---|---|---|---|
| **Via delle fumetterie** | retrobottega 5 | a metà della strada principale | fumetterie ed edicole, facciate piccole e colorate |
| **Galleria** | retrobottega 6 | vicino alla collina della villa | un passaggio coperto da centro commerciale; in fondo la **piazza della Fiera** |

- Prima di aprirsi, l'imbocco di ogni traversa è chiuso da una **grata** col lucchetto e il cartello **"Lavori in corso"**: non si scavalca, ma si vede la via che poi si aprirà. Il nome della via non c'è ancora: l'insegna sopra l'imbocco arriva quando si apre.
- **Come si apre:** la mattina dopo l'espansione la grata non c'è più; al suo posto c'è un **nastro da inaugurazione con palloncini** che si spezza quando ci passi la prima volta (vale per il traguardo Turista solo se è il giorno stesso, §2.4). Nessun avviso, niente nel tablet né nel resoconto, nessuna Polaroid.
- Il tema cambia solo facciate, insegne e arredo urbano: i negozi hanno le stesse regole, livelli e set di quelli della strada principale. Nelle nuove vie "Nuovo negozio" occupa il lotto libero più vicino all'incrocio.
- **Niente Scivolo nelle nuove vie:** quando si aprono hai già Corriere e droni (retrobottega 3 e 4), che ti svuotano le tasche fuori da ogni negozio (§9.5.1).

**La piazza della Fiera**, in fondo alla Galleria, si apre con la Galleria. Il giorno della Fiera ci sta un grande tendone (40×30 m, §3.7); gli altri giorni non ci si entra: in fondo alla Galleria una transenna chiude il passaggio, col manifesto "Prossima Fiera: domenica". Il potenziamento "Negozio speciale: Fiera" (§9.4) è ciò che ci monta il tendone.

**Sulla minimappa**, entrando in una traversa il foglietto cambia pagina e mostra quella via, coi suoi lotti e la piazza; finché è chiusa, sulla strada principale c'è una croce rossa sull'imbocco.

**Le città dopo la prima.** Ogni città ha la **stessa pianta** della prima: strada dritta da 8 lotti, Ferramenta di fronte, le due traverse con gli stessi nomi (Via delle fumetterie, Galleria, piazza della Fiera) e l'obiettivo finale in fondo, alle stesse distanze (così le durate di §9.8 restano valide). Cambia solo il **tema della città**, uno per obiettivo finale, che riguarda **solo l'esterno**: facciate, insegne, arredo urbano, cielo e luce, rumori di fondo e il brano della strada di giorno (§10.3). Interni dei negozi, Tuo negozio, retrobottega e Ferramenta sono uguali in ogni città.

| Tema | Città | Aspetto | In fondo alla strada (il **cancello**) |
|---|---|---|---|
| **Città di provincia** | 1ª | com'è descritta sopra | cancello ai piedi della collinetta con la villa |
| **Città di mare** | 2ª | lungomare, gabbiani; il fondo strada scende al porto | passerella chiusa sul molo, lo yacht ormeggiato si vede dalla tua porta |
| **Borgo di montagna** | 3ª | pietra e tetti spioventi; al posto della collinetta una rocca | ponte levatoio alzato ai piedi della rocca col castello |
| **Città tropicale** | 4ª e successive | palme e colori accesi; la strada finisce sul mare | pontile con un motoscafo legato, l'isola all'orizzonte |

- Il **cancello** è sempre a ~122 m dalla tua porta, con l'**agente immobiliare** e il **cartellone a termometro**: si compra lì di persona, di sera, e chi ha continuato a giocare cambia città lì di sera (§9.8). Oltre il cancello si va la prima volta nella scena del finale; dopo resta aperto e l'obiettivo si visita a piedi (§2.1).
- **Il nome della città** è inventato con sillabe, come i nomi delle carte, e uguale in tutte le lingue (niente da tradurre). Quello della prima città è fisso, gli altri vengono dal seed della partita.
- I set non dipendono dal tema (§7.1).

**Distanze dalla tua porta** (in linea con le stime del simulatore, §8.1, che quindi non va rilanciato):

| Dove | Distanza |
|---|---|
| Ferramenta | ~15 m |
| Negozi della strada principale | 25, 47, 77, 99 m |
| Via delle fumetterie (incrocio a ~62 m) | 93–135 m in linea d'aria |
| Galleria (incrocio a ~114 m) | 124–157 m in linea d'aria; la Fiera ~169 m |
| Cancello della villa | ~122 m, ai piedi della collina |

### 3.2 Timer della giornata
- Il primo giorno l'orologio parte solo al primo Scivolo o alla prima cacciata (§2.2).
- Durata base: **4 minuti reali**; con "Sveglia presto" (12 livelli da +30 s) arriva a **10 minuti**.
- Perché cresce: all'inizio ci sono 2 negozi e bastano pochi giri; a fine partita servono ~8–10 minuti per usare tutte le cariche di granata e l'aspiratore in 20 negozi (vedi §8.1).
- Timer in HUD: il tempo reale che manca alla chiusura, in minuti e secondi, che scende (es. da 4:00 a 0:00), con il giorno della settimana e il numero del giorno ("Lun · Giorno 6").
- **Giorni della settimana:** la partita (e ogni nuova città) parte di **lunedì**. La **Fiera** apre la **domenica** (§7.1), i **Saldi del giovedì** valgono il giovedì (§9.3).
- A **−60 s** suona la campanella dei negozi: "Si chiude tra un minuto!".
- A tempo scaduto i negozi chiudono e hai **30 s** per rientrare nel tuo negozio. Ciò che hai ancora in tasca se non rientri in tempo **va perso** (incentivo a non fare l'ingordo all'ultimo secondo).

### 3.3 Inventario del giocatore
| Contenitore | Cosa contiene | Base | Note |
|---|---|---|---|
| **Tasche** | bustine rubate o comprate | 4 slot | potenziabile (giacca, cappotto, borsone) |
| **Mani** | 1 oggetto "fisico" trasportato (bustina da comprare, box, chiave) | 1 | carrello da potenziamento |

**A schermo** le tasche sono un solo sacchetto di carta, con 4 posti come con 20: vuoto, o con la bustina che spunta, e accanto quante bustine e carte rubate ci sono su quante ce ne stanno ("3/10"). Quando ne entra una la si vede scendere nel sacchetto; con lo scuotimento spento (§10.2) cambia solo il numero. Sacco dell'Aspiratore, Carrello, Borsone e corrieri sono scritti a fianco.

### 3.4 Svuotare le tasche: lo Scivolo
- Quando le tasche sono piene l'HUD lo segnala: devi **tornare al tuo negozio**.
- Appena entri c'è lo **Scivolo** (un tubo/cestone vicino alla porta): interazione "[E] Svuota tasche" → le bustine scivolano nel **Deposito** del retrobottega. Anche i box si buttano nello scivolo.
- È un viaggio avanti e indietro: i potenziamenti (tasche più grandi, scarpe, e soprattutto **Corriere e Droni**, §9.5.1) servono a ridurlo.

### 3.5 Due modi di ottenere la merce
**Il gioco è rubare.** Comprare è un'alternativa secondaria, quasi uno scherzo: il gioco non la spiega mai e chi la scopre sblocca un **traguardo** ("Cliente onesto", §2.4). Deve però essere **possibile giocare comprando**, sapendo che la partita diventa molto più difficile e dura circa il doppio (villa verso il giorno 180–270, ~32 ore, §8.1).

**Il segno "comprata":** ogni bustina e ogni box pagati al bancone (a mano, col Carrello o con Tutto lo scaffale) portano un segno invisibile, che passa alle carte che ne escono e alle loro copie del Duplicatore. Serve solo a contare quanto dell'incasso viene da merce comprata, per il traguardo "Ho cambiato vita" (§2.4); i prezzi non cambiano. All'inizio hai 0 €, quindi le prime bustine si rubano per forza.

**Quanto rende comprare:** a prezzo pieno è una **scommessa che di solito va male**. Una bustina da 4 € rende in media ~4 €, cioè quanto costa. Un box da 40 € rende in media ~48 €, ma quello tipico (mediana) solo ~25 €, e **2 box su 3 sono in perdita**: la media la fanno i pochi box con una Segreta o una Leggendaria. Si guadagna solo sui grandi numeri (dopo 50 box si è ancora in perdita 1 volta su 4), e all'inizio si porta un solo oggetto per volta. Dal retrobottega 2 lo rendono praticabile questi potenziamenti:
- **Parlantina**, 3 livelli da −10%: in media, al −20% si guadagna circa +24% sulle bustine e +49% sui box, al −30% circa +42% e +70%;
- **Carrello della spesa**, 10 oggetti per viaggio al bancone. Senza, un compratore guadagna circa dieci volte meno di chi ruba; con il carrello circa 2–3 volte meno (stima);
- **Tutto lo scaffale** (10.000 €, dal retrobottega 4): al bancone scegli quante bustine e box comprare tra quelli esposti, anche tutti, e paghi in un colpo solo; il commesso li fa arrivare allo Scivolo. Serve perché prendere le bustine una per una ha un limite: senza, chi compra si ferma al retrobottega 5 e incassa ~20 volte meno di un ladro.
  - **Si sceglie quante, non quali:** la schermata ha un cursore per ogni set esposto (Vecchie edizioni comprese) e uno per i box; il commesso prende le bustine che vuole. Chi compra all'ingrosso ottiene quindi la resa media del set (~+42% con la Parlantina al −30%): sicura, ma senza colpi di fortuna scelti.
  - **Niente Radar nella schermata:** il Radar aiuta solo sulle bustine che prendi in mano. Il giro tipico di chi compra è riempire prima il Carrello con le bustine migliori segnalate dal Radar (rende di più, ma 10 per viaggio) e poi, se conviene, prendere il resto con Tutto lo scaffale (veloce, ma solo la media).
  - **Prezzo:** vale lo sconto della Parlantina; i cursori si fermano a quanto puoi pagare e il totale scontato si vede prima di confermare. Niente debiti.
  - **Consegna:** la merce entra subito nel Deposito, come col Corriere, senza attese e senza tornare al tuo negozio; il resoconto serale riporta quanto hai speso.
  - **Scorte:** ciò che compri esce dalla scorta del negozio come ciò che rubi; lo scaffale svuotato si riempie solo la mattina dopo (§3.7), quindi non si compra tutto e poi si ruba ancora lì lo stesso giorno.

Radar e clienti (+30%) aiutano ancora.

#### A) COMPRARE (sicuro, costa)
1. Afferri la bustina dallo scaffale con **F** (la tieni in mano, visibile). Il tasto **non compare a schermo**: mirando una bustina si legge solo "[E] Ruba".
2. La porti al **bancone**.
3. Parli col commesso → schermata di pagamento → paghi.
4. La bustina va in tasca come "pagata" e puoi uscire senza problemi.

- Comprare **non** genera sospetto.
- Uscire dal negozio con un oggetto **in mano non pagato** davanti a un commesso = flagrante. Per le bustine conta il momento in cui passi la porta, senza attimo di grazia: se un commesso o un controllore ti ha nel cono diretto, tutte quelle non pagate (in mano o nel Carrello) tornano sullo scaffale. Se nessuno ti vede restano in mano.

#### B) RUBARE (gratis, rischioso)
1. Miri una bustina sullo scaffale → l'HUD mostra **"[E] Ruba"**.
2. Tieni premuto: barra di furto (base **0,8 s**, riducibile con "Mani veloci").
3. Completata la barra, la bustina finisce in tasca.

L'esito dipende da chi ti vede **durante** la barra di furto (vedi §4).

Ai tavoli dei negozi si può anche sfilare una bustina, dalla tasca o dal tavolo, a chi gioca a carte, e a volte rubargli una carta rara (§3.7).

### 3.6 Box (merce di valore)
- Un **box** contiene **12 bustine** dello stesso set, più una "carta promo" garantita (una Non comune del set, sempre olografica). È un **bonus**, non una tappa obbligata: chi ne ruba circa uno al giorno arriva al retrobottega 3 un paio di giorni prima di chi li ignora, e con l'aspiratore contano sempre meno.
- I box sono in una **vetrinetta chiusa a chiave** (o dietro al bancone nei negozi potenziati).
- La **chiave** è nascosta nel negozio, in uno tra 3–5 punti scelti a caso ogni giornata (cassetto, retrobottega, sotto il registratore, giacca del commesso appesa, vaso…). Prenderla è a sua volta un furto (stessa meccanica, ma 2,5 volte più lenta) e la chiave si tiene in mano fino alla vetrinetta, che poi resta aperta fino a sera. I punti di ogni livello sono in `ShopData.key_spots`.
- Il box **non entra in tasca**: lo porti in mano, ingombrante (velocità −40%). Se un commesso ti vede col box in mano non pagato → flagrante, e il box torna nella vetrinetta. Con F, nel suo negozio, lo rimetti a posto.
- Nello Scivolo resta un box: nel Deposito si apre al banco quando sono finite le bustine sfuse, o lo aprono i macchinari quando ne vogliono una e non ce ne sono più; sigillato si carica sul veicolo.
- Il potenziamento "Borsone" permette di nascondere 1 box.
- Il box si può anche **comprare**: lo porti al bancone dopo aver aperto la vetrinetta, oppure lo chiedi al commesso (prezzo pieno), che apre lui: è il modo sicuro, perché portarlo al bancone non pagato è comunque flagrante se ti vede.

### 3.7 Scorte dei negozi
Ogni negozio ha una **scorta finita** di bustine e box, che si **rifornisce ogni mattina**. Potenziare un negozio lo rende più grande, con più scaffali, più merce e set più costosi (§7.1):

| Livello negozio | Superficie (facciata × profondità, §3.1) | Bustine sugli scaffali | Box | Scorta totale (in bustine) |
|---|---|---|---|---|
| 1 | 8×8 m (64 m²) | 40 | 0 | 40 |
| 2 | 10×10 m (100 m²) | 80 | 1 | 92 |
| 3 | 12×14 m (168 m²) | 150 | 2 | 174 |
| 4 | 14×18 m (252 m²) | 400 | 5 | 460 |
| 5 | 18×24 m (432 m²) | 800 | 10 | 920 |
| 6 — Megastore | 20×38 m (760 m²) | 1.600 | 20 | 1.840 |
| Fiera (1 giorno a settimana) | 40×30 m (1.200 m²) | 2.500 | 40 | 2.980 |

Dal livello 2, il **20% delle bustine sugli scaffali** è di un set più vecchio, sullo scaffale **"Vecchie edizioni"** (§7.1). I box sono sempre del set nuovo.

**Scaffali:** ce n'è uno piccolo (1,2 m, 8 bustine) e uno lungo (4 m, 24 bustine). Ogni fila affiancata è fatta di scaffali lunghi, coi piccoli ai capi per i posti che avanzano. Gli scaffali riempiono prima i muri, poi il centro a isole. Le bustine stanno sul ripiano appoggiate allo schienale, un po' inclinate.

**Tavoli dei giocatori:** in ogni negozio ci sono tavoli con quattro persone sedute che si sfidano a carte: uno ai livelli 1 e 2, due dal livello 3 in su. Stanno dove gli scaffali lasciano posto: al centro fino al livello 3, tra le file di isole al 4, accanto all'ingresso al 5, ai lati delle scale al Megastore (`ShopData.table_spots`). Alla Fiera non ci sono.
- Sono due duelli affiancati, uno contro uno. Davanti a ogni giocatore c'è il suo tappetino: **un mostro in campo**, il mazzo a destra, gli scarti, una carta coperta e il dado dei punti vita. A turno un mostro avanza e attacca l'altro.
- Non badano a te, ma coprono la vista a chi sorveglia: dietro di loro ci si nasconde.
- Ognuna ha una **bustina** del set nuovo del negozio, **nella tasca dietro** o, circa una volta su tre, **sul tavolo** accanto a sé: cambia ogni mattina. Tieni premuto **"[E] Sfila la bustina dalla tasca"** (o "Ruba la bustina dal tavolo"): dura il doppio di un furto dallo scaffale e i Guanti calamita non ci arrivano da lontano. Per chi sorveglia è un furto come gli altri (§4); se ti beccano la bustina resta al giocatore.
- Queste bustine **non sono della scorta** della tabella: sono 4 per tavolo e tornano ogni mattina.
- **Carta rara sul tavolo:** una mattina su quattro, a ogni tavolo, uno dei mostri è una carta del set nuovo Rara (50%), Ultra rara (40%) o Segreta (10%), con una cornice dorata. Tieni premuto **"[E] Ruba la carta dal tavolo"**: stesse regole della bustina. Prende un posto in tasca e dallo Scivolo va nel **vassoio** del banco, perché è già fuori dalla bustina. Se non rientri in tempo la perdi.

Le scorte sono il "tetto" di quanto si può rubare in una giornata: a fine partita (20 negozi, quasi tutti di livello 5–6) la città contiene fino a circa **24.000 bustine al giorno** (~18.000 per un giocatore tipico). Gli strumenti qui sotto servono a portarsene via il più possibile.

### 3.8 Furti massicci
Rubando una bustina alla volta si arriva a qualche decina di bustine al giorno. Per arrivare alle migliaia ci sono tre strumenti. Si sbloccano in quest'ordine: **aspiratore** (livello 3 del retrobottega), **Banda** (livello 3, con 2 ladri), **granata** (livello 4); vedi §9.0.

#### A) Aspiratore (gadget)
- Un aspirapolvere modificato, portato a spalla. Tieni premuto il tasto destro: aspira le bustine (e più avanti i box) davanti a te, in un **cono** di 60° fino al suo **raggio d'azione**.
- **Come si muovono le bustine:** si staccano una dopo l'altra a ritmo costante e vanno dritte verso la bocca ondeggiando appena, **senza ruotare**.
- **Quando funziona:** solo dentro un negozio aperto per te e a mani libere, come il furto a mano. Scaffali, muri e persone fermano l'aria. Il motore acceso conta come un furto anche se nel cono non c'è niente o il sacco è pieno.
- **I box** (Bocchettone largo) si aspirano solo dalle vetrinette già aperte e stanno solo nel sacco, non nelle tasche: lì non sono "in mano", quindi non rallentano e nessuno te li toglie.
- **La capienza dell'aspiratore si somma alle tasche**, che si riempiono per prime: quando è pieno devi svuotarlo nello Scivolo o darlo a Corriere/Droni, come le tasche.
- **È rumoroso:** mentre aspiri, il sospetto degli osservatori che ti hanno in periferia sale **3 volte più in fretta**. Se un commesso o un controllore ti vede direttamente mentre aspiri è un flagrante: prendi 1 richiamo (§4.3), ma le bustine già aspirate restano tue.
- Il motore ha un suono basso, sotto l'allarme delle telecamere (§4.4), che deve restare sempre udibile; si abbassa ancora quando qualcuno ti sta beccando.

| Potenziamento | Livelli | Costo indicativo |
|---|---|---|
| **Aspiratore** (sblocco: raggio 1,5 m, 2 bustine/s, capienza +10) | — | 600 € |
| **Raggio d'azione** | 1,5 → 2,5 → 4 → 6 → 9 m | 2.500 € → 30.000 € → 150.000 € → 800.000 € |
| **Potenza** (velocità di aspirazione) | 2 → 4 → 8 → 15 bustine/s | 3.000 € → 60.000 € → 400.000 € |
| **Sacco più grande** (capienza, si somma alle tasche) | +10 → +25 → +60 → +150 → +400 | 1.200 € → 25.000 € → 120.000 € → 700.000 € |
| **Silenziatore** (livelli) | il sospetto sale ×3 → ×2 → ×1,5 | 25.000 € → 200.000 € |
| **Bocchettone largo** | aspira anche i box (un box = 5 posti nel sacco) | 50.000 € |

**Formula** (quante bustine porti via con l'aspiratore in una giornata):

```
bustine per giro   = tasche + capienza del sacco
durata di un giro  = (bustine per giro ÷ velocità) + tempo per svuotare (Scivolo o droni) + spostamenti
bustine al giorno  = min( minuti dedicati ÷ durata di un giro × bustine per giro ,  scorta rimasta nei negozi )
```

Esempio di fine partita: sacco +400 con tasche 20 (420 bustine), 15 bustine/s → 28 s per riempirlo, più ~15 s tra uscire, consegnare ai droni e rientrare: **~570 bustine al minuto** finché ci sono bustine sugli scaffali.

#### B) Granata risucchiatutto (gadget)
- La lanci stando dentro un negozio, e deve cadere lì: tenendo premuto G si vedono l'arco di lancio e il cerchio del vortice, mollando parte, con Q si rinuncia. Dopo 1,5 s si apre un **vortice** per 3 s: tutte le bustine e i box liberi nel **raggio** volano dentro e vengono teletrasportati direttamente nello **Scivolo** del tuo negozio (stessa tecnologia strana dell'UFO). Non passano dalle tasche.
- **L'aspetto del vortice cambia con il raggio**, così ogni potenziamento si vede:

  | Raggio | Vortice | Cosa si vede |
  |---|---|---|
  | 3 e 5 m | **Tromba d'aria** | le bustine girano in aria attorno a un imbuto di vento |
  | 8 e 12 m | **Sciacquone** | un gorgo sul pavimento le trascina a spirale verso il centro |
  | 18 m | **Buco nero** | una sfera nera con un anello di luce inghiotte tutto il negozio |

- Volano via anche cartacce e cappelli dei controllori, che restano senza fino a domattina.
- I box chiusi in vetrinetta li risucchia solo il potenziamento **Risucchio potenziato** (rompe il vetro).
- **Il rumore decide cosa succede dopo.** All'inizio la sente tutto il negozio; la **Granata silenziosa** accorcia la distanza a cui la sentono commessi e controllori:

  | Granata silenziosa | Chi la sente |
  |---|---|
  | nessuna | tutto il negozio |
  | livello 1 | chi è entro 12 m |
  | livello 2 | chi è entro 8 m |
  | livello 3 | chi è entro 4 m |
  | livello 4 | nessuno |

  Chi ti vede lanciarla (cono diretto) se ne accorge comunque, anche al livello 4. Se quando si apre sei già fuori, la sirena non parte.
- **Se qualcuno la sente:** suona la **sirena**. Chi ha sentito resta di sasso per 1 s, poi ti insegue a ~7,5 m/s, e in **7 s** scende la saracinesca.
  - **Se scappi in tempo** il negozio non chiude: la sirena finisce, la saracinesca risale e puoi rientrare subito.
  - **Se ti prendono**, o la saracinesca si chiude con te dentro, finisci fuori e il negozio resta chiuso per te fino a domani, come dopo una cacciata. La scena è quella lampo (§4.2); non prendi richiami e non conta come cacciata della giornata.
  - In entrambi i casi ti tieni le bustine in tasca e nel sacco, e quello che la granata ha mandato nello Scivolo. Se non riesci a scappare, il box rubato che hai in mano torna sullo scaffale.
- **Se nessuno la sente:** niente sirena, il negozio resta aperto e puoi continuare a rubare. I commessi trovano gli scaffali vuoti e restano a bocca aperta.
- Mentre miri, lo schermo dice quante bustine prenderai e in quanti ti sentiranno. Conta solo chi **sente**: che qualcuno ti stia guardando devi accorgertene tu, come sempre (§4.1).
- Ogni negozio si può granatare una volta al giorno.
- Le **cariche** si ricaricano ogni mattina.

**Formula del bottino di una granata:**

`bustine risucchiate = scorta rimasta nel negozio × min(1, π × raggio² ÷ superficie del negozio)`

(cioè la parte di negozio coperta dal vortice, al massimo tutto). Spariscono le bustine più vicine al vortice, fino a quel numero. Un box vale 12 bustine e si prende solo intero: il resto si prende in bustine sfuse. Al Megastore il vortice passa da un piano all'altro, quindi conta la superficie della pianta.

| Potenziamento | Livelli | Costo indicativo |
|---|---|---|
| **Granata risucchiatutto** (sblocco, 1 carica, raggio 3 m) | — | 12.000 € |
| **Raggio** | 3 → 5 → 8 → 12 → 18 m | 40.000 € → 150.000 € → 600.000 € → 2,5 M € |
| **Cariche al giorno** | 1 → 2 → 3 → 5 → 8 → 12 | 30.000 € → 120.000 € → 500.000 € → 2 M € → 6 M € |
| **Risucchio potenziato** | una tantum | 250.000 € |
| **Granata silenziosa** | si sente ovunque → 12 m → 8 m → 4 m → mai | 30.000 € → 100.000 € → 250.000 € → 1 M € |

Esempi: raggio 3 m in un negozio di livello 3 → 174 × (28 ÷ 168) ≈ **29 bustine**. Raggio 12 m in un negozio di livello 5 → lo svuota tutto: **920 bustine**. Raggio 18 m in un Megastore → lo svuota tutto: **1.840 bustine**.

#### C) La Banda (furti automatici)
- Assumi dei **ladri** (una tantum, senza stipendio come gli sbustatori), fino a 20.
- Durante la giornata ogni ladro va da solo in un negozio aperto e ruba dalla sua scorta, a un ritmo fisso; a fine giornata porta tutto nel deposito.
- Ogni ladro ha una probabilità di farsi beccare: in quel caso torna a casa a mani vuote per quel giorno.
- Chi verrà beccato, e quando, si decide la mattina: finché non succede ruba come gli altri, poi le sue bustine tornano sugli scaffali. Il resoconto serale dice quante bustine ha portato la Banda e quanti ladri sono stati beccati (§5.5).
- I ladri si spargono tra i negozi, anche quelli da cui sei stato cacciato; se un negozio resta vuoto passano a un altro. Si vedono nei negozi vicini a te: sono solo da guardare, commessi e controllori con loro se la vedono da soli.
- Ruba dalla stessa scorta da cui rubi tu: se mandi la banda in un negozio e poi ci tiri una granata, la granata ne trova di meno.
- **Alla Fiera non va:** quel colpo è solo tuo, la Banda lavora nei negozi della strada e delle traverse.

`bustine della banda al giorno = ladri × ritmo × durata della giornata (min) × (1 − probabilità di essere beccati)`

| Potenziamento | Effetto |
|---|---|
| **Assumi ladro** (ognuno costa di più: 1.500 €, 2.500 €…) | +1 ladro (base: 3 bustine/min, 20% di essere beccato) |
| **Banda addestrata** (livelli) | ritmo 3 → 6 → 10 → 15 bustine/min |
| **Banda furtiva** (livelli) | probabilità di essere beccati 20% → 10% → 5% |
| **Capobanda** | ogni ladro ha anche una mini-granata al giorno (raggio 3 m): stessa formula della tua, solo bustine sfuse, senza sirena e senza occupare la tua granata in quel negozio; chi viene beccato non la lancia |

Esempio di fine partita: 20 ladri × 15 bustine/min × 10 min × 95% ≈ **2.850 bustine al giorno**.

---

### 3.9 I passanti

Per strada c'è gente: circa **8 passanti** di giorno, sui marciapiedi della strada principale. Si fermano davanti alle vetrine, attraversano in fondo alla strada, **entrano nei negozi e ne escono**; dentro i negozi non si vedono. Sono solo di scena: non comprano, non coprono la vista e non fermano il giocatore.
- **1 su 4 ha qualcosa che sporge da una delle due tasche dietro**, destra o sinistra: 4 volte su 5 una **bustina**, 1 su 5 una **carta rara** con la cornice dorata (Rara 50%, Ultra rara 40%, Segreta 10%, come ai tavoli, §3.7). È del set nuovo di uno dei tuoi negozi in città, a caso.
- **Si sfila da dietro, anche mentre cammina:** tieni premuto **"[E] Sfila la bustina dalla tasca"** (o "Sfila la carta dalla tasca") restandogli dietro al suo passo. Dura come ai tavoli, il doppio di un furto dallo scaffale; se resti indietro la barra si azzera. Quando si ferma a una vetrina è più facile. I Guanti calamita non ci arrivano da lontano.
- **Nessuno ti becca:** in strada non ci sono richiami, e il passante non se ne accorge.
- Bustina e carta prendono un posto in tasca, come quelle rubate ai tavoli: la carta dallo Scivolo va nel **vassoio**. Se non rientri in tempo le perdi. Vale anche per "Ruba una bustina" del Foglietto (§2.2).
- **La sera** ce ne sono 3, con le tasche vuote: senza timer si potrebbe rubare all'infinito.

### 3.10 Le stanze segrete
In ogni città **5 negozi** nascondono una stanza dietro uno scaffale del muro di fondo (decisioni con l'utente, 2027-01-01, #289). Il gioco non ne parla mai: si scoprono guardando bene.

- **Quali negozi:** sempre gli stessi per tutta la città, scelti dal seed della partita. Uno è tra i primi 2 negozi, gli altri uno per fascia: 3º–5º, 6º–8º, 9º–14º, 15º–20º. Così la prima si può trovare presto e le altre man mano che la città cresce.
- **Da quando:** la stanza compare quando il negozio arriva al **livello 2** e **resta anche potenziandolo**: cambia solo lo scaffale che la nasconde. Non si perde niente. La Fiera non ne ha.
- **La leva** è una bustina in mezzo alle altre, su uno dei due ripiani centrali. Ha lo stesso prompt ("[E] Ruba"), la stessa durata e a tasche piene non si tocca, come loro. Tenendo premuto non va in tasca: lo scaffale rientra nel muro, poi scorre di lato con le sue bustine.
- **Gli indizi:** graffi sul pavimento e luce sotto lo scaffale; è sempre uno scaffale piccolo; su un ripiano ci sono 3 bustine invece di 2; Aspiratore, Granata e Banda portano via tutto tranne quella; il Radar non ne dice niente.
- **È un furto** (§4): se ti vedono prendi un richiamo e il passaggio resta chiuso.
- **Resta aperto fino alla mattina dopo**, poi si richiude. Da quando l'hai trovato la leva dice **"[E] Apri il passaggio"** e funziona anche a tasche piene.
- **Dentro** sei ancora nel negozio: chi sorveglia ti vede dal varco, ti può raggiungere e portare fuori. Se il negozio chiude con te dentro, il passaggio resta aperto ed esci come sempre.
- **La stanza** è piccola (2,9 × 1,5 m, quanto lascia libero il lotto del Megastore), con al centro una **teca**. In una sola delle prime tre è appeso il biglietto con la parola d'ordine del casinò (§3.11). L'aspetto definitivo e i suoni arrivano con la #294.
- **Nella teca** c'è una **Leggendaria unica** (§7.5), una diversa per ognuna delle 5 stanze. Si ruba tenendo premuto **E** ("Ruba la carta dalla teca"), da vicino: è un furto **lento, 4 volte** quello di una bustina (3,2 s, meno con Mani veloci), e serve posto in tasca.
  - **Se lasci a metà** (molli, guardi altrove o ti allontani) **la teca suona**: il commesso più vicino ti corre incontro come con una telecamera (§4.4). Se ti raggiunge è 1 richiamo, se esci prima niente. La carta resta nella teca e si può riprovare. Vale anche per un tocco breve.
  - **Presa la carta, la teca resta vuota** fino al cambio città, anche potenziando il negozio.
  - **Se ti cacciano da quel negozio o resti per strada di notte** con la carta ancora in tasca, torna nella sua teca. Quando è sul vassoio a casa è al sicuro.
- **Salvataggio:** per ogni negozio, se il passaggio è stato trovato, se oggi è aperto e se la teca è vuota. Nei salvataggi di prima le stanze ci sono, tutte da trovare e con le teche piene.

### 3.11 Il casinò nascosto
Sotto la **Via delle fumetterie** c'è un casinò (decisioni con l'utente, 2027-01-02, #291). Come le stanze segrete, il gioco non ne parla mai: né minimappa, né tablet, né Foglietto.

- **Dove:** in fondo alla via, dietro l'edicola di destra, si apre un **vicolo** largo 2 m. In fondo c'è una **porta senza insegna**; dietro, una scala scende al locale, sotto terra. Arriva quindi col retrobottega 5, da metà partita in poi.
- **Quando:** **solo di sera**, quando si accende la luce sopra la porta. Di giorno si può bussare, ma rispondono solo che non c'è nessuno.
- **Come si entra:** "[E] Bussa". Dallo **spioncino** due occhi chiedono la parola d'ordine: se la sai la dici da solo e la porta si apre, se no ti mandano via. Si può ribussare quanto si vuole, senza conseguenze.
- **La parola d'ordine** è su un **biglietto** appeso in una delle **prime 3 stanze segrete** (§3.10), a caso ma sempre la stessa in quella città: quindi in uno dei primi 8 negozi. Dice anche dov'è la porta. Si legge con E, non è un furto, e resta appeso per chi se la dimentica.
- **Trovata una volta vale per sempre**, anche dopo il cambio città.
- **Il mazzetto** (§7.4) resta in mano: è quello che si punta. Due tavoli: roulette e blackjack.
- **La porta resta aperta finché sei lì** e si richiude quando ti allontani: si bussa di nuovo. Scala e locale si disegnano solo a porta aperta, quindi dalla strada non costano niente.
- **Salvataggio:** se hai letto la parola d'ordine. Nei salvataggi di prima è da trovare. Chi ha salvato dentro al locale ricomincia da lì, con la porta aperta.
- L'aspetto definitivo, i suoni e la musica arrivano con la #294.

**La roulette** (decisioni con l'utente, 2027-01-02, #292)
- Si punta **una carta del mazzetto** alla volta, **mai soldi**. **E** sul tavolo apre il pannello: a sinistra la carta in cima al mazzetto (si cambia con la rotella o le frecce), a destra il panno. Sotto si legge con quanti numeri su 37 si vince e quanto varrebbe la carta. "Punta e gira" chiude il pannello, la carta va sul tavolo e la ruota gira per 6 secondi, mentre ci si può muovere.
- È la **roulette europea vera**, con 37 numeri e un solo zero:

| Puntata | Vince | Paga |
|---|---|---|
| Rosso/nero, pari/dispari, 1–18/19–36 | 48,6% | ×2 |
| Dozzina, colonna | 32,4% | ×3 |
| Numero secco (anche lo zero) | 2,7% | ×36 |

- Con lo **zero** perdono tutte le altre puntate. In media il banco si tiene il **2,7%** di quanto si punta.
- **Se perdi** la carta è persa per sempre. **Se vinci** torna in cima al mazzetto col **timbro dorato** (§7.2), e si può rigiocare.
- **Non si puntano** le copie del Duplicatore e le carte col timbro già al massimo. Le Leggendarie uniche sì, a tuo rischio.
- **Il gioco salva appena punti, prima che la ruota si fermi:** il numero è già deciso. Chiudere e riaprire fa rivedere lo stesso giro con lo stesso risultato; se comincia la giornata a ruota in moto, il giro finisce da solo.

**Il blackjack** (decisioni con l'utente, 2027-01-02, #293)
- Si punta come alla roulette, una carta del mazzetto per mano, e si gioca tutto nel pannello che si apre con **E**: la mano del banco sopra, la tua sotto, le carte arrivano una alla volta.
- **Il mazzo sono le 48 Comuni di Mostri del Condominio**, rimescolate a ogni mano: 12 valori × 4 carte, nell'ordine del set: asso, da 2 a 9 e tre figure da 10. Il valore è su un **bollino** bianco in alto a sinistra, "A" o il numero: uguale in tutte le lingue, leggibile senza colori e anche con le carte sovrapposte.
- **Le azioni** sono solo **"Carta"** e **"Sto"**: niente raddoppio né divisione. L'asso vale 11 finché non fa sballare, poi 1. A 21 ci si ferma da soli.
- **Il banco pesca fino a 16 e sta su ogni 17**, anche con un asso da 11: è scritto sul tavolo. Una sua carta resta coperta finché non hai finito. Se uno dei due ha un blackjack (asso e dieci nelle prime due) la mano finisce subito.

| Risultato | La carta puntata |
|---|---|
| Vittoria | timbro ×2 |
| Blackjack | timbro ×2,5 |
| Pareggio | la riprendi com'era |
| Sconfitta | persa per sempre |

- **Vantaggio del banco**, approvato dall'utente: **3,1%** contro chi gioca alla perfezione, **3,9%** con la strategia classica, **5,3%** per chi pesca sempre fino a 17: calcolo esatto, confermato da una simulazione. Con quattro dieci in meno di un mazzo classico i numeri noti non valgono. Si rimisura con `godot --headless --path . -s res://tools/blackjack_sim/blackjack_sim.gd`. Arrotondando i timbri per difetto il banco guadagna ancora un po' quando si rigioca una carta già timbrata.
- **Il gioco salva a ogni mossa, prima di far vedere la carta**, e l'ordine del mazzo è deciso quando si punta: chiudere e riaprire non cambia la mano. Una mano lasciata a metà si riprende con E ("Riprendi la mano"); se comincia la giornata vale come "Sto".

## 4. Stealth: commessi, controllori, telecamere

### 4.1 Coni visivi
Ogni "osservatore" ha due zone:

| Zona | Forma (valori base commesso) | Effetto se rubi qui |
|---|---|---|
| **Cono diretto** | 60°, 6 m | Dopo **0,4 s** di grazia: **colto in flagrante** → +1 richiamo |
| **Periferia** | 140°, 9 m (anello attorno al cono) | Il **sospetto** sale di 60%/s; oltre la soglia l'osservatore viene a controllarti |
| Fuori | — | Nessun effetto |

- **Attimo di grazia:** quando un commesso ti vede direttamente mentre rubi fa un "Ah!" che si sente anche di spalle. Se molli il tasto entro 0,4 s non c'è flagrante, ma il sospetto è salito.
- Il cono segue la **testa**, che si gira prima del corpo. Se il commesso guarda in basso (telefono, cassa) vede solo al 30% della distanza.
- Il cono è bloccato dagli scaffali (raycast di linea di vista verso la testa del giocatore). **Accovacciato** (§10.1) sei coperto anche dalle cose basse: bancone, espositori, ceste.
- **All'inizio i coni sono invisibili.** Il giocatore capisce chi lo guarda da:
  - la direzione della testa degli NPC (visiera e nasone la rendono leggibile da lontano);
  - l'icona sopra la testa: "?" gialla sospettoso, "??" arancione indaga, "!" rossa flagrante;
  - passi e voce, che arrivano dalla posizione dell'NPC;
  - gli **specchi antitaccheggio** tondi sopra gli scaffali: mentre rubi dai le spalle al negozio, e alzando gli occhi vedi dov'è il commesso. Ci sono in tutti i negozi fin dall'inizio;
  - la lucina rossa delle telecamere.
- Nessun indicatore "ti vedono" sull'HUD.
- I coni diventano visibili con gli **Occhiali speciali** (§9.1.3): proiettati a terra, giallo = periferia, rosso = diretto.

### 4.2 Stati dell'osservatore (macchina a stati)
1. **Tranquillo** — segue il suo carattere (§4.4).
2. **Sospettoso** (sospetto > 50%) — "Mh?", guarda per almeno 2 s dove ti ha visto l'ultima volta, icona "?".
3. **Indaga** (sospetto = 100%) — cammina verso di te e ti tiene nel cono diretto per ~6 s. Se rubi adesso → flagrante. Poi se ne va e il sospetto scende al 25%. Se esci dal negozio lascia perdere.
4. **Flagrante** — "EHI!": l'oggetto ti scappa di mano, vola al commesso e torna sullo scaffale; +1 richiamo (§4.3). Le bustine che hai già in tasca o nel sacco restano tue. Dura ~1,5 s, in cui non puoi prendere un altro richiamo, poi ti fissa per 2 s. Il sospetto resta al 40% e per 20 s cala a metà velocità.
5. **Cacciata** — al **3° richiamo**. **Il negozio resta chiuso per te fino a fine giornata** (né rubare né comprare). Due scene:
   - **Accompagnato** (la prima cacciata della giornata): il commesso ti raggiunge, ti prende per il colletto e ti porta fuori camminando all'indietro davanti alla sua faccia arrabbiata; poi porta in faccia e cartello "CHIUSO" che dondola.
   - **Lampo** (le successive nella stessa giornata, o se il 3° richiamo arriva uscendo dalla porta con una bustina non pagata): "FUORI!", lo schermo si chiude a cerchio, sei già seduto sul marciapiede e la porta sbatte. Circa 2 secondi.

Il sospetto cala nel tempo se non fai nulla di strano: −10%/s fuori dalla vista, −5%/s se ti vede.

### 4.3 Richiami
- Il limite è **sempre 3 richiami**, qualunque sia il livello del negozio (per ora; si potrà rivedere in bilanciamento).
- Un flagrante costa **1 richiamo**, che sia del **commesso** o del **controllore**. Le **telecamere** non ne danno da sole, ma se durante l'allarme il commesso ti raggiunge ne prendi 1 (§4.4).
- **Nessuno ti toglie mai le bustine che hai in tasca o nel sacco.** Quando ti prendono (flagrante, allarme o sirena della granata) torna sullo scaffale solo l'oggetto rubato che hai in mano, bustina o box. Unica eccezione la **Leggendaria unica**: se ti cacciano dal suo negozio prima di averla portata a casa torna nella teca (§3.10), sennò sarebbe persa fino al cambio città.
- Sono **del negozio**, non del singolo osservatore: con più commessi restano 3 in tutto.
- I richiami si azzerano ogni giornata.

### 4.4 Chi sorveglia (in base al livello del negozio)
I commessi hanno tre **caratteri**, con gli stessi coni e la stessa macchina a stati:

| Carattere | Dove sta | Cosa fa da tranquillo | Come si batte |
|---|---|---|---|
| **Distratto** | al bancone | abitudini fisse: telefono (5–7,5 s) → sospiro → occhiata larga (3,2 s) → cassa (3,5–5,5 s) → occhiata | impari il ritmo |
| **Curioso** | al bancone | alterna la cassa (3–5 s) a occhiate dirette a te (1,5–2 s). Il sospetto sale anche se corri davanti a lui (+25%/s) o sparisci dietro uno scaffale per più di 7 s (+9%/s); sale allo stesso modo se ti vede accovacciato; cala di 20%/s se guardi le bustine senza rubare | fai il cliente |
| **Girovago** | tra gli scaffali | giro fisso a 1,25 m/s con pause di 2–3,5 s per sistemare; ogni tanto torna indietro ("Ah, già…") | ascolti i passi e tieni lo scaffale in mezzo |

Più il negozio cresce, più commessi ci sono, mescolati:

| Livello negozio | Commessi | Altra sorveglianza |
|---|---|---|
| 1 | 1 Distratto | — |
| 2 | 1 Girovago | — |
| 3 | Distratto + Girovago | 1 **controllore** |
| 4 | Curioso + Girovago | 1 controllore, 2 **telecamere**; box dietro vetrina |
| 5 | Curioso + 2 Girovaghi | 2 controllori, 3 telecamere; box dietro al bancone, chiave in punti più difficili |
| 6 — Megastore | Curioso + Distratto ai banconi + 2 Girovaghi | 3 controllori (uno per piano, il terzo fa su e giù per le scale), 6 telecamere (3 per piano); due piani di scaffali |
| Fiera | Curioso + Distratto ai banconi + 3 Girovaghi | 4 controllori, 8 telecamere; un piano solo; box dietro al bancone |

I numeri di controllori e telecamere, e i valori qui sotto, sono da rifinire giocando: più osservatori insieme sono stati provati solo in un prototipo, nei livelli 3 e 5, prima di togliere la confisca e i 2 richiami del controllore.

#### Il controllore
Il commesso lavora e ogni tanto guarda; il controllore **guarda sempre**. Punisce come un commesso, ma è più difficile da evitare.

- **Giro:** corridoi principali a ~1 m/s; a ogni incrocio si ferma 2 s e guarda a destra e a sinistra. Il percorso cambia ogni mattina ma resta uguale per tutta la giornata.
- **Vista:** cono diretto di **50° e 8 m** (più stretto e più lungo del commesso); periferia come il commesso.
- **Grazia:** **0,3 s** invece di 0,4.
- **Flagrante:** **1 richiamo**, come il commesso, con un colpo di fischietto.
- **Si riconosce** da divisa, cappello e un mazzo di chiavi che tintinna.

#### Le telecamere
- **Movimento:** 4 s verso destra, 1,5 s ferma, 4 s verso sinistra, 1,5 s ferma, sempre con lo stesso ritmo. Copre 100° con un cono di 40° lungo 9 m. Scaffali e muri la bloccano, le persone no (guarda dal soffitto), e sotto di lei c'è un punto cieco di 1,5 m.
- **Si nota** dalla lucina rossa: è muta, l'unico suono che fa è l'allarme. Niente periferia e niente sospetto: o vede o no.
- **Non ti becca lei: fa scattare l'allarme.**
  1. Se ti riprende mentre rubi, o con un box rubato in mano, la lucina lampeggia per **0,8 s**, senza suoni: se smetti in tempo non succede niente.
  2. Altrimenti parte l'**allarme** e il **commesso più vicino ti corre incontro**, lasciando il suo posto. Corre a ~7,5 m/s: un po' più di te in ciabatte (7 m/s), meno di te già con le scarpe da ginnastica (~8 m/s).
  3. Se ti raggiunge prendi **1 richiamo** e l'allarme finisce. Il box rubato che hai in mano torna sullo scaffale; le bustine in tasca e nel sacco restano tue.
  4. Se esci dal negozio prima, niente richiamo e puoi rientrare subito: l'allarme finisce.
- Con un allarme in corso, le altre telecamere non ne fanno partire un secondo. Se intanto ti becca un altro commesso o un controllore, il richiamo è uno solo e l'allarme finisce lì.

#### Più osservatori insieme
- Il **sospetto è di ognuno**, non del negozio. Quando però un commesso diventa Sospettoso avvisa il controllore più vicino ("Ehi, occhio a quello!"), che devia il giro verso di te.
- Se ti vedono in due conta **solo chi ti becca per primo**: durante la scena del flagrante (~1,5 s) nessuno può dare altri richiami.

### 4.5 Rischio / ricompensa
Potenziare un negozio = merce più costosa (set migliori, più box) **ma** più sicurezza. Se ti fanno cacciare dal negozio "ricco" devi ripiegare su quelli meno potenziati e guadagni meno: è la tensione centrale della fase giorno.

---

## 5. Deposito e vendite

### 5.1 Deposito
- Tutto quello che butti nello Scivolo (o che ti portano Corriere e Droni) finisce nel **Deposito** del retrobottega: bustine e box non ancora aperti, accumulati di giorno in giorno.
- **Non ha limiti di spazio** e non si paga nessuna penalità per quello che non apri: la sera continui a spacchettare e vendere finché vuoi, e le bustine rimaste chiuse la mattina dopo sono ancora lì.
- **Il freno è un altro:** una bustina chiusa non è ancora denaro, e venderla sigillata rende circa la metà che aperta (§5.2). Quando rubi più di quanto riesci ad aprire, conviene comprare un macchinario in più.
- Dal deposito puoi: spacchettare (§6), caricare bustine/box sul veicolo per venderli sigillati, o mandarli sui nastri.

### 5.2 Il veicolo di vendita (vendita all'ingrosso)
- All'inizio è un **pickup scassato**, che aspetta **fuori**, sulla stradina dietro il retrobottega: dal varco si vede il retro, col carico. Non c'è saracinesca, ma un muro invisibile ti ferma sulla soglia: oltre va solo il veicolo.
- Ci carichi dentro **carte, bustine sigillate e box**: a mano all'inizio, poi con il **Nastro al veicolo** (§6.3).
- **Dal varco**, col mirino sul veicolo: **E** carica il mazzetto che hai in mano, **F** una bustina, **R** un box, **Q** riprende tutto quello che c'è a bordo (le carte tornano nel mazzetto, bustine e box nel Deposito), se ci hai messo qualcosa per sbaglio.
- Vendita manuale: quando **non hai più carte nel mazzetto, o il veicolo è pieno**, E diventa "Manda a vendere" → schermata di **conferma** con riepilogo e valore stimato → confermi. Il veicolo parte, vende tutto a un grossista e **l'incasso arriva subito**; torna dopo il tempo di viaggio, durante il quale non puoi caricarlo.
- **Il viaggio si vede:** il veicolo va dritto fino alla strada e gira a destra; al ritorno passa davanti alla stradina, fa manovra e rientra in retromarcia dov'era. Il viaggio dura pochi secondi apposta, e un cartellino dice quanto manca.
- A mano si carica e si fa partire **di giorno e di sera**; di giorno l'orologio intanto corre. Con la Centralina (§5.3) parte anche da solo.

| Cosa vendi | Prezzo dal grossista | Spazio occupato |
|---|---|---|
| Carta | valore di mercato (§7.3) | **1 carta = 1 slot** |
| Bustina sigillata | 40% del prezzo in negozio | 1 slot |
| Box sigillato | 45% del prezzo in negozio | 5 slot |

- **Scommessa chiave:** vendere sigillato (sicuro) o aprire (rischio)? In media aprire rende **2,5 volte tanto** (set base: ~4 € contro 1,6 €), ma una bustina senza carte Ultra rare o superiori vale solo ~1 € aperta: quelle conviene venderle chiuse. Il **Radar delle rare** (§9.1.2) serve proprio a riconoscerle.

**Perché una carta occupa uno slot:** il veicolo deve essere un limite vero. Con 10 carte per slot il Tir bastava fino alla villa; così in ogni fase arriva a riempirsi prima di comprare quello successivo, e serve almeno l'Elicottero. UFO e Astronave restano sfizi e servono al gioco libero dopo la villa.

#### Scala dei veicoli (ognuno sostituisce il precedente)
| Tier | Veicolo | Capienza | Viaggio | Costo indicativo | Note |
|---|---|---|---|---|---|
| 0 | Pickup scassato | 40 slot | 8 s | — | tossisce quando parte |
| 1 | Furgone | 120 slot | 8 s | 400 € | |
| 2 | Camion | 400 slot | 10 s | 2.500 € | |
| 3 | Tir | 1.200 slot | 12 s | 30.000 € | il più lungo: riempie tutta la stradina |
| 4 | Elicottero cargo | 3.000 slot | 10 s | 200.000 € | decolla e atterra sulla stradina |
| 5 | UFO | 10.000 slot | 8 s | 1,5 M € | carica la merce con un raggio traente |
| 6 | Astronave | 40.000 slot | 5 s | 12 M € | decolla dalla stradina con conto alla rovescia |
| 7+ | Astronave +1, +2… | ×1,5 a livello | 5 s | ×3 a livello | per il loop infinito |

**Secondo veicolo** (150.000 €, dal retrobottega 5): un **gemello** di quello che hai, così uno parte mentre l'altro è in viaggio.
- Resta sempre uguale al primo: comprando il veicolo successivo cambiano tutti e due, senza pagare di nuovo.
- Si carica **un veicolo alla volta**: quando parte, il Nastro al veicolo riempie l'altro. Se sono in viaggio tutti e due, il nastro aspetta.
- Le regole della Centralina (§5.3) valgono per entrambi.
- Costa meno dell'Elicottero, ma conviene comprare prima quello: due Tir portano circa due terzi della merce di un Elicottero.

### 5.3 Vendita automatica
- Si compra alla Ferramenta la **Centralina di spedizione** (§6.3): da quel momento il veicolo parte **da solo**, di giorno e di sera.
- Regole impostabili dal giocatore:
  - parti quando il carico è pieno almeno al **X%**;
  - oppure parti ogni **N minuti**;
  - non partire se il carico vale meno di **X €**.
- Insieme a Nastro al veicolo e smistatori (§6.4), la catena "deposito → spacchettamento → smistamento → vendita" diventa completamente automatica.
- La vendita manuale resta sempre possibile (pulsante "Parti adesso").

### 5.4 I Clienti (vendita al dettaglio, da potenziamento)
Un **guadagno in più**: rispetto a vendere tutto al grossista, +12–19% fino al retrobottega 4 e +4–8% nelle ultime fasi (§8.1). Siccome comprano proprio le carte più care, **dalla loro cassa passa dal 35 all'85% dell'incasso**: è accettato. Il veicolo smaltisce la quantità.

- **Quando:** con il potenziamento **"Apri il bancone"** il locale davanti si apre al pubblico. I clienti entrano **solo di giorno**, quando il cartello dice APERTO. Se gli espositori sono vuoti **non entra nessuno**.
- **Prima di comprarlo** i primi due espositori ci sono già, dal primo giorno, **coperti da un telo** con un cartellino che dice solo "Bloccato": come si sbloccano lo dice il tablet. Coperti non si riempiono e non attirano clienti; all'acquisto il telo se ne va e gli espositori veri sono nello stesso posto.
- **Il tuo commesso** (un NPC con un nome buffo) arriva insieme al bancone e vende al posto tuo. Sta sempre al passo con i clienti: non c'è nessuna fila da gestire.
- **Come comprano:** nessun gusto. Ogni cliente prende **da 1 a 3 carte a caso** tra quelle esposte e non tratta. Conviene quindi esporre solo carte di valore: ogni carta povera ruba il posto a una ricca.
- **Quanto pagano:** il prezzo di mercato di oggi **+30%**, anche per le **copie** (che partono dal loro valore più basso, §6.8). Le loro compere non contano per la saturazione del mercato (§7.3).
- **Come si vedono:** tanti aspetti buffi, tutti con le stesse regole. Entrano anche mentre passi per la strada, girano un po' facendo finta di pensare e pagano in cassa. L'acquisto lo decide la simulazione (§6.7); il cliente che vedi lo recita soltanto.

**I due clienti speciali**

| Cliente | Cosa ha di diverso | Quando arriva |
|---|---|---|
| **Riccone** | paga il **doppio** del prezzo di mercato | circa 1 cliente su 10, dal livello 4 del tuo negozio |
| **Influencer** | paga come gli altri, ma il giorno dopo arriva **+30% di clienti** | circa un giorno su 7, dal livello 2 |

**I livelli del tuo negozio.** Un'unica scala di potenziamenti: a ogni livello il locale cambia aspetto e tutto cresce insieme.

| Livello | Nome | Espositori | Clienti al minuto | Novità |
|---|---|---|---|---|
| 1 | Apri il bancone | 2 | 3 | arriva il tuo commesso |
| 2 | Insegna luminosa | 4 | 6 | Influencer |
| 3 | Scaffale sigillati | 6 | 10 | si vendono anche **bustine e box** |
| 4 | Arredo di lusso | 8 | 15 | Riccone |
| 5 | Boutique | 12 | 20 | — |

A fine partita: 20 clienti × 2 carte × 10 minuti = **400 carte al giorno**. Con i Contatti all'ingrosso al massimo (+20%) il loro +30% vale meno: a fine partita il guadagno in più è circa +4–8%.

**Riempire gli espositori.** Ognuno tiene **20 carte**; bustine e box vanno solo nello Scaffale sigillati, che ha **20 posti**: una bustina ne occupa uno, un box 5, come sul veicolo. I clienti pagano bustine e box al **prezzo in negozio** (il Riccone il doppio), senza il +30%: altrimenti venderle chiuse renderebbe più che aprirle.
- **A mano, di giorno e di sera:** **E** sull'espositore mette in mostra la carta **in cima al mazzetto**, quella scelta con la rotella (§7.4), e in cima passa la successiva; con gli espositori pieni non succede niente. **F** apre il pannello col mazzetto intero: clicchi quelle da esporre, oppure **"Riempi con le più care"**. Il prompt dice tutti e due i tasti; a mani vuote, o con gli espositori pieni, resta solo F.
- **Riprendere una carta esposta:** il pannello di F ha due griglie, a sinistra il mazzetto e a destra le carte in mostra, tutte e due dalla più cara. Un clic su una carta in mostra la riporta in mano, in cima al mazzetto, di giorno e di sera. Se nel frattempo un cliente l'ha comprata sparisce dalla griglia, ed è persa. Bustine e box nello Scaffale sigillati non si riprendono.
- **Bustine e box, a mano, di giorno e di sera:** dallo Scaffale sigillati si prendono dal Deposito, dalla prima.
- **In automatico:** l'uscita **Negozio** dello smistatore e l'**Alimentatore espositori** (§6.3, §6.4), che porta negli espositori le carte e, con lo Scaffale sigillati, anche le bustine.
- Le carte non vendute restano esposte per il giorno dopo.

#### L'asta illegale
Un evento raro. A inizio sera, prima di tutto il resto, bussano alla porta **tre tizi incappucciati** e si contendono la carta più cara che hai in negozio.

- **Quando:** ogni sera c'è il **10%** di probabilità, ma mai due aste in 5 giorni: in pratica una ogni due settimane circa.
- **Su cosa:** la carta **più cara rimasta negli espositori**, se è almeno Ultra rara. Altrimenti l'asta non parte.
- **Come va:** si parte dal prezzo di mercato e ogni rilancio vale **+25%** sul precedente. I primi 2 rilanci ci sono sempre; dopo ognuno c'è il 75% di probabilità che ne arrivi un altro, fino a 10 in tutto.
- Il giocatore guarda la scena e può velocizzarla (Spazio, 4 volte più svelta), ma non decide niente. L'incasso entra nel resoconto; i soldi arrivano in cassa a scena finita.
- **La carta più cara deve essere lei almeno Ultra rara:** se in mostra la più cara è una Rara con una variante di valore, quella sera non bussa nessuno.
- **È tutto deciso a inizio sera**, dal seed della partita e dal giorno: rifare la giornata o interrompere l'asta non cambia chi rilancia né il prezzo finale. "Mai due aste in 5 giorni": dopo un'asta il giorno 10 la prossima può arrivare dal 15.
- **Come si vede:** la camera passa dietro il bancone, i tre entrano dalla porta e si mettono in fila davanti alla carta sul suo piedistallo. Li distingue il colore del bordo del cappuccio; chi rilancia ha il prezzo sopra la testa. Escono da soli, mentre tu sei già libero di muoverti.

| Esito | La carta viene pagata |
|---|---|
| Minimo (2 rilanci) | ×1,6 |
| Tipico | ×2,4 |
| In media | ×3,5 |
| Massimo (10 rilanci, 1 asta su 10) | ×9,3 |

A metà partita è un colpo che si sente; a fine partita vale meno dell'1% dell'incasso e resta solo un momento divertente.

### 5.5 Resoconto serale
Il resoconto della giornata si legge **a fine sera, girando il Cartello su APERTO**: a inizio sera non compare niente e sei subito libero di muoverti. Dice bustine e box portati a casa, incassi (veicolo + clienti + eventuale asta illegale, §5.4), negozi da cui sei stato cacciato, record personali, Bustine d'oro aperte dai macchinari (§7.2) e set completati nell'album (§7.4) dopo l'ultimo resoconto. Se esci dal gioco prima di strapparlo, al rientro è ancora sera e lo ritrovi girando il Cartello.

Gli incassi sono quelli dall'ultimo scontrino, **compresi quelli della sera appena passata**, contati una volta sola: quello che un veicolo vende da solo mentre leggi va nello scontrino dopo. Il record da battere è quello di prima di questa giornata.

**Com'è fatto: uno scontrino unico.** Al centro dello schermo, sopra il negozio scurito, esce uno scontrino da cassa (carattere da scontrino, §10) che si stampa **riga per riga** e si allunga mentre stampa. Prototipo: branch `prototype/evening-report`, cartella `prototypes/evening_report`.

- **Ordine delle righe**, a gruppi con un titoletto:
  1. **BOTTINO:** bustine portate a casa; box, solo se ce ne sono; bustine portate dalla Banda (§3.8 C), che non contano nel record.
  2. **INCASSI:** veicolo, clienti, asta illegale (solo se c'è stata); se hai comprato al bancone, **"Speso al bancone"** con il meno davanti (§3.5). Poi una riga doppia e il **TOTALE** della giornata, più grande.
  3. **NOTIZIE:** "Cacciato da" con il nome del negozio, una riga per negozio; "Ladri beccati" con quanti (§3.8 C). Il gruppo c'è solo se è successo qualcosa.
  4. **Eventi speciali**, ognuno in un riquadro con le stelle: "★ BUSTINA D'ORO! ★" con la carta migliore e la sua rarità, "★ SET COMPLETATO ★" con il nome del set. Solo se sono successi.
  5. **IN TENDENZA:** le 3 carte che cambiano di più per domani, con ▲/▼ e la percentuale (§7.3).
  6. In fondo, "grazie e a domani".
- **Tempi:** ogni riga compare in circa 0,3 s e il suo numero sale da 0 nello stesso tempo; il TOTALE sale in circa 1 s. Una giornata ricca dura circa 8 s, una normale circa 5 s. I gruppi vuoti non stampano niente.
- **Record personali:** un timbro rosso **"RECORD!"** sbatte sulla riga battuta (bustine portate a casa, totale della giornata), con sotto a mano il record di prima ("prima: 128").
- **Saltare:** Spazio (o clic) stampa subito tutto lo scontrino.
- **Passare alla giornata dopo:** a scontrino finito, Spazio lo **strappa**: vola via e comincia la giornata nuova.
- **Dopo il finale** (§2.1): "Continua in questa città" fa leggere lo scontrino dell'ultima giornata prima di svegliarti. Chi cambia città non lo vede: ci sono i fogli del cambio città (§9.8).

---

## 6. Il retrobottega che diventa magazzino (logistica)

### 6.1 Lo spazio: griglia e livelli
Il retrobottega è una **griglia di celle**. 1 cella = 1,5 m × 1,5 m (abbastanza per camminarci in prima persona).

**Ingombro dei macchinari** (in celle):

| Elemento | Ingombro |
|---|---|
| Nastro, splitter, unione, cassetta carte, centralina | 1×1 |
| Baia di carico, raccoglitore, nastro al veicolo, alimentatore espositori | 1×2 |
| Scrivania sbustatore, braccio meccanico, smistatore per rarità | 2×2 |
| Smistatore programmabile, **duplicatore** | 2×3 |
| Linea di spacchettamento automatica | 3×5 |
| *Fissi:* banco da lavoro (2), deposito (2), scivolo (1), varco del veicolo (1) | 6 in tutto (8 dal livello 4, varco più largo) |

**Come ho calcolato lo spazio:** `celle libere ≈ celle totali − elementi fissi − 25% di corridoi` (serve spazio per camminare e raggiungere i macchinari). Ogni livello è dimensionato per contenere comodamente quello che si sblocca in quella fase, con un piccolo margine: quando il layout tipico riempie la stanza, è il momento giusto per l'espansione successiva.

| Livello | Nome | Dimensioni | Celle libere | Cosa si sblocca | Layout tipico che ci sta | Costo espansione |
|---|---|---|---|---|---|---|
| 1 | Stanzetta | 4×4 (16) | 0 | niente da comprare: solo il banco da lavoro | banco, deposito, scivolo | — (di partenza) |
| 2 | Stanza | 6×6 (36) | ~21 | nastri, baia di carico, scrivania sbustatore, cassetta | 1 baia + **1–2 scrivanie** + ~8 nastri + 1 cassetta (~19 celle) | 100 € |
| 3 | Piccolo magazzino | 10×8 (80) | ~54 | splitter, nastri veloci, smistatore per rarità, raccoglitore | 1 baia + 4 scrivanie + 1 smistatore + 2 cassette + raccoglitore + ~25 nastri (~51) | 500 € |
| 4 | Magazzino | 14×11 (154) | ~107 | smistatore programmabile, nastro al veicolo, alimentatore espositori, centralina, **duplicatore** | 2 baie + 7 postazioni + 1 smistatore programmabile + **1 duplicatore** + nastro al veicolo + ~45 nastri (~98) | 15.000 € |
| 5 | Grande magazzino | 20×15 (300) | ~217 | **bracci meccanici**, nastri express | 2 baie + 12 bracci + 3 smistatori + **2 duplicatori** + ~110 nastri (~198) | 90.000 € |
| 6 | Capannone | 24×19 (456) | ~334 | **linea di spacchettamento automatica** | 4 linee + ~5 bracci + smistatori + **3 duplicatori** (~300) | 4 M € |
| 7+ | Capannone +1… | +4 celle per lato | — | — | — | ×5 a livello |

**Nel capannone lo spazio va ai nastri.** Quattro linee fanno 96 carte/s, cioè 12 nastri express in uscita: aggiungere tutti e 15 i bracci ne chiederebbe 22 e non ci stanno. Con una buona disposizione si aprono ~1.200–1.400 bustine al minuto, quindi ~14.000 al giorno.

L'espansione si compra come potenziamento (§9.6); la stanza si allarga con un'animazione di muri che si spostano, e i macchinari già piazzati restano dove sono. Si allarga ai due lati e verso il fondo, partendo dal muro di mezzo col locale: banco da lavoro e leggio stanno contro quel muro e non si muovono mai, la stradina del veicolo sta dietro il muro di fondo e va indietro con lui. Dal Piccolo magazzino (15 m) la stanza è più larga del locale (12 m) e lo sporge ai lati.
- **Verso il primo negozio** la stanza si ferma a 9 celle dal centro, il confine del tuo lotto: dal Grande magazzino in poi quello che manca alla larghezza cresce tutto dall'altra parte. Gli edifici che chiudono la città a ovest e dietro la stradina si spostano quanto serve.
- **Dal Capannone +1** la stanza è quella del Capannone allungata. L'ultimo livello è il 14: costa più di mille miliardi di euro, quindi per chi gioca non finisce mai.

**Come si costruisce** (dal livello 2, di sera). Sempre in **prima persona**: niente camera dall'alto, stile factory game moderno molto semplificato.
- **Modalità costruzione:** i pezzi piazzati si ruotano e si smontano solo con la modalità accesa, così non se ne toglie uno per sbaglio. Si accende col pulsante in cima alla scheda "I miei pezzi" del tablet, stando nel retrobottega, oppure da sola prendendo in mano un pezzo (preso da fuori, si accende entrando). Finché è accesa, in basso si leggono "Modalità costruzione" e i tasti da usare, il **mazzetto sparisce dalla mano** col suo foglietto e carte e mazzetti non si toccano: niente azioni su banco da lavoro (bustine e box compresi) e il suo vassoio, cassette carte, cestini delle scrivanie, Album, espositori e veicolo. Le regole degli smistatori e della Centralina si cambiano lo stesso: fanno parte del costruire. Si spegne con **Q** a mani vuote, con lo stesso pulsante, uscendo dal retrobottega o quando finisce la sera, e il mazzetto torna in mano com'era.
- **Pezzi da montare:** i macchinari e i nastri comprati e non ancora piazzati. Si tengono nella scheda "I miei pezzi" del **tablet** (§9.0): **Tab** lo tira fuori sulla destra dello schermo, il mondo resta visibile e puoi continuare a camminare. Non occupano spazio nel retrobottega.
  - **Una lista divisa per livello del retrobottega** (Livello 2 · Stanza, Livello 3 · Piccolo magazzino…): ogni riga ha il colore del tipo di macchinario, il nome, l'ingombro e quanti ne hai (×15). I pezzi che hai finito restano in grigio con ×0.
  - **I livelli futuri** stanno in fondo, con l'intestazione "bloccato" e le righe in grigio: si vede cosa arriverà con la prossima espansione.
  - **Clic su una riga:** il pezzo ti va in mano e il tablet si abbassa. Tab o Esc lo rimettono via senza scegliere.
  - **Scheda Ferramenta:** accanto a "I miei pezzi", con prezzi e pulsante Compra; il pezzo comprato finisce subito nella lista. È attiva al bancone della Ferramenta e, con il Catalogo online (§6.3), ovunque; altrimenti è grigia ("serve Catalogo online").
  - Con il tablet in mano il mouse serve a scegliere e la visuale resta ferma; la logistica continua a girare (§6.7).
- Con un pezzo in mano la **griglia** compare per terra intorno a dove guardi, e sulla cella mirata c'è l'**anteprima** del pezzo: verde se ci sta, rossa se no. Si arriva a circa **7 m**, sempre uguale in ogni livello.
- **Clic** piazza. Dopo averlo piazzato tieni in mano lo stesso pezzo finché ne hai; poi mani vuote. **Q** rimette via quello che hai in mano e, a mani vuote, esce dalla modalità costruzione.
- Con un nastro in mano, **tenendo premuto** e camminando o guardandoti intorno lo stendi cella per cella. **Le curve si fanno da sole** quando cambi direzione: non esiste un pezzo "curva" da comprare (vale anche per nastri veloci ed express).
- **Anche gli incastri si fanno da soli:** il nastro è largo quanto la bocca dei macchinari e, se ne tocca uno, si allunga fin dentro la bocca o contro lo scivolo, su tutti i lati della scrivania e della cassetta. La merce sparisce dentro la bocca e scende dalla fessura dello scivolo. Chi si immette di fianco in un nastro dritto ne scavalca la sponda. È solo la vista: portate e simulazione non cambiano.
- **R** ruota di 90°, in modalità costruzione: il pezzo piazzato che guardi, se ne guardi uno (anche con un altro pezzo in mano), altrimenti l'anteprima di quello in mano. Un pezzo piazzato ruota sul posto con la merce che ha dentro; se dopo la rotazione non ci sta, non ruota e lampeggia rosso.
- **Clic destro** su un pezzo piazzato, in modalità costruzione, lo smonta e lo rimette nei Pezzi da montare. Fuori dalla modalità non fa niente.
- Un macchinario non si piazza sulla cella dove sei in piedi (anteprima rossa); un nastro sì.
- **I nastri trascinano anche il giocatore:** se ci sali sopra ti porta con sé come la merce.

**Collegamenti**
- I nastri hanno un verso e portano la merce sulla cella davanti.
- I macchinari hanno **ingresso e uscita fissi**, con una regola unica: **dietro entra, davanti esce**. Per collegarli bisogna ruotarli nel verso giusto.
  - Splitter, smistatori e duplicatore hanno le uscite in più sui lati; l'unione ha gli ingressi in più sui lati.
  - La baia di carico ha solo l'uscita (davanti); la linea di spacchettamento automatica pesca dal deposito da sola e ha solo l'uscita, larga quanto lei: **3 aperture affiancate** sul davanti, una per nastro.
  - Il **raccoglitore** segue la regola: le carte che l'album non può prendere escono davanti (§7.4).
  - Cassetta carte, nastro al veicolo e alimentatore espositori hanno solo l'ingresso e prendono **da qualunque lato**.
  - **Come si vedono:** sul modello ci sono le aperture (fessure, scivoli); quando tieni il macchinario in mano o lo guardi da vicino compaiono frecce per terra, verdi dove entra e arancioni dove esce.
- **Eccezione, la scrivania sbustatore:** nessun lato fisso. Prende le bustine da qualunque nastro che punta dentro e mette le carte su qualunque nastro accanto che va via; con più nastri in uscita le distribuisce a turno.
  - **Il cestino:** se non ha nessun nastro in uscita, lo sbustatore mette le carte pronte nel cestino sulla scrivania, fino a **100**; poi si ferma. **E** sulla scrivania le mette nel mazzetto (§7.4), pronte da caricare sul veicolo. Appena c'è un nastro in uscita le carte nuove vanno lì; quelle già nel cestino restano finché non le prendi.

**Colli di bottiglia: solo a vista.** Niente icone, percentuali o mappe colorate: la merce si accumula sui nastri, lo sbustatore dorme se non ha bustine o si guarda intorno se l'uscita è bloccata, le cassette si riempiono a vista.

### 6.2 Spacchettare a mano
Al **banco da lavoro** apri le bustine del deposito. È lento ma divertente, ed è l'unico modo al livello 1 del retrobottega.

**Quando:** di giorno e di sera, con le stesse regole, box compresi. Di giorno l'orologio continua a scorrere, e le carte aspettano nel vassoio, da cui il **mazzetto** si prende quando vuoi (§7.4). Se la giornata finisce mentre sei seduto, continui ad aprire; se quella sera c'è l'asta illegale (§5.4) ti alzi da solo, e le carte già strappate sono nel vassoio.

**Come si apre una bustina**
1. **Lo strappo:** la bustina arriva davanti a te; trascini il mouse verso destra, la pellicola resiste per un attimo, poi cede e si strappa insieme al suono. Un clic secco fa lo strappo da solo.
2. **Le 3 carte normali e il jolly** (§7.2) si distribuiscono da sole ai lati, già scoperte. Se però il jolly è **Raro o superiore arriva coperto** e ha una sua scalata, prima di quella dello slot raro: due carte coperte sono già il segnale di una bustina buona.
3. **La scalata:** la carta dello slot raro resta coperta al centro e sopra si accendono le stelle una alla volta, con la nota che sale e la luce che prende il colore della rarità raggiunta. A ogni stella l'attesa si allunga (circa 0,15 s alla prima, 1 s alla sesta). Quando le stelle si fermano, la carta si gira.
4. Un clic raccoglie tutto nel vassoio e arriva la bustina successiva. Dal vassoio le carte si prendono in mano come **mazzetto** (§7.4).

Il tempo si spende solo quando la carta è buona: una Non comune si vede in meno di mezzo secondo, una Leggendaria in circa 3,5 secondi.

**La Bustina d'oro** (§7.2): da chiusa è identica alle altre. Quando la strappi esce luce dorata e le 5 carte arrivano tutte coperte, con **5 scalate in fila dalla meno rara alla più rara**.

**Enfasi per rarità** (ogni gradino aggiunge qualcosa al precedente):

| Rarità | Effetti quando si gira |
|---|---|
| Comune, Non comune | suono breve, pochi brillantini |
| Rara | nome e valore in alto, tre note, luce blu |
| Ultra rara | + il banco si scurisce, raggi dietro la carta, scossa leggera |
| Segreta | + più brillantini e scossa più forte |
| Leggendaria | + buio e mezzo secondo di silenzio prima di girarsi, pioggia di stelle, fanfara |

- I brillantini escono da **dietro** la carta, così non coprono l'illustrazione.
- **"NUOVA!"** compare sulle carte che mancano nell'album, errori di stampa compresi. Conta solo il numero della carta: se hai già la versione normale, l'errata non risulta nuova, altrimenti la scritta svelerebbe l'errore (§7.2).
- **Suono dello strappo:** una registrazione vera, con piccole variazioni di tono e volume a ogni bustina.

**La raffica:** tenendo premuto **Spazio** le bustine si aprono da sole una dopo l'altra. Si ferma da sola quando esce una carta **Ultra rara o superiore**, dallo slot raro o dal jolly, mostrata con la scena completa; per ripartire si lascia e si ripreme Spazio. La soglia si può cambiare da Rara a Leggendaria. Davanti a una Bustina d'oro si ferma sempre.

**L'apertura automatica:** gratis e disponibile da subito. Da seduti **R** la accende e la spegne (all'inizio è spenta, e la scelta resta salvata nelle impostazioni). Fa i due clic al posto del giocatore, col ritmo di chi clicca: 0,3 s prima dello strappo e 0,6 s per guardare le carte, con le animazioni a velocità normale. Cliccando si va più in fretta senza spegnerla. Si ferma sulle stesse carte della raffica (dalla soglia in su, e sempre sulla Bustina d'oro): un clic e riparte da sola. Con Mani da prestigiatore segue velocità, pause comprese, e numero di bustine del livello; la raffica resta più veloce, perché corre ×2,4 e non ha pause. Dopo 5 aperture a mano un post-it suggerisce il tasto, una volta sola.

**Mani da prestigiatore** (potenziamento, §9.6):

| Livello | Effetto |
|---|---|
| 0 | una bustina alla volta |
| 1 | animazioni più veloci (×1,4) |
| 2 | ancora più veloci (×1,9) e sblocca la **raffica** |
| 3 | **3 bustine insieme** (×2,2) |
| 4 | **5 bustine insieme** (×2,6) |

Con più bustine insieme le carte normali piovono direttamente nel vassoio e quelle degli slot rari fanno la scalata una accanto all'altra. Da Ultra rara in su la scena va sempre a velocità normale.

Ritmo misurato nel prototipo, indicativo: 2–3 s a bustina a mano al livello 0, circa 0,9 s in raffica al livello 2, 0,2–0,3 s in raffica al livello 4. La raffica è molto più veloce dei primi sbustatori (4 bustine al minuto), quindi i livelli di Mani da prestigiatore arrivano uno alla volta insieme al retrobottega: 1 al livello 2, la raffica al 3, poi 3 e 5 bustine insieme al 4 e al 5 (§9.0). Il livello 1 costa **100 €**, la raffica **2.500 €**: più di un'altra scrivania con sbustatore, così prima conviene ampliare le scrivanie. Gli sbustatori restano utili perché lavorano anche di giorno, mentre rubi.

### 6.3 La Ferramenta Industriale (negozio dei macchinari)
- È un negozio vero della strada, di fronte al tuo. Ci entri in prima persona e al bancone premi **E**: si apre il **tuo tablet sulla scheda Ferramenta** (§6.1), la stessa schermata del Catalogo online.
- **Il catalogo** è una lista divisa per livello del retrobottega, come "I miei pezzi": colore del tipo, nome, ingombro, effetto in breve, quanti ne hai e prezzo. I nastri hanno due pulsanti, **×1** e **×10**; gli altri si comprano uno alla volta. I macchinari appena sbloccati hanno l'etichetta NUOVO.
- I pezzi comprati finiscono nei **Pezzi da montare** (§6.1), il menu da cui li prendi per piazzarli; nel retrobottega non c'è nessuna area di consegna.
- Un pezzo smontato torna nei Pezzi da montare; si può rivendere alla Ferramenta al 50%, tranne la scrivania (§6.5).
- Il catalogo mostra anche i macchinari del **prossimo** livello di retrobottega, con il lucchetto. Di quelli ancora dopo non si vede niente, come per i potenziamenti (§9.0).
- Potenziamento **Catalogo online**: compri direttamente dalla scheda Ferramenta del tablet (§6.1), senza attraversare la strada.

| Macchinario | Cosa fa | Ingombro | Livello retrobottega | Prezzo indicativo |
|---|---|---|---|---|
| **Nastro trasportatore** | trasporta bustine o carte in una direzione; 1 cella/s, **2 oggetti/s** (§6.7) | 1×1 | 2 | 2 € |
| **Baia di carico** | prende bustine dal deposito e le mette su un nastro (scegli tu: "manda 20 bustine del set X" o "tutto") | 1×2 | 2 | 30 € |
| **Scrivania sbustatore** | uno sbustatore apre le bustine: ingresso bustine → uscita carte, o **cestino** da 100 carte se non ha nastri in uscita (§6.1) | 2×2 | 2 | non si vende: arriva con lo sbustatore (§6.5) |
| **Cassetta carte** | raccoglie le carte a fine nastro, fino a **100**; se è piena il nastro si ferma. **E** mette le sue carte nel mazzetto (§7.4) | 1×1 | 2 | 10 € |
| **Splitter / Unione** | divide un flusso in 2, un oggetto di qua e uno di là; **se un lato è pieno manda tutto dall'altro** / unisce 2 flussi | 1×1 | 3 | 30 € |
| **Nastro veloce** | come il nastro, ×2 velocità: **4 oggetti/s** | 1×1 | 3 | 10 € |
| **Smistatore per rarità** | 2 uscite: carte ≥ rarità scelta **ai lati**, il resto (e le bustine) **davanti**. **E** cambia la soglia, da Non comune a Leggendaria; nuovo parte da Rara | 2×2 | 3 | 400 € |
| **Raccoglitore** | mette nell'album le carte che mancano e **lascia passare le altre** sul nastro davanti (§7.4) | 1×2 | 3 | 200 € |
| **Smistatore programmabile** | 3 uscite, a ognuna dici con gli adesivi quali carte vuole (§6.4) | 2×3 | 4 | 4.000 € |
| **Nastro al veicolo** | porta la merce dentro il veicolo di vendita | 1×2 (a muro, lato veicolo) | 4 | 1.500 € |
| **Alimentatore espositori** | porta le carte agli espositori del negozio (serve "Apri il bancone") | 1×2 (a muro, lato negozio) | 4 | 2.500 € |
| **Centralina di spedizione** | abilita la vendita automatica del veicolo (§5.3) | 1×1 | 4 | 10.000 € |
| **Duplicatore di carte** | con una certa probabilità crea una copia della carta che riceve (§6.8) | 2×3 | 4 | 40.000 € |
| **Braccio meccanico** | apre bustine da solo, molto più veloce di uno sbustatore | 2×2 | 5 | 8.000 € |
| **Nastro express** | ×4 velocità: **8 oggetti/s** | 1×1 | 5 | 150 € |
| **Linea di spacchettamento automatica** | macchinario industriale tutto in uno: pesca dal deposito da sola (non serve la baia), apre e mette in fila le carte su un nastro (§6.5) | 3×5 | 6 | 120.000 € |

### 6.4 Smistatori: dove va ogni carta
Tre destinazioni tipiche: **Collezione** (raccoglitore/album), **Negozio** (alimentatore espositori → clienti), **Ingrosso** (nastro al veicolo).

- **Smistatore per rarità** (semplice): una soglia, due uscite. Es. "Rara o superiore → uscita A, il resto → uscita B".
- **Smistatore programmabile**: tre uscite e gli **adesivi** che dicono quali carte vuole ognuna.

**Come si danno le regole.** Guardando lo smistatore, **E** apre un pannello con **tre cassette**, una per uscita, e sotto il foglio degli adesivi.
- **Trascini un adesivo** su una cassetta e quella uscita vuole quelle carte. **Clic** o rotella sull'adesivo cambiano il valore (Rara → Ultra rara, 5 € → 10 €), **clic destro** lo stacca.
- **L'ordine è quello delle cassette**, da sinistra a destra: la prima sceglie per prima, la seconda sceglie tra le carte rimaste, **l'ultima prende tutto il resto** e non ha adesivi. ◀ ▶ scambiano due cassette.
- Più adesivi sulla stessa cassetta vogliono dire **"oppure"**. Non esiste la "e": per "Rara **e** olografica" servono due smistatori in fila.
- **Configurazioni pronte**, un clic ciascuna e poi modificabili:

| Configurazione | Prima cassetta | Seconda cassetta | Tutto il resto |
|---|---|---|---|
| **Prima l'album** (quella di uno smistatore nuovo) | Collezione: manca nell'album | Negozio: vale almeno 5 € | Ingrosso |
| **Vetrina ricca** | Negozio: rarità almeno Rara | Collezione: manca nell'album | Ingrosso |
| **Tieni i tesori** | Collezione: rarità almeno Segreta, oppure una variante qualsiasi | — | Ingrosso |
| **Via tutto** | — | — | Ingrosso |

**Gli 8 adesivi:**
- **manca nell'album** / **è già nell'album**;
- **rarità almeno** / **al massimo** X;
- **variante**: qualsiasi, olografica, full art o errore di stampa;
- **vale almeno** / **al massimo** X € (il prezzo di mercato di oggi, §7.3: comprende già la tendenza);
- **è una copia**.

Un adesivo appena staccato dal foglio parte da Rara ("rarità almeno"), Non comune ("al massimo"), variante qualsiasi, 5 € ("vale almeno") e 1 € ("al massimo"). I prezzi scorrono su 1, 2, 5, 10, 20, 50, 100, 200, 500 e 1.000 €. Il clic gira in tondo, la rotella si ferma ai bordi.

**Le uscite e le cassette.** Le tre uscite sono **sinistra ●**, **destra ▲** e **davanti ■**, ognuna col suo colore (blu, arancio, viola). Uno smistatore nuovo ha in ordine sinistra, destra e davanti: il resto prosegue dritto, come nello smistatore per rarità. **◀ ▶ scambiano le uscite** di due cassette vicine, mentre gli adesivi restano al loro posto, così scambiando non si perde niente. Anche le configurazioni pronte cambiano solo gli adesivi: "Collezione" vuol dire la prima cassetta, qualunque nastro ci sia attaccato. Le bustine non hanno niente da guardare e vanno sempre nell'ultima.

**Come si vede dove va ogni carta**
- Appena lo smistatore decide, il vassoio sotto la carta prende il **colore dell'uscita**, che resta visibile sul nastro. Ogni uscita ha anche un simbolo (● ▲ ■), così non si legge solo dal colore: nel retrobottega è la **forma del vassoio**, un disco, un triangolo o un quadrato. Il vassoio si toglie quando la carta entra in un altro macchinario (splitter e unione esclusi).
- Il macchinario continua a lavorare con il pannello aperto: ogni carta compare in alto e vola nella sua cassetta, dove restano in vista le ultime arrivate.

**Dettagli**
- **Il nome delle cassette** viene da ciò che c'è in fondo al nastro: Raccoglitore → Collezione, Alimentatore espositori → Negozio, Nastro al veicolo → Ingrosso, ma anche Duplicatore o Cassetta carte. Conta il primo macchinario che il nastro incontra, anche se, come Raccoglitore e Duplicatore, poi lascia proseguire le carte. Un'uscita senza nastro è grigia e non si può usare: la sua cassetta non prende niente e le carte che vorrebbe passano alle cassette dopo. Se è grigia l'ultima, le carte che nessuno vuole aspettano sul nastro d'ingresso. Un nastro che finisce nel vuoto dà alla cassetta il nome "Nastro".
- Le modifiche valgono **subito**, senza "Salva"; le carte che hanno già il vassoio colorato vanno dove erano dirette.
- Uno smistatore smontato e rimontato **ricorda le regole**: quello che rimonti prende le regole dell'ultimo smontato. Rivendendo uno smistatore alla Ferramenta si perdono le regole più vecchie.
- Il pannello si apre con **E** anche di giorno; mentre è aperto il giocatore sta fermo e il macchinario lavora.
- **"Manca nell'album" guarda solo il numero della carta**, come "NUOVA!" (§6.2): un'olografica di una carta che hai già non risulta mancante. Chi vuole collezionare anche le varianti aggiunge l'adesivo "variante", come fa "Tieni i tesori"; quelle che l'album ha già passano oltre il Raccoglitore.
- **"Manca nell'album" vale una volta per carta:** quando una carta parte per la Collezione il suo posto è prenotato, e la prossima uguale non risulta più mancante. La prenotazione dura finché la carta è sui nastri: la toglie il primo macchinario in cui entra (il Raccoglitore, che la mette nell'album, o un altro).
- Se il nastro dell'uscita scelta è pieno, lo smistatore **si ferma e aspetta**: non manda la carta altrove.
- **Vale anche per il Negozio**, che vende più piano del veicolo e la sera non vende affatto: prima o poi gli espositori si riempiono e la linea si blocca. È un collo di bottiglia che risolve il giocatore, e il gioco non lo spiega. Il rimedio è uno **Splitter** prima dell'Alimentatore, con l'altro lato verso il veicolo:

```
Smistatore → (Negozio) → Splitter ─┬→ Alimentatore → espositori
                                   └→ Nastro al veicolo
```

  Così però metà delle carte va al veicolo anche quando in negozio c'è posto. Per fare meglio si alza la soglia dello smistatore, si fa crescere il negozio o si mettono due Splitter in fila.

### 6.5 Sbustatori e bracci meccanici
- Gli **sbustatori** sono dipendenti tutti uguali. **Si comprano una volta sola** come un potenziamento ("Assumi sbustatore", ogni nuovo costa di più: 90, 140, 440, 840 €…) e **non hanno stipendio**.
- **Ognuno arriva con la sua scrivania**, compresa nel prezzo: finisce nei Pezzi da montare e, appena la piazzi, lui ci lavora. La Ferramenta non vende e non ricompra scrivanie.
- **Salvataggi di quando si compravano a parte:** chi ha più sbustatori che scrivanie, montate o no, riceve quelle che mancano. Le scrivanie in più restano, e i prossimi sbustatori usano quelle invece di portarne altre.
- La loro velocità sale con la scala "Velocità sbustatori" (§9.6).
- I **bracci meccanici** sono macchinari (Ferramenta, livello 5): non servono persone, sono molto più veloci e si potenziano con la scala "Bracci meccanici".
- La **linea di spacchettamento automatica** è il passo finale: un grosso macchinario industriale, tipo catena di montaggio al contrario. Visivamente è un tunnel lungo con dentro rulli, lame che tagliano le bustine, ventose che separano le carte e una fila di carte che esce dall'altro lato.
  - **Perché è più veloce:** dentro ci sono più stazioni in fila che lavorano contemporaneamente su bustine diverse, mentre un braccio ne apre una alla volta.
  - **Perché conviene:** ~290 bustine/min (24 carte/s, su 3 nastri express) in 15 celle. Per fare lo stesso servono 5 bracci Mk3 (20 celle) più baie e nastri per alimentarli; la linea invece pesca dal deposito da sola.
  - Costa molto (120.000 €) e si sblocca solo col capannone (livello 6).

### 6.6 Flusso tipico (a metà partita)
```
Deposito → Baia di carico → nastro → [Scrivania o Braccio meccanico] → nastro → Smistatore programmabile
                                                                          ├─ manca nell'album → Raccoglitore (i doppioni proseguono → Nastro al veicolo)
                                                                          ├─ Ultra rara o più → Duplicatore → originali + copie → Splitter → Alimentatore espositori → clienti (se è pieno → Nastro al veicolo)
                                                                          └─ il resto → Nastro al veicolo → (Centralina) → vendita
```
Colli di bottiglia visibili solo a vista, senza indicatori (nastri che si intasano, sbustatori fermi, cassette piene, veicolo pieno) = gli obiettivi naturali dei potenziamenti.

### 6.7 Simulazione
**Una sola simulazione, sempre vera.** La simulazione della partita (dentro il `Run`, §12.2) fa girare a tick fissi (**10 tick/s**, staccati dagli fps) tutto quello che lavora da solo: macchinari, nastri, veicolo di vendita e clienti. Gira allo stesso modo ovunque sia il giocatore: in strada, nel negozio, nel retrobottega. Non esiste una "resa media" calcolata a parte quando non guardi. La scena del retrobottega è solo una **vista**: da dove il retrobottega si può vedere (da dentro, dal locale davanti, dalla piazzola e dalla strada davanti alla vetrina) legge lo stato della simulazione e interpola le posizioni tra un tick e l'altro, così entrando è già al lavoro; dagli altri posti non si disegna niente, ma la logica è la stessa. Così quello che trovi al rientro (nastri intasati, cassette piene) è esattamente quello che avresti visto restando lì.

- **Perché si può:** la logistica non crea valore dal nulla (a parte il duplicatore), trasforma solo il deposito. A fine partita sui nastri ci sono al massimo qualche migliaio di oggetti, fatti solo di dati e non di nodi: un carico leggero.
- **Gli oggetti:** ogni **carta** sui nastri è un oggetto a sé, con la sua identità (set, indice, variante, copia/originale, già duplicata), perché lo smistatore decide carta per carta. Il **deposito** è una lista di bustine e box con il contenuto già generato (§12.4).
- **I nastri:** ogni cella ha **2 posti**; bustina e carta occupano un posto ciascuna. Le portate vanno confrontate con chi produce (5 carte a bustina):

| Nastro | Velocità | Portata | Dove morde |
|---|---|---|---|
| Normale | 1 cella/s (1,5 m/s) | 2 oggetti/s | 2 scrivanie al massimo la saturano: spinta verso i nastri veloci al livello 3 |
| Veloce | 2 celle/s | 4 oggetti/s | regge giusto 4 scrivanie al Corso di formazione (3,7 carte/s) |
| Express | 4 celle/s | 8 oggetti/s | un braccio Mk3 (5 carte/s) e mezzo |

  La linea automatica ha 3 aperture d'uscita affiancate: con 3 nastri express fa **24 carte/s** (~290 bustine/min). Quanti nastri ci stanno davvero nel capannone è in §6.1.
  - **Come scorre:** la posizione sulla cella è in passi interi (20 a cella, almeno 10 tra due oggetti), così il risultato è identico su ogni macchina. Da nastro a nastro la merce passa senza fermarsi; davanti a un macchinario si ferma sul bordo finché lui non la prende. Ogni tick la merce si muove partendo dai pezzi più a valle, così una fila piena scorre tutta insieme.
- **Splitter, unione, smistatori e Raccoglitore:** tengono un oggetto alla volta e lo passano avanti al tick dopo. Lo Smistatore programmabile decide l'uscita appena prende la carta (lì le colora il vassoio) e, se su un lato ha più nastri, dà a turno fra quelli. Lo splitter dà a turno alle uscite (davanti e ai lati) che hanno un nastro e salta quella piena; l'unione, se due ingressi hanno merce che aspetta, prende a turno; lo smistatore per rarità, con nastri su tutti e due i lati, manda le carte sopra soglia a turno da uno e dall'altro. Il Raccoglitore mette una carta nell'album appena la riceve, quindi la successiva uguale passa oltre; le carte entrate si annunciano come quelle messe a mano (avviso "Set completato" e riga nel resoconto).
- **Scrivanie e sbustatori:** gli sbustatori assunti vanno alle scrivanie nell'ordine in cui le hai piazzate; una scrivania senza sbustatore non prende bustine e il nastro davanti si ferma. Mentre le carte di una bustina escono (una per tick, ai nastri in uscita a turno), lo sbustatore prende già la bustina dopo.
- **Bracci e linea automatica:** il braccio prende da dietro e, mentre dà le carte alle sue due celle davanti, apre già la bustina dopo. La linea tiene 5 bustine in lavorazione prese dal Deposito e dà una carta per tick a ognuna delle 3 uscite; aprirebbe 300 bustine al minuto, i 3 nastri express la fermano a ~290. Con l'uscita bloccata si fermano tutti e due. Il lavoro che avanza da un tick passa alla bustina dopo, così il ritmo è esatto anche con l'Overclock.
- **Smontare un pezzo pieno:** la merce non si perde: le bustine tornano nel Deposito, le carte nel vassoio del banco da lavoro.
- **Veicolo:** il viaggio è un timer dentro il tick; con la Centralina parte da solo di giorno e di sera.
- **Clienti:** arrivano, scelgono e pagano dentro il tick, solo di giorno (§5.4). Quelli che vedi camminare recitano un acquisto già deciso.
- **Il tempo:** di giorno gira insieme all'orologio. **La sera i macchinari continuano a muoversi in tempo reale, ma senza orologio**: così vedi subito se quello che hai costruito funziona. Fermarsi la sera non è un exploit, perché si consuma solo il deposito. Il menu di pausa (Esc) ferma tutto; banco da lavoro, catalogo e Pezzi da montare no. Tra la sera e la giornata dopo non passa tempo.
- **A gioco chiuso non succede niente:** nessun guadagno offline, riprendi esattamente da dove avevi salvato (§12.5).
- **Deterministica:** la casualità (duplicatore, arrivi dei clienti, errori di stampa) viene da un generatore con seed salvato insieme alla partita. Stesso stato e stessi input danno lo stesso risultato: test e bug riproducibili, e il simulatore di bilanciamento usa lo stesso codice accelerato.
- **Giornata economica:** domanda del giorno e saturazione del mercato (§7.3) valgono dalla mattina fino a quando giri il cartello su APERTO il giorno dopo.

### 6.8 Il Duplicatore di carte
Una grossa "fotocopiatrice" per carte (Ferramenta, livello 4 del retrobottega, 40.000 €, 2×3 celle). Le carte entrano da un lato ed escono dall'altro; ogni tanto ne esce anche una **copia**.

**Come funziona**
- Ogni carta originale che entra ha una **probabilità** di essere duplicata. Se va bene escono l'originale + una copia; se va male esce solo l'originale (non si perde niente).
- La copia vale una **percentuale del valore** dell'originale (la "qualità della copia").
- Sulla copia c'è un grosso timbro rosso e storto **"COPIA"** sull'illustrazione, riconoscibile anche sul nastro, e le varianti (olografica, full art) diventano normali, a meno di comprare l'Inchiostro olografico.
- Effetto comico: nell'1% dei casi la copia esce stampata male e diventa una variante **Errore di stampa** (da ×3 a ×7, §7.2).

**Regole per non rompere l'economia**
- **Una copia non si può duplicare** e **ogni originale si duplica una sola volta** (dopo il primo passaggio riceve il segno "già fotocopiata"). Senza queste regole basterebbe mettere 10 duplicatori in fila per moltiplicare le carte all'infinito.
- Le carte che non si possono duplicare (copie, originali già fotocopiati e Leggendarie uniche, §7.5) **passano e basta**: non serve filtrarle prima.
- Le copie **non valgono per l'album**, non hanno il **timbro dorato** dell'originale e non si puntano al casinò (§3.11).
- Le comprano tutti, grossista e clienti, al valore della copia.
- Le copie vendute al grossista contano per la saturazione del mercato (§7.3): vendere 50 copie della stessa carta in un giorno ne abbassa il prezzo.

**Potenziamenti** (in §9.6)

| Potenziamento | Livelli | Effetto |
|---|---|---|
| **Probabilità di duplicazione** | base 20% → 30 → 40 → 50 → 60 → 70% (massimo) | più copie |
| **Qualità della copia** | base 40% → 50 → 60 → 70% del valore (massimo) | copie che valgono di più |
| **Velocità del duplicatore** | Mk1 6 carte/min → Mk2 15 → Mk3 30 | più carte per macchina |
| **Inchiostro olografico** | una tantum | la copia mantiene la variante (olografica, full art) |

**Come si usa bene:** duplicare le comuni non serve (una copia di una carta da 0,05 € vale 2 centesimi). Conviene mettere uno smistatore prima del duplicatore e mandargli solo le carte di valore: è un altro motivo per comprare lo smistatore programmabile. Anche per questo un duplicatore lento (6 carte/min) basta all'inizio: le carte Ultra rare o superiori sono circa 1 ogni 8 bustine.

---

## 7. Carte generate proceduralmente

### 7.1 Set (espansioni)
- Ogni set ha nome, tema, colori, stile grafico (§7.2), prezzo della bustina e livello di negozio in cui si trova. **Ogni set ha 120 carte.**
- **11 set in tutto, gli stessi in ogni città**: 1 al livello 1 (il set base), 2 per ogni livello dal 2 al 5, 2 della Fiera. Sono elencati più sotto.
- Più il negozio è potenziato, più vale il set che vende:

| Livello del negozio | Moltiplicatore del set | Prezzo bustina | Prezzo box (12 bustine) |
|---|---|---|---|
| 1 | ×1 | 4 € | 40 € |
| 2 | ×2,5 | 10 € | 100 € |
| 3 | ×6 | 24 € | 240 € |
| 4 | ×15 | 60 € | 600 € |
| 5 | ×40 | 160 € | 1.600 € |
| 6 — Megastore | ×40 (stesso set, molta più scorta) | 160 € | 1.600 € |
| Fiera | ×100 | 400 € | 4.000 € |

**Le carte di un set.** Salendo di livello ci sono più Segrete e Leggendarie diverse, al posto di qualche Comune. Le probabilità delle bustine (§7.2) sono le stesse per tutti, quindi il valore medio di una bustina non cambia: cambia solo quanto è lungo completare il set.

| Set del livello | Comuni | Non comuni | Rare | Ultra rare | Segrete | Leggendarie | Bustine per completarlo (mediana) | Nel 90% dei casi entro |
|---|---|---|---|---|---|---|---|---|
| 1 e 2 | 48 | 32 | 22 | 10 | 6 | 2 | ~830 | ~1.800 |
| 3 | 47 | 32 | 22 | 10 | 6 | 3 | ~1.450 | ~3.000 |
| 4 e Fiera | 44 | 32 | 22 | 10 | 8 | 4 | ~2.250 | ~4.500 |
| 5 (e 6) | 40 | 32 | 22 | 10 | 10 | 6 | ~4.050 | ~7.300 |

Simulazione con le probabilità di §7.2, jolly e Bustine d'oro compresi. Nel set base si trovano ~50 carte diverse il primo giorno e ~100 dopo 100 bustine; completarlo è un obiettivo lungo, verso metà partita (stima: giorno 40–45).

**Quando esce un set nuovo**
- Il **primo** negozio della strada che raggiunge un livello porta uno dei due set di quel livello, il **secondo** porta l'altro; i successivi si alternano.
- Ogni negozio vende **un solo set nuovo**, sempre lo stesso finché resta a quel livello: si sceglie dove rubare anche in base al set che manca.
- Il Megastore (livello 6) tiene il set che il negozio aveva al livello 5.

**Vecchie edizioni: dove finiscono i set vecchi**
- Dal livello 2 ogni negozio ha uno scaffale riconoscibile, **"Vecchie edizioni"**, con il **20%** delle sue bustine.
- Ogni mattina ci mette **un solo set**, a caso tra quelli già usciti dei livelli inferiori al suo: un giorno capita proprio quello che ti manca. Così ogni set resta completabile anche quando nessun negozio lo vende più come nuovo, solo più lentamente.
- Le bustine hanno il prezzo e il valore del loro set. Chi ruba a mano può ignorarle; aspiratore e granata prendono tutto, e il valore medio della merce scende del 12–17% (già contato in §8.1).

**La Fiera del collezionismo**
- Un padiglione di bancarelle che apre **la domenica** (§3.2), dal livello 6 del retrobottega: il colpo grosso della settimana, con la merce più cara e la sorveglianza più alta (§3.7, §9.4).
- Vende **un solo set per volta**: i suoi 2 set si alternano, uno a settimana. Svuotandola basta in media una Fiera per completarne uno; tra lo sblocco e la villa ce ne sono circa 5.
- I suoi set sono esclusivi: non compaiono mai tra le Vecchie edizioni, e la Fiera non ha quello scaffale.
- **È affollata:** ci sono **30 persone in tutto**, contando chi ci lavora: 15 visitatori girano tra gli scaffali e si fermano a guardare le bustine, 6 passano da una bancarella all'altra in piazza. Sono **solo di scena**: non comprano e non toccano scorte e soldi, non coprono la vista a commessi, controllori e telecamere, non fermano il giocatore. Chi sta guardando si sposta se gli arrivi accanto. Ci sono solo a Fiera aperta; se chiude con te dentro restano finché non esci.

**Gli 11 set.** Si parte da casa e ci si allontana sempre di più, con temi adatti allo stile del livello (§7.2):

| Livello | Set | Sigla | 5 accessori in testa | Sfondo |
|---|---|---|---|---|
| 1 (base) | **Mostri del Condominio** | CON | antenna TV, vaso di gerani, bigodini, cassetta della posta, zerbino | pianerottolo con porte e ascensore guasto |
| 2 | **Verdure Arrabbiate** | VER | ciuffo di carota, picciolo di pomodoro, foglia di cavolo, carciofo, peperoncino | orto sotto un temporale |
| 2 | **Leggende del Parcheggio** | PAR | cono stradale, lampeggiante, volante, semaforo, ruota di scorta | parcheggio con strisce e sbarra |
| 3 | **Elettrodomestici in Rivolta** | ELE | tostapane con fette, ventilatore, frullatore, asciugacapelli, oblò di lavatrice | cucina sottosopra |
| 3 | **Impiegati dell'Oltretomba** | OLT | pila di pratiche, cuffie da centralino, candela, timbro, tazza di caffè | ufficio tra le fiamme con la macchinetta dei numeri |
| 4 | **Spazio Profondo Low-Cost** | SPA | parabola, razzo di cartone, pianeta con anello, valigia legata, casco con lo sconto | pista di lancio scassata tra le stelle |
| 4 | **Discoteca degli Abissi** | ABI | lanterna da pescatrice, medusa, corallo, conchiglia, palla da discoteca | pista da ballo sul fondo del mare |
| 5 (e 6) | **Divinità in Pensione** | DIV | corona d'alloro, fulmine, tempietto, berretto da notte, aureola storta | Olimpo con panchina e piccioni |
| 5 (e 6) | **Nobili al Verde** | NOB | parrucca incipriata, corona col cerotto, cilindro bucato, piume di struzzo, salvadanaio rotto | salone vuoto con i segni dei quadri venduti |
| Fiera | **Scarabocchi dell'Ultimo Banco** | SCA | aeroplanino, cappello di carta, matita spezzata, mappamondo, mela | lavagna piena di formule sbagliate |
| Fiera | **Invenzioni Mai Funzionate** | INV | ingranaggio, lampadina spenta, elica, imbuto, molla | officina piena di fumo |

Colori provati con gli stili: i set si riconoscono in tutti e sei, anche se al Museo e allo Schizzo sono più tenui. I primi 5 sono della creatura, gli ultimi 2 dello sfondo:

| Set | Creatura | Sfondo |
|---|---|---|
| CON | `c4563f` mattone, `7a6bb0` viola, `d9a441` ocra, `5f8f86` salvia, `b5657c` malva | `f2c9a0`, `d9906a` pesca |
| VER | `e0662f` arancio, `c8333a` rosso, `6a9a3a` verde, `7d4a8c` melanzana, `e3c04a` giallo | `dcecae`, `8fbf5a` verde chiaro |
| PAR | `e2574c` rosso, `3f78b5` blu, `e8b63a` giallo, `50585f` antracite, `58a87a` verde | `c3cbd6`, `7d8aa0` grigio asfalto |
| ELE | `7fcfb0` menta, `f3e6c4` crema, `d8453e` rosso, `e79a4b` arancio, `5b6770` acciaio | `bfe3f2`, `79b6d6` azzurro |
| OLT | `7f9183` grigio-verde, `8c2f3f` bordeaux, `e6dcc3` osso, `4d4a57` inchiostro, `c99b3f` ottone | `d9692b`, `7a2d1a` arancio scuro |
| SPA | `58c9b9` turchese, `e06fa8` rosa, `8fd14f` lime, `f09a3e` arancio, `7fa5f0` azzurro | `4a3f86`, `1f1b46` viola scuro |
| ABI | `3fd6e8` ciano, `e84fc0` magenta, `f5dc4a` giallo, `7d6cf0` viola, `4fe0a0` verde acqua | `1b3a6b`, `0b1a38` blu notte |
| DIV | `f1e9d8` avorio, `d9b24a` oro, `9cc9e6` celeste, `c9a9c9` lilla, `a9b88a` ulivo | `d6ecf8`, `93c4e8` azzurro cielo |
| NOB | `7c2f6b` porpora, `e8c4c4` cipria, `b59a55` oro spento, `4a5a86` blu reale, `9a3d3d` granata | `3f6b54`, `213d30` verde bottiglia |
| SCA | `2f55b5` blu penna, `d83a3a` rosso correzione, `f2c93a` giallo, `4f9a5a` verde, `6b6b6b` grafite | `fbfaf2`, `c9d8ea` foglio a quadretti |
| INV | `c0723f` rame, `5fb8a8` verde acqua, `9a4a2a` ruggine, `d8b04a` ottone, `6f7a85` ferro | `3f6fae`, `234678` blu da progetto |

**Le altre città** (decisione con l'utente, 2026-12-31, #225). Ogni città vende **gli stessi 11 set**, con le stesse carte e lo stesso livello: le illustrazioni disegnate hanno lo sfondo dentro (§7.2) e non si possono rimescolare.
- L'Album continua a riempirsi: un set lasciato a metà si può finire nella città dopo.
- I set **non dipendono dal tema della città** (§9.8), che riguarda strada e obiettivo finale.
- **Salvataggi vecchi:** prima della #225 le altre città avevano set rimescolati, un "chi" (accessori, colori, 5 titoli) con un "dove" (sfondo, 5 titoli) diverso ("Verdure del Condominio"). Non escono più: un negozio che ne vende ancora uno passa a uno degli 11 dalla mattina dopo. Chi ne ha le carte le ritrova: nell'Album hanno le loro pagine dopo gli 11 set.

**Uguali per tutti.** Le carte sono **identiche in ogni partita, in ogni città e per ogni giocatore** (seed fisso): due amici possono parlare della stessa Leggendaria.

### 7.2 Carta
- **Nuova direzione, "Figurina"** (decisione con l'utente, 2026-12-31, #228; prende il posto della "Scrigno" della #221). L'impaginazione è nel gioco (#224); finché mancano le illustrazioni disegnate, nella finestra c'è la foto della creatura 3D descritta qui sotto.
  - **Illustrazione:** una **scena disegnata** (colori a tre toni, tratteggio, linee a inchiostro) con il mostro in un luogo del set: spia dalla porta del vicino, scende dal corrimano, esce dall'ascensore. Si prepara prima in Blender e si carica dal disco: il gioco aggiunge solo cornice, testi e riflessi.
  - **Carta:** colonna a sinistra del colore della rarità con tipo, stelle in verticale, Attacco e Difesa; illustrazione grande a destra; sotto, fascia scura col **nome grande**; in fondo titolo a sinistra e sigla del set con numero a destra. Il nome del set per esteso non c'è: resta la sigla.
  - **Rarità:** la dicono il colore e le stelle. Dalla Rara in su la creatura può uscire dalla finestra, ma mai sopra la colonna.
  - **Full art:** l'illustrazione copre tutta la carta, senza colonna né fasce; le stelle, più grandi, prendono il colore della rarità.
  - **Olografica:** i riflessi stanno nella finestra; in una Full art sfumano anche verso la colonna, per non cambiare il colore di stelle, Attacco e Difesa.
  - **Testi:** il titolo più lungo dei set (francese, "avec 3 Années-Lumière de Retard") scende da 28 a 20 px, il nome più lungo da 58 a 51 px.
  - **Scartate:** "Scrigno" (cornice scolpita e metallica: stona col disegno), "Vignetta" (riquadro storto da fumetto) e "Grande scena" (illustrazione quasi a tutta carta), oltre a "Racconto" e "Manifesto" della #221.
  - **Scene di un set:** una decina di luoghi, con mostri, pose e inquadrature che cambiano da carta a carta; una scena su misura per ogni Segreta e Leggendaria.
  - **Stili:** tutti i set sono disegnati a inchiostro, ognuno con la variante del suo livello (retino, pixel, neon, marmo, matita), preparata in Blender. La cornice è uguale per tutti: lo stile si vede nell'illustrazione e nella bustina (#227).
  - **Altre città:** gli stessi 11 set, con le stesse carte e lo stesso livello, perché lo sfondo è dentro il disegno (§7.1).
  - **File:** `assets/cards/set_<sigla>/<numero>.webp` (680×951 px, le proporzioni della carta) e, se la creatura esce dalla finestra, `<numero>_out.webp` con la sola creatura; ~50–70 KB l'una. Una carta senza file mostra la foto della creatura 3D.
- **Nome**: parola inventata da sillabe (uguale in tutte le lingue) + titolo tradotto dal tema del set (es. "Brontolauro il Furibondo" / "Brontolauro the Furious"). Dentro un set nessun nome inventato si ripete.
- **Titoli: 10 per set**, 5 legati al chi ("Mai Lessato") e 5 al dove ("senza Ascensore"). Sono 110 in tutto; ognuno torna su circa 12 carte del set.
- **Frasi buffe:** solo le **Segrete e Leggendarie della prima città** (122 carte) hanno una frase comica scritta a mano, che si legge nell'Album (§7.4) e non sulla carta, dove non c'è spazio. Nessuna carta ha effetti o mosse: nel gioco non si combatte.
- **Creatura/illustrazione**: modellino 3D assemblato da parti modulari modellate in Blender, su una pedana con lo sfondo del set. **Segue il cartoon del resto del gioco** (decisione con l'utente, #91): parti smussate, materiali condivisi colorati con la palette del set, al massimo ~3.000 triangoli per creatura così la foto resta nei tempi qui sotto; occhi e bocche possono essere modelli o la faccia a shader dei personaggi con un'espressione fissa (guida di stile §7). Scartato il low-poly a colori piatti: le creature sarebbero sembrate di un altro gioco.
  - **Parti comuni a tutti i set:** 8 corpi, 8 paia di occhi, 8 bocche, 8 corna/orecchie (32 modelli), più pose delle braccia, motivo sul corpo, sopracciglia e proporzioni variabili.
  - **Parti proprie di ogni set:** 5 accessori da mettere in testa, 1 sfondo e la palette di colori. Un set costa quindi 6 modelli (66 in tutto).
  - La rarità **non** cambia le parti della creatura; con la nuova direzione cambia posa, luce e scena (#225).
- **Stile grafico:** i 2 set dello stesso livello condividono uno stile e si distinguono per tema, colori e accessori. Lo stile cambia due cose: il modo in cui è disegnata la creatura e l'intera **confezione della bustina**. Il resto della carta è uguale in tutti gli stili: **la carta dice quanto è rara, la bustina da quale set viene**.

  | Set del livello | Stile | Illustrazione | Bustina |
  |---|---|---|---|
  | 1 | **Classico** | cartoon a colori pieni, come il mondo | pellicola a strisce con saldature in alto e in basso |
  | 2 | **Fumetto** | contorni neri, puntini di retino | copertina di un albo, fascia del titolo obliqua, scoppio "5 CARTE!" |
  | 3 | **Pixel** | pixel grossi (64 per lato), pochi colori | scatola con gli angoli a gradini, scritte a pixel |
  | 4 | **Neon** | fondo scuro, creatura con gli spigoli luminosi | pellicola nera con il nome come insegna al neon |
  | 5 (e 6) | **Museo** | statua di marmo, accessori e corna d'oro | busta scura decorata, cornice d'oro e ceralacca |
  | Fiera | **Schizzo** | matita e pastelli su foglio a quadretti | carta da pacchi con un foglio attaccato, scritta a mano "5 carte (giuro)" |

  - Non cambiano mai il **colore della rarità** su tutta la carta, le stelle, i caratteri e la posizione dei dati. Scartata la carta tutta nello stile: al Neon la rarità restava solo nel bordo, e a Pixel e Schizzo le scritte piccole si leggevano male.
  - Il marmo del Museo è **leggermente tinto** con i colori della creatura: tutto bianco, i mostri si somiglierebbero troppo.
  - **Due set dello stesso livello** si distinguono sulla bustina per colore principale, illustrazione e nome. Al Neon, dove la confezione è sempre nera, i due set devono avere tubi di **colore ben diverso** (nella prima città: Spazio turchese, Abissi magenta).
  - Sono effetti applicati agli stessi modelli: nessuna creatura in più. Fumetto, Pixel, Neon e Schizzo sono **un solo filtro** sulla foto della creatura, il Museo cambia solo i materiali.
- **Tipo/elemento** (inventati e buffi): Fritto, Gommoso, Elettrico, Polveroso, Cosmico, Bagnato…
- **Statistiche finte**: **Attacco** (stella arancione, a sinistra) e **Difesa** (scudo blu, a destra), solo per gusto: non cambiano il prezzo.
- **Aspetto** (carta 512×716 px):
  - tutta la carta ha il **colore della rarità**, nell'impaginazione Figurina descritta sopra; titolo e numero (es. 37/120) sono scuri sui colori chiari e bianchi sugli altri;
  - **da 1 a 6 stelle** ripetono la rarità, così non si legge solo dal colore;
  - colori: Comune grigio, Non comune verde, Rara blu, Ultra rara viola, Segreta rosso, Leggendaria oro.
- **Come si genera:** tutto parte dal seed della carta, quindi la stessa carta è sempre uguale. La creatura si fotografa con un `SubViewport`, la carta si disegna **una volta sola** e diventa una texture con mipmap, riusata da tutte le sue copie in scena. Nei prototipi: circa 20–45 ms per carta, con ogni stile (30–36 ms in media: la scheda video ne usa 1–2, quasi tutto il resto serve a costruire i modelli), quindi va fatto in anticipo e poche carte per fotogramma, non al momento dell'apertura. L'inquadratura si adatta all'altezza della creatura, così l'accessorio non finisce sotto il nome.
  - **Memoria:** le 1.320 carte di una città occuperebbero ~2,6 GB non compresse (~2 MB l'una), quindi le grandi sono al massimo 64 alla volta e le altre carte usano una versione piccola da ~120 KB (§12.4).
  - I tempi sono misurati su una scheda video potente (RX 6800 XT): vanno provati su PC più deboli.
- **Rarità** e probabilità. Una bustina ha 5 carte: **3 carte normali**, sempre Comuni, **1 jolly** e **1 slot raro**:

| Rarità | Jolly | Slot raro | Bustina d'oro (ogni carta) | Valore base (set base) |
|---|---|---|---|---|
| Comune | 76% | — | — | 0,05 € |
| Non comune | 20,5% | 60% | — | 0,25 € |
| Rara | 3% | 28% | — | 1,50 € |
| Ultra rara | 0,4% | 9% | 75% | 8 € |
| Segreta | 0,08% | 2,7% | 22,5% | 40 € |
| **Leggendaria** | 0,02% | 0,3% | 2,5% | 250 € |

  - **Bustina d'oro: 1 su 1.000.** Tutte e 5 le carte sono almeno Ultra rare; nel set base vale in media ~120 €. Da chiusa non si distingue dalle altre; il Radar la vede solo come probabilità alta. Se la apre un macchinario, lo dice il resoconto serale: "Oggi è uscita una Bustina d'oro!".
  - **Più carte forti insieme:** due Rare o superiori in ~1 bustina su 65, due Ultra rare o superiori in ~1 su 625, due Leggendarie in ~1 su 150.000 (quasi sempre da una Bustina d'oro).

- **Varianti** (moltiplicatori, cumulabili: una Leggendaria Full art olografica vale ×6). Ogni carta le tira a sorte per conto suo, in qualunque slot, senza un massimo per bustina:
  - **Olografica ×2**, il **4%** di tutte le carte di qualunque rarità (almeno una in ~1 bustina su 5, due o più in ~1 su 70): riflessi arcobaleno e brillantini che si muovono inclinando la carta, solo sull'illustrazione: il colore della rarità resta sempre leggibile. Sulle zone scure il riflesso aggiunge luce, su quelle chiare le colora, altrimenti sul foglio bianco dello Schizzo non si vedrebbe.
  - **Full art ×3**, il **5%** delle **sole Segrete e Leggendarie** (~1 ogni 600 bustine). L'illustrazione copre tutta la carta, senza bordo colorato; la rarità si legge dalle stelle, più grandi e del colore della rarità. Se è anche olografica, i riflessi sfumano verso la colonna di stelle, Attacco e Difesa, per non cambiarne il colore.
  - **Errore di stampa**, **1 carta su 1.000** di qualunque rarità (~1 bustina su 200): un dato della carta è sbagliato, e più l'errore è vistoso più vale: **nome storpiato ×3**, **Attacco/Difesa assurdi ×5** (es. −7 e 9999), **illustrazione capovolta ×7**. Uno solo per carta, con la stessa probabilità: in media ×5. **Il gioco non lo segnala**: l'errore si vede sulla carta, anche nel mazzetto dell'Album, ma sta al giocatore accorgersene. L'unico posto dove è scritto è l'Album, dopo che ce l'hai messa (§7.4). Lo smistatore programmabile può riconoscerlo (§6.4).

- **Timbro dorato** (solo dal casinò, §3.11): un sigillo d'oro nell'angolo in basso a destra dell'illustrazione, col suo moltiplicatore (×2, ×2,5, ×36…). Non è una variante: l'Album non lo chiede, ma se metti una carta timbrata resta visibile. Rivincendo i timbri si moltiplicano tra loro, fino a **×36** in tutto (`stamp_cap`), per difetto a un solo decimale (×2,5 due volte fa ×6,2). Le copie del Duplicatore non lo ereditano.

### 7.3 Prezzo di mercato
`prezzo = valore_base_rarità × moltiplicatore_set × varianti × timbro dorato × domanda × moltiplicatore_Notorietà × (qualità_copia se è una copia)`
- **Moltiplicatore della Notorietà:** ×1 nella prima città, poi fino a ×12 (§9.8). Dopo il cambio città anche i prezzi nei negozi lo seguono.
- **Timbro dorato:** ×1 se non c'è (§7.2). Conta dovunque si venda la carta: grossista, clienti, Riccone e asta illegale.
- **Domanda**: ogni carta ha un andamento che oscilla giorno per giorno (±30%); **saturazione:** al grossista ogni carta uguale venduta nello stesso giorno (giornata più sera, §6.7) vale l'**1% in meno della prima**, fino a un minimo del **40%** (la 2ª vale il 99%, la 51ª il 50%). Quasi non si sente fino al retrobottega 5; a fine partita toglie circa il 20%. Le compere dei clienti non contano (incentiva lo smistamento e i clienti).
- Il resoconto serale mostra le "carte in tendenza".

### 7.4 Collezione (Album)
- Le carte mandate al Raccoglitore (o messe a mano) riempiono l'album.
- **Un posto per ogni numero** del set, che raccoglie anche le **varianti** di quella carta. Una carta entra se porta **qualcosa che manca**: il numero oppure una variante.
  - Si contano le **singole varianti, non le combinazioni**: olografica, Full art (solo Segrete e Leggendarie) ed errore di stampa (uno solo, di qualunque tipo). Una Full art olografica le riempie tutte e due; se le hai già da due carte separate, non entra.
  - Se hai già l'olografica, la versione normale non porta niente di nuovo e non entra. Le copie non entrano mai (§6.8).
  - Le varianti non servono a completare il set e non hanno contatori né traguardi.
- **Cosa si vede in un posto:** la carta più preziosa; un clic sfoglia le altre. Un'errata ha l'etichetta **"ERRORE DI STAMPA"** con il tipo e il valore (es. "nome storpiato ×3"), che compare **solo dopo** averla messa: così a volte scopri di averne una quando non puoi più venderla.
- **Frase buffa:** le Segrete e le Leggendarie della prima città ne mostrano una sotto la carta, solo quando il loro posto è riempito (§7.2).
- **Il Raccoglitore** (§6.3) tiene le carte che possono entrare e lascia passare le altre, doppioni e copie compresi, sul nastro davanti. Se davanti non c'è un nastro, o è pieno, si ferma alla prima carta da far passare. Non ha impostazioni: per scegliere cosa collezionare c'è lo smistatore. In linea da solo si tiene anche le varianti che mancano.

**Mettere le carte a mano**
- L'Album è un **librone su un leggio a muro**, accanto al banco da lavoro. Non occupa celle.
- Dal vassoio del banco, da una Cassetta carte o dal cestino di una scrivania prendi in mano il **mazzetto** con **E**: tutte le carte insieme, senza limite. È lo stesso mazzetto che si usa per gli espositori (§5.4) e per il veicolo (§5.2). Al vassoio, di giorno e di sera, **E** prende (le carte si aggiungono a quelle già in mano) e **F** posa tutto il mazzetto, anche sopra altre carte. Si posa solo lì, e non si divide.
- **Il mazzetto in mano si vede:** una pila a sinistra, più spessa quando le carte sono di più, e sotto l'orologio un foglietto con quante sono e quante per rarità, dalla più rara, su due colonne: solo stelle e colore, senza nome, così resta piccolo. A mani vuote non c'è niente. Gli errori di stampa non li segnala (§7.2). In **modalità costruzione** (§6.1) il mazzetto non si vede e non si prende né si posa; uscendo torna in mano con le stesse carte.
- **La rotella sceglie la carta in cima**, in ordine di valore: giù verso le meno care, su verso le più care, e dopo l'ultima si ricomincia. Il foglietto ne scrive nome, valore e posto ("12/45"). Quando prendi carte, in cima c'è l'ultima presa. Come nell'Album, il nome è quello stampato e valore e ordine tengono conto degli errori di stampa, senza dirlo. Con un pannello aperto, il tablet in mano o in modalità costruzione la rotella non tocca il mazzetto.
- **E** sull'Album apre il libro: a sinistra la pagina del set, a destra la **griglia del mazzetto**, con le "NUOVA!" in cima e poi le altre dalla più preziosa. Passando il mouse su una carta se ne vede il valore e la carta compare **ingrandita** accanto alla griglia, sopra la pagina del set.
- **Clic** su una carta: vola da sola al suo posto e il libro gira alla pagina giusta. **"Metti tutte le nuove"** mette in un colpo quelle con un numero mancante.
- Doppioni e copie sono in grigio e non si possono mettere. **Un'errata** si vede con il suo errore (nome, Attacco/Difesa o illustrazione), e valore e ordine nella griglia ne tengono conto; è grigia solo se non può entrare, cioè se in quel posto c'è già un errore di stampa. L'etichetta "ERRORE DI STAMPA" compare comunque solo dopo averla messa.
- Niente va nell'album da solo: all'inizio una Segreta può servirti di più venduta.

**Regole della collezione**
- **Una carta messa nell'album ci resta per sempre:** non si può togliere né vendere.
- **Completare un set** (tutte le 120 carte) **non dà nessun bonus**, solo un **traguardo**. Non ci sono tappe intermedie. L'album è un obiettivo per chi ama collezionare e costa un po': le carte di un set completo valgono ~860 € nel set base, ~80.000 € al livello 5 e ~144.000 € alla Fiera.
- **Traguardi dei set: 12.** Uno per ognuno degli 11 set e uno per averli completati tutti; stanno sulla Lavagnetta dei traguardi con gli altri (§2.4). Si prendono in qualunque città, una volta sola.
- **Cosa si vede quando completi un set**, a mano o con il Raccoglitore:
  - un avviso a schermo che non ferma il gioco ("Set completato: Mostri del Condominio!"), anche mentre stai rubando;
  - una riga nel resoconto serale (§5.5);
  - un timbro dorato **"COMPLETO"** sulla pagina del set nell'album.
- Dopo il cambio città l'Album resta (§12.5) e si continua: i set sono gli stessi (§7.1).

### 7.5 Leggendarie uniche
Cinque carte fuori dagli 11 set, che si trovano **solo nelle teche delle stanze segrete** (§3.10), una per stanza (decisioni con l'utente, 2027-01-02, #290). Non escono mai da bustine, tavoli, passanti o Vecchie edizioni.

| N. | Nome | Titolo | Frase buffa |
|---|---|---|---|
| 1 | Sgraffilauro | Copia Unica | In tutto il mondo ne esiste una copia sola. Ogni città ha la sua. |
| 2 | Tecamino | Sotto Vetro | Vive sotto vetro da trent'anni. Quando vuole un po' di privacy, ci alita sopra. |
| 3 | Serrabrax | dei Sette Lucchetti | Sette lucchetti e le chiavi introvabili. Nessuno ha il coraggio di dirgli che le ha in testa. |
| 4 | Zittibombo | in Punta di Piedi | Non fa il minimo rumore. L'allarme suona solo per fargli compagnia. |
| 5 | Fantorchio | dell'Uscita Sbagliata | Ha scavato tre anni per scappare dalla teca. È uscito in quella accanto. |

- **Aspetto:** stessa impaginazione delle altre, ma la carta è **color notte con nome, titolo e numero d'oro**, mentre una Leggendaria normale è tutta d'oro. Sigla **UNI**, numero su 5. Ogni illustrazione è una scena su misura.
- **Valore:** 250 €, come una Leggendaria del set base. È un trofeo, non un guadagno.
- **Cosa ci si fa:** è una carta come le altre. Si vende, si mette in un espositore o nell'Album; smistatori, Raccoglitore e vendita la trattano da Leggendaria. Il Duplicatore la fa passare senza copiarla.
- **Nell'Album** hanno una **pagina speciale** con cinque posti grandi. Compare solo quando ne hai una, nel mazzetto o nell'Album: prima non si sa che esistono. Non è un set: non dà timbro, avviso né traguardo, e non conta per completare gli 11.
- **Al cambio città** le teche della città nuova sono di nuovo piene, con le stesse cinque carte.

---

## 8. Economia di partenza (valori indicativi da bilanciare)

| Voce | Valore |
|---|---|
| Soldi iniziali | 0 € |
| Prezzo bustina set base | 4 € |
| Valore medio di una bustina aperta (set base) | ~4 € (molto variabile: a volte esce la Leggendaria) |
| Rivendita bustina sigillata (veicolo) | 1,6 € |
| Prezzo box set base (12 bustine) | 40 € |
| Rivendita box sigillato (veicolo) | 18 € |
| Primo sbustatore | 90 € con la sua scrivania (una tantum), ~150 € con baia, cassetta e nastri |
| Giornata 1 attesa | ~14–20 bustine rubate → ~55–80 € (più la Segreta garantita, §2.2) |
| Giornate 2–5 attese | ~20–24 bustine → ~80–95 € in media, molto variabili |
| Potenziamento più economico | 35 €, la Giacca (§2.2) |

Curva: costi dei potenziamenti esponenziali (`costo = base × 1,15^livello` per quelli a livelli), tipico degli incrementali. Non ci sono costi continui.

### 8.1 Bilanciamento: bustine rubate, spacchettamento, duplicatore e villa
Conti di riferimento per tarare i numeri; vanno verificati giocando.

**Valore di una bustina.** Valore medio di una bustina aperta del set base: ~4 €, varianti e Bustine d'oro comprese: in media quanto costa in negozio. Circa il **77% di quel valore sta nelle carte Ultra rare o superiori**, che escono in ~1 bustina su 8. Per gli altri set si moltiplica per il moltiplicatore del set (§7.1).

**I tre limiti al furto.** Quanto si ruba in un giorno dipende sempre dal più stretto di questi tre:
1. **tempo**: la durata della giornata (§3.2);
2. **capienza**: tasche + sacco dell'aspiratore, e quanto in fretta le svuoti (Scivolo, Corriere, Droni);
3. **scorta**: quante bustine ci sono nei negozi quel giorno (§3.7).

**Formula del bottino di una giornata:**

```
bottino del giorno = min( scorta totale della città ,
                          aspiratore/furti a mano            (limitati da tempo e capienza)
                        + Σ granate [ scorta rimasta × min(1, π·raggio² ÷ superficie) ]
                        + ladri × ritmo × durata giornata × (1 − prob. di essere beccati) )
```

**Basta l'aspiratore da solo?** No. A fine partita porta via ~2.000–2.700 bustine al giorno, mentre il retrobottega ne apre ~14.000. È lo strumento principale fino al retrobottega 5; dopo, la granata fa circa due terzi del bottino. Senza granata la villa arriva ~30 giorni dopo.

**Il simulatore.** Le tabelle qui sotto vengono da `tools/balance_sim`, che gioca la prima città giorno per giorno **con lo stesso `Run` del gioco**, senza scene e alla massima velocità: ruba, monta i macchinari, vende e compra con le stesse chiamate. Si rilancia dopo aver cambiato una leva:

```
godot --headless --path . -s res://tools/balance_sim/balance_sim.gd -- tutti partite=6 svelto
```

- **Che cosa è stimato:** tempi di cammino, bravura, sorveglianza e scelte d'acquisto (segnate STIMA in `sim_model.gd` e `sim_player.gd`), tarate sui prototipi: vanno ricontrollate giocando.
- **Che cosa non fa:** Album, aste, Radar, Raccoglitori, Alimentatori e fuga dalle guardie passo per passo (chi è beccato perde metà del giro). Le comodità contano solo come spesa e con un piccolo aiuto stimato.
- **`svelto`** non gioca gli ultimi giorni, quando non c'è più niente da comprare: li conta all'incasso medio dell'ultima settimana.
- Il primo simulatore (ramo `prototype/balance-sim`) usava le formule dello spec, non il gioco: da lì vengono ancora i conti sulla granata qui sopra, sul duplicatore qui sotto e le durate delle altre città (§9.8).

**Giocatore tipico, fase per fase** (prova quasi tutto un gruppo prima di espandere):

| Retrobottega | Giorni | Ore | Rubate al giorno | Aperte al giorno | Incasso al giorno |
|---|---|---|---|---|---|
| 1 | 1–5 | 0,5 | ~25–30 | tutte | ~80 € |
| 2 | 5–14 | 1,1 | ~30–50 | tutte | ~150–700 € |
| 3 | 14–26 | 1,9 | ~45–350 | ~45–350 | ~500–9.000 € |
| 4 | 26–38 | 2,2 | ~310–840 | ~310–750 | ~10.000–60.000 € |
| 5 | 38–63 | 4,4 | ~700–5.500 | ~700–5.500 | ~35.000 € – 1 M € |
| 6 | 63–100 | 7,3 | ~5.500–17.000 | ~5.500–16.500 | ~1–2,9 M € (~3,6 M € nei giorni di Fiera) |

**Villa (60 M €) verso il giorno 100, in circa 17 ore.** (Coi viaggi del veicolo accorciati, §5.2, il giocatore tipico ci arriva verso il giorno 95, in circa 16 ore: 3 partite. Le tabelle sono di prima.) Con fortuna o stile diversi (a metà classifica di 6 partite, tra parentesi la prima e l'ultima):

| Chi gioca | Villa (giorno) | Ore |
|---|---|---|
| Tipico | 100 (97–106) | ~17,5 |
| Bravo | 97 (94–100) | ~17 |
| Si fa beccare spesso | 110 (107–113) | ~19 |
| Compra tutto prima di espandere | 108 (103–110) | ~18,5 |
| Espande di corsa | 128 (122–131) | ~22 |
| **Compra invece di rubare** | 231 (201–235) | ~33,5 |

- **Il casinò** (§3.11) non fa arrivare prima alla villa. Simulato col giocatore tipico che dal retrobottega 5 punta ogni sera le sue 20 carte più care, una volta ciascuna e 10 secondi l'una (6 partite; a metà classifica, tra parentesi la prima e l'ultima): senza casinò giorno 92 (88–96) e ~16 ore, sempre sul rosso giorno 91 (88–97) e ~17,5 ore, sempre su un numero giorno 93 (88–95) e ~18 ore. I giorni sono gli stessi, a parte la fortuna; le ore in più sono quelle passate al tavolo. Si rilancia con `-- tipico roulette azzardo partite=6 svelto`.
- **Espandere di corsa** non è un trucco: si arriva presto al retrobottega 4 (giorno 21), poi ci si resta bloccati, e alla fine si va più piano.
- **Senza automazione le scrivanie si fermano:** ognuna riempie le sue due cassette con 40 bustine e aspetta la sera. Dal retrobottega 4–5 sono i Nastri al veicolo con la Centralina a far crescere l'incasso, più degli sbustatori.
- **Chi compra** comincia davvero quando ha il Carrello e la Parlantina al massimo (−30%, verso il giorno 13): prima il margine è così sottile che bastano pochi giorni sfortunati per restare al verde.
- **Gli ultimi ~19 giorni (~4 ore) l'incasso non cresce più**: tutto ciò che conta è comprato e si accumula per la villa. A 100 M € sarebbero ~31 giorni: per questo il prezzo è sceso.
- Dal retrobottega 4 si ruba **più** di quanto si riesca ad aprire. È voluto: il collo di bottiglia spinge a comprare il macchinario successivo, e l'eccesso resta nel deposito o si vende sigillato.

**Quanto rende il duplicatore.** Se gli mandi solo le carte Ultra rare o superiori, il guadagno extra è circa `probabilità × qualità × 77%` del valore delle carte:

| Duplicatore | Probabilità | Qualità copia | Valore extra |
|---|---|---|---|
| Appena comprato | 20% | 40% | +6% |
| A metà dei potenziamenti | 40% | 60% | +18% |
| Al massimo | 70% | 70% | **+38%** (circa +40% con l'Inchiostro olografico) |

**In pratica rende il 15–23%**, non il massimo teorico: anche al Mk3 i 3 duplicatori fanno 90 carte al minuto, poco più della metà delle Ultra rare o superiori che escono dalle linee. Conviene quindi mandargli prima Leggendarie e Segrete.

**Cosa abbassa i conti fatti a tavolino:** lo spazio per i nastri nel capannone (§6.1), la saturazione (§7.3), il veicolo (§5.2) e le Vecchie edizioni. Tutti e quattro sono già contati.

**Potenziamenti comodi ma che non aumentano l'incasso:** Mani veloci oltre il livello 2, Giacca oltre il 5, Guanti calamita, scarpe dopo l'aspiratore, Sciame e Drone cargo dopo la granata. Una volta comprato l'aspiratore il furto a mano conta poco: costano poco e si comprano per comodità.

**Leve per il bilanciamento** (tutte in risorse di dati, senza toccare il codice):
- `data/balance.tres`: villa ed espansioni, durata della giornata, aspiratore, granata, banda, corrieri, ritmi dei macchinari, duplicatore, veicoli, valore delle carte e moltiplicatori dei set, prezzi delle bustine, grossista, il tuo negozio.
- `data/shops/`: scorte e prezzi dei negozi. `data/upgrades/` e `data/machines/`: prezzi. `data/difficulty_curve.tres`: quanto è più dura ogni città.

### 8.2 I primi 20 giorni: tappe e listino
Prezzi dei livelli 1–3 del retrobottega, ricavati da una piccola simulazione (ritmo di furto del prototipo; tempi di viaggi e box stimati). Ricontrollati con il simulatore completo (§8.1): il retrobottega 4 resta al giorno 22–23, le tappe prima arrivano 1–3 giorni in anticipo perché una bustina vale ~4 € e non più 3,3. Va bene così. Col simulatore sul gioco vero (§8.1) le tappe stanno in questi giorni o uno dopo: retrobottega 3 al 14 (11–14), aspiratore al 17 (13–18), retrobottega 4 al 26 (22–27). Questo listino vale su ogni altro prezzo indicativo dello spec.

**Le tappe** (giocatore tipico; con bravura o fortuna 2–4 giorni prima, chi si fa beccare spesso fino a 6 dopo):

| Tappa | Giorno |
|---|---|
| Primo potenziamento | 1 |
| Guanti calamita | 3–4 |
| Retrobottega 2 e primo negozio di livello 2 | 5–6 |
| Primo sbustatore | 7 |
| Secondo negozio di livello 2 | 8 |
| Retrobottega 3 | 13–14 |
| Aspiratore | 15–16 |
| Primo negozio di livello 3 | 16–17 |
| Retrobottega 4 | 22–25 |

- **Il tempo per ogni espansione cresce:** circa 25 minuti per il retrobottega 2, poi circa 1 ora, 2 ore, 3 ore e mezza, 3 ore, e 7 ore e mezza dal 6 alla villa (§8.1).
- **Cosa fa salire l'incasso** è potenziare i negozi della strada: il primo di livello 2 lo porta da ~80 a ~180–220 € al giorno. Per questo costa meno del primo sbustatore, che fa risparmiare tempo ma quasi non aumenta l'incasso.
- **Il secondo giorno si guadagna meno del primo** (niente Segreta garantita): è accettato, senza altri aiuti nascosti.

**Retrobottega 1**

| Cosa | Prezzo |
|---|---|
| Giacca liv. 1 | 35 € |
| Mani veloci liv. 1 | 45 € |
| Scarpe da ginnastica | 50 € |
| Guanti calamita 3 m | 130 € |

**Retrobottega 2: 100 €**

| Cosa | Prezzo |
|---|---|
| Potenziare a liv. 2 un negozio della strada: 1°, 2°, 3°, 4° | 60, 150, 150, 300 € |
| Nuovo negozio: 3°, 4° | 150, 300 € |
| Baia di carico, cassetta carte, nastro | 30, 10, 2 € |
| Sbustatore con scrivania: 1°, 2° | 90, 140 € |
| Taglierino | 200 € |
| Giacca liv. 2, 3 | 90, 180 € |
| Mani veloci liv. 2 | 100 € |
| Scarpe da running, Scarpe silenziose | 150, 150 € |
| Guanti calamita 5 m | 350 € |
| Sveglia presto liv. 1, 2 | 120, 200 € |
| Mani da prestigiatore liv. 1 | 100 € |
| Occhiali 1, Radar 1 | 100, 200 € |
| Borsone | 250 € |
| Parlantina liv. 1, 2, 3 | 100, 250, 600 € |
| Carrello della spesa | 150 € |
| Monetina | 10 € l'una |
| Apri il bancone, Furgone | 200, 400 € |

**Retrobottega 3: 500 €**

| Cosa | Prezzo |
|---|---|
| Aspiratore | 600 € |
| Aspiratore: raggio 2,5 m, potenza 4/s, sacco +25 | 2.500, 3.000, 1.200 € |
| Potenziare a liv. 3 un negozio della strada, dal 1° al 6° | 500, 1.000, 1.800, 2.500, 3.500, 5.000 € |
| Nuovo negozio: 5°, 6° | 800, 1.200 € |
| Potenziare a liv. 2: 5°, 6° | 400, 500 € |
| Banda: 1°, 2° ladro | 1.500, 2.500 € |
| Corriere in bicicletta, in motorino | 1.000, 3.000 € |
| Sbustatore con scrivania: 3°, 4° | 440, 840 € |
| Guanti antiscivolo, Corso di formazione | 800, 2.000 € |
| Splitter o unione, nastro veloce | 30, 10 € |
| Smistatore per rarità, raccoglitore | 400, 200 € |
| Mani da prestigiatore liv. 2 (raffica) | 2.500 € |
| Giacca liv. 4, 5 | 600, 1.200 € |
| Mani veloci liv. 3 | 500 € |
| Scarpe da corsa professionali | 1.500 € |
| Sveglia presto liv. 3, 4 | 800, 1.200 € |
| Insegna luminosa, Camion, Contatti all'ingrosso liv. 1 | 1.200, 2.500, 1.000 € |
| Occhiali 2, Radar 2 | 800, 1.000 € |
| Faccia d'angelo, Grimaldello | 800, 1.000 € |
| Soffiata, Saldi del giovedì | 600, 400 € |
| Travestimento | 50 € l'uno |

**Retrobottega 4: 15.000 €.** Da qui in poi vale §8.3.

### 8.3 Listino dal livello 4 in poi
Prezzi usati dal simulatore (§8.1), da arrotondare e rifinire giocando. I prezzi di aspiratore, granata, veicoli e macchinari sono nelle loro tabelle (§3.8, §5.2, §6.3). "+15%" vuol dire che ogni acquisto uguale costa il 15% in più del precedente.

**Negozi della strada**

| Cosa | Prezzo |
|---|---|
| Nuovo negozio: 7°, 8° | 4.000, 6.000 € |
| Nuovo negozio: dal 9° al 14° | 15.000 €, poi +20% l'uno |
| Nuovo negozio: dal 15° al 20° | 100.000 €, poi +15% l'uno |
| Potenziare a liv. 2: 7°, 8°, dal 9° in poi | 700, 900, 1.500 € |
| Potenziare a liv. 3: 7°, 8°, dal 9° in poi | 6.000, 7.000, 9.000 € |
| Potenziare a liv. 4 | 8.000 €, poi +15% l'uno |
| Potenziare a liv. 5 | 100.000 €, poi +12% l'uno |
| Potenziare a liv. 6 (Megastore) | 600.000 €, poi +8% l'uno |
| Fiera | 1 M € |

**Potenziamenti**

| Cosa | Retrobottega 4 (15.000 €) | Retrobottega 5 (90.000 €) | Retrobottega 6 (4 M €) |
|---|---|---|---|
| Giacca | 3.000 € | 15.000 € | 60.000 € |
| Mani veloci | 2.000 € | 10.000 € | — |
| Guanti calamita 8 m | 6.000 € | — | — |
| Sveglia presto | 5.000, 8.000 € | 40.000, 60.000 € | 250.000, 350.000, 500.000, 700.000 € |
| Droni (§9.5.1) | 20.000 € | 120.000 € | 600.000 € |
| Ladri | 4.000 €, poi +35% l'uno | 20.000 €, poi +20% l'uno | 50.000 €, poi +10% l'uno |
| Banda addestrata | 20.000 € | 120.000 € | 300.000 € |
| Banda furtiva | 10.000 € | — | 150.000 € |
| Capobanda | — | — | 400.000 € |
| Sbustatore con scrivania: 5°, 6°, 7° | 1.540, 2.540, 4.040 € | — | — |
| Macchinetta del caffè | 8.000 € | — | — |
| Mani da prestigiatore | 12.000 € | 60.000 € | — |
| Bracci Mk2, Mk3 | — | 100.000, 250.000 € | — |
| Duplicatore: probabilità | 15.000, 30.000 € | 90.000, 200.000 € | 900.000 € |
| Duplicatore: qualità | 20.000, 40.000 € | — | 900.000 € |
| Duplicatore: velocità | — | 80.000 € | 500.000 € |
| Contatti all'ingrosso | 20.000 € | 150.000 € | 1,2 M € |
| Il tuo negozio: livelli 3, 4, 5 | 15.000 € | 120.000 € | 300.000 € |
| Tutto lo scaffale (§3.5) | 10.000 € | — | — |
| Catalogo online | 5.000 € | — | — |
| Occhiali 3 | 7.000 € | — | — |
| Scontrino falso | 8.000 € | — | — |
| Radar 3, 4, 5 | 9.000 € | 50.000 € | 500.000 € |
| Inchiostro olografico | — | 100.000 € | — |
| Secondo veicolo (§5.2) | — | 150.000 € | — |

**Le comodità** sono le ultime 6 righe della tabella: in tutto 29.000 € di cose nuove al livello 4, 300.000 € al 5 e 500.000 € al 6. Nel simulatore contano come spesa che non aumenta l'incasso, al massimo il 12% di ogni giornata: quelle del livello 4 si finiscono di comprare in ~11 giorni su ~18 e la villa arriva verso il giorno 94 (tra 90 e 98), come nelle stime di §8.1. Con prezzi doppi arriva al 98, quindi alzarli non cambia la partita. Il giorno 98 che lo spec usa come riferimento (§8.1) e questo 94 sono la stessa partita, dentro la forbice 91–100. Quanto aiutano davvero non è simulato: va visto giocando.

**Livelli infiniti (retrobottega 7 in poi).** L'espansione al 7 costa 20 M €, quindi riguardano quasi solo chi continua a giocare dopo la villa. Ogni livello costa **×1,5** il precedente; non sono simulati.

| Cosa | Primo livello | Effetto per livello |
|---|---|---|
| Scarpe a razzo +1… | 60.000 € | +5% di velocità |
| Droni +1… | 900.000 € | +1 drone, −10% di tempo |
| Overclock (si compra con un braccio o una linea) | 2 M € | +10% di velocità a bracci e linee |

Fanno eccezione Astronave +1 (×3 a livello, §5.2) e Capannone +1 (×5 a livello, §6.1).

---

## 9. Potenziamenti

Tutti i potenziamenti si comprano **una volta** (o un livello alla volta) e restano per sempre, fino al cambio città (§9.8).

### 9.0 Ordine di sblocco
**Il livello del retrobottega sblocca tutto**, non solo i macchinari: ogni espansione (§6.1) apre un nuovo **gruppo** di potenziamenti, gadget, veicoli e aiuti in strada (Banda, Corriere e Droni). I livelli seguono le fasi del bilanciamento (§8.1).

- **Dentro un gruppo si compra nell'ordine che si vuole**, e i gruppi vecchi restano sempre comprabili. Valgono solo i requisiti ovvi: un livello alla volta, e per potenziare una cosa bisogna averla.
- **Per espandere bastano i soldi:** non serve aver comprato il resto del gruppo. Chi corre avanti apre poche bustine e se ne accorge da solo.
- **Cosa si vede:** le schede Potenziamenti e Ferramenta del tablet mostrano i gruppi sbloccati e il **prossimo**, con lucchetto, nome e requisito. Più avanti niente: granata, UFO e linea automatica restano sorprese.
- **Il prossimo obiettivo:** l'espansione del retrobottega sta **sempre in cima al menu**, con una barra che mostra quanto manca, accanto a quella della villa.
- **Dopo il cambio città** si riparte dal livello 1 con lo stesso ordine; i bonus di Notorietà possono dare in anticipo un singolo pezzo, mai un'espansione (§9.8).

Ogni riga si aggiunge alle precedenti:

| Retrobottega | Furto | Magazzino | Vendita |
|---|---|---|---|
| **1** Stanzetta | Giacca con tasche interne, Scarpe da ginnastica, Mani veloci, **Guanti calamita** (3 m) | — | pickup (di partenza) |
| **2** Stanza | Guanti calamita 5 m, Scarpe da running, Scarpe silenziose, Occhiali 1, Radar 1, Borsone, Monetina, Parlantina, Carrello della spesa | nastri, baia di carico, cassetta carte, sbustatori con la loro scrivania, Taglierino, Mani da prestigiatore 1 | Furgone, **Apri il bancone** |
| **3** Piccolo magazzino | **Aspiratore**, **Banda**, **Corriere** (bicicletta e motorino), Scarpe da corsa professionali, Occhiali 2, Radar 2, Faccia d'angelo, Grimaldello, Soffiata, Travestimento, Saldi del giovedì | splitter e unione, nastri veloci, smistatore per rarità, raccoglitore, Guanti antiscivolo, Corso di formazione, Mani da prestigiatore 2 (raffica) | Camion, Insegna luminosa, Contatti all'ingrosso |
| **4** Magazzino | **Granata**, **Drone**, Guanti calamita 8 m, Scarpe con le molle, Occhiali 3, Radar 3, Scontrino falso, Bocchettone largo, Tutto lo scaffale | smistatore programmabile, nastro al veicolo, alimentatore espositori, Centralina, **duplicatore**, Macchinetta del caffè, Mani da prestigiatore 3, Catalogo online | Tir, Scaffale sigillati |
| **5** Grande magazzino (apre una nuova via) | Sciame di 2 droni, Risucchio potenziato, Scarpe a razzo, Radar 4 | **bracci meccanici** fino a Mk3, nastri express, Inchiostro olografico, Mani da prestigiatore 4 | Elicottero, Secondo veicolo, Arredo di lusso |
| **6** Capannone (apre un'altra nuova via) | Drone cargo, Capobanda, Radar 5 | **linea di spacchettamento automatica** | UFO, Astronave, Boutique |
| **7+** Capannone +1… | livelli infiniti (Scarpe a razzo +1, droni +1) | Overclock | Astronave +1… |

**Fin dove si potenzia** ciò che ha tanti livelli, a seconda del retrobottega:

| | Liv. 1 | Liv. 2 | Liv. 3 | Liv. 4 | Liv. 5 | Liv. 6 |
|---|---|---|---|---|---|---|
| Numero massimo di negozi | 2 | 4 | 6 | 8 | 14 | 20 |
| Livello massimo di un negozio | 1 | 2 | 3 | 4 | 5 | 6 |
| Durata della giornata (Sveglia presto) | 4 min | 5 min | 6 min | 7 min | 8 min | 10 min |
| Giacca con tasche interne (+2 tasche) | liv. 1 | liv. 3 | liv. 5 | liv. 6 | liv. 7 | liv. 8 |
| Mani veloci (−15% di tempo) | liv. 1 | liv. 2 | liv. 3 | liv. 4 | liv. 5 | liv. 5 |
| Contatti all'ingrosso (+5%) | — | — | liv. 1 | liv. 2 | liv. 3 | liv. 4 |
| Aspiratore: raggio | — | — | 2,5 m | 4 m | 6 m | 9 m |
| Aspiratore: potenza | — | — | 4/s | 8/s | 15/s | 15/s |
| Aspiratore: sacco | — | — | +25 | +60 | +150 | +400 |
| Aspiratore: silenziatore | — | — | — | ×2 | ×2 | ×1,5 |
| Banda: ladri | — | — | 2 | 6 | 12 | 20 |
| Banda: ritmo (bustine/min) | — | — | 3 | 6 | 10 | 15 |
| Banda: probabilità di essere beccati | — | — | 20% | 10% | 10% | 5% |
| Granata: raggio | — | — | — | 8 m | 12 m | 18 m |
| Granata: cariche | — | — | — | 3 | 5 | 12 |
| Granata silenziosa | — | — | — | liv. 1 | liv. 3 | liv. 4 |
| Duplicatore: probabilità | — | — | — | 40% | 60% | 70% |
| Duplicatore: qualità della copia | — | — | — | 60% | 60% | 70% |
| Duplicatore: velocità | — | — | — | Mk1 | Mk2 | Mk3 |

Al massimo la Giacca porta a 20 tasche, Mani veloci abbassa il furto da 0,8 a ~0,35 s e i Contatti danno +20% dal grossista. I prezzi dei gruppi 1–3 sono in §8.2. I tetti della tabella sono stati provati con il simulatore (§8.1).

#### Il tablet: dove si compra tutto
Tutto ciò che si compra la sera passa da un solo oggetto, il **tablet** dei Pezzi da montare: tre schede, **I miei pezzi** (§6.1), **Ferramenta** (§6.3) e **Potenziamenti**. La sera **Tab** lo tira fuori sulla destra dello schermo, il mondo resta visibile e puoi camminare; Tab o Esc lo rimettono via.

- **La sera lo hai in mano:** si apre e si compra ovunque ti trovi, anche in strada, e il gancio nel retrobottega è vuoto.
- **Di giorno è appeso al muro del retrobottega**, tra la Bacheca e il leggio, nello stesso punto a ogni livello. Guardandolo, **E** lo apre in sola lettura: prezzi, livelli e barre si vedono, in cima c'è "Di giorno si guarda soltanto: si compra la sera" e i prezzi non si possono premere. L'orologio non si ferma; se ti allontani di più di 3 m torna sul gancio. Altrove Tab non lo apre: un post-it dice "Il tablet è appeso nel retrobottega: si compra la sera".
- **In cima, sempre:** i soldi, la barra della prossima espansione con il pulsante **Espandi** e la barra della villa con la percentuale.
- **Una lista sola, dal meno caro**, divisa in sezioni:
  1. **Mai viste prima** (in giallo): solo le cose del tutto nuove portate dall'ultima espansione. Dopo aver chiuso il tablet la sera vanno al loro posto nella lista.
  2. **Te li puoi permettere**.
  3. **Ci stai arrivando**: sotto ogni riga una barretta mostra quanta parte del prezzo hai già.
  4. **Arriva col retrobottega N**: solo i nomi, in grigio, di ciò che porta la prossima espansione.
  5. **Al massimo**: chiusa, con il numero di voci; si apre con un clic.
- **I livelli in più di cose già in lista** non vanno tra le "Mai viste prima": stanno al loro posto per prezzo con l'etichetta **NUOVO**, che sparisce insieme a quella sezione.
- **Filtri:** Tutti, **Tu**, **Gadget**, **Strada**, **Banda**, **Magazzino**, **Vendita**, ognuno con il suo colore.
- **I prezzi** stanno nei dati di ogni potenziamento, livello per livello, come nei listini di §8.2 e §8.3; dove il listino di una voce finisce, ogni livello in più costa **base × 1,15^livello** (la base è il prezzo del primo livello).
- **Ogni riga:** nome, effetto in breve, cosa dà il prossimo livello e prezzo, che è il pulsante per comprare (verde se bastano i soldi, grigio se no). I livelli sono **tacchette**: gialle comprate, grigie comprabili, spente quelle del prossimo retrobottega; oltre 8 tacchette diventano "6 di 12". Niente conferma, tranne per la villa.
- **Al massimo:** una voce finita dice "Al massimo", una ferma per il retrobottega "Continua col retrobottega N" se riprende col prossimo, altrimenti "Al massimo per ora".
- **Potenzia un negozio** è una riga sola ("da 14.000 €"): un clic la apre e mostra un pulsante per ogni negozio della strada, con livello e prezzo, e scegli quale.

### 9.1 Giocatore
| Potenziamento | Effetto |
|---|---|
| **Giacca con tasche interne** (livelli) | +2 slot tasca per livello |
| **Mani veloci** (livelli) | −15% tempo di furto per livello |
| **Guanti calamita** (livelli, §9.1.4) | rubi a distanza, una bustina alla volta |
| **Scarpe** (tier, §9.1.1) | +velocità di camminata e corsa |
| **Radar delle rare** (livelli, §9.1.2) | probabilità che una bustina contenga una carta di valore |
| **Occhiali speciali** (livelli, §9.1.3) | vedi i coni visivi |
| **Aspiratore** (raggio, potenza, sacco, silenziatore, bocchettone largo) | aspira le bustine davanti a te; il sacco si somma alle tasche (§3.8 A) |
| **Granata risucchiatutto** (raggio, cariche, risucchio potenziato, silenziosa a livelli) | risucchia bustine e box nel raggio e li manda allo Scivolo; più è silenziosa, meno dipendenti la sentono (§3.8 B) |
| **Scarpe silenziose** | il sospetto in periferia sale più lentamente (a metà) |
| **Faccia d'angelo** | il sospetto cala più in fretta (il doppio) |
| **Borsone** | nasconde 1 box (non conta come "in mano") |
| **Carrello della spesa** | trasporti fino a **10** oggetti fisici (da comprare o box) alla volta, tutti dello stesso negozio; al bancone si pagano insieme, vanno in tasca finché c'è posto e il resto resta nel carrello, che si svuota nello Scivolo con le tasche (e si perde come loro se non rientri in tempo); è ciò che rende sostenibile giocare comprando (§3.5) |
| **Monetina** (consumabile) | la lanci (**T**) dove guardi, fino a 10 m: i commessi entro 12 m si girano verso il rumore per 3 s |
| **Travestimento** (consumabile) | rientri in un negozio da cui sei stato cacciato, richiami azzerati (1 volta al giorno): "[E] Travestiti" sulla porta chiusa |
| **Grimaldello** | apri le vetrinette senza chiave (minigioco breve, rumoroso: tre colpi a tempo, quelli giusti si sentono a 4 m, quelli sbagliati a 12) |
| **Parlantina** (3 livelli) | −10% per livello sugli acquisti al bancone |
| **Tutto lo scaffale** | compri al bancone quante bustine e box vuoi in un colpo solo, consegnati allo Scivolo (§3.5) |
| **Scontrino falso** | se ti beccano in flagrante, 50% di chance di cavartela senza richiamo |

#### 9.1.1 Scarpe (si compra un tier alla volta, ognuno sostituisce il precedente)
| Tier | Scarpe | Velocità | Costo indicativo | Extra |
|---|---|---|---|---|
| 0 | Ciabatte (di partenza) | 100% | — | — |
| 1 | Scarpe da ginnastica | 115% | 50 € | — |
| 2 | Scarpe da running | 130% | 150 € | — |
| 3 | Scarpe da corsa professionali | 150% | 1.500 € | — |
| 4 | Scarpe con le molle | 175% | 8.000 € | piccolo salto extra (spinta 5,6 invece di 4,2) |
| 5 | Scarpe a razzo | 200% | 40.000 € | scia di fumo comica; un po' rumorose (+sospetto in periferia) |
| 6+ | Scarpe a razzo +1, +2… | +5% a livello | ×1,5 ogni livello | per il loop infinito |

Le **Scarpe silenziose** si combinano con tutti i tier (e compensano il rumore di quelle a razzo). Anche **accovacciarsi** spegne il rumore delle scarpe a razzo, finché si resta giù (§10.1).

#### 9.1.2 Radar delle rare
Il contenuto di ogni bustina viene deciso nel momento in cui compare sullo scaffale (con un seed). Il radar "legge" quel contenuto e mostra una **probabilità**, non una certezza (c'è sempre un margine d'errore, così resta un azzardo). "Carta di valore" vuol dire Ultra rara o meglio. La lettura parte da quanto vale davvero la bustina (dalla carta migliore: ~10% senza rare, 25% con una rara, 70–90% con un'Ultra rara, una Segreta o una Leggendaria, 95% per la Bustina d'oro) e ci aggiunge un errore entro il margine del livello, sempre lo stesso per quella bustina; non dice mai 0% né 100%.

| Livello | Dove funziona | Cosa mostra |
|---|---|---|
| 1 | nel retrobottega, sul deposito | fascia: Bassa / Media / Alta (errore ±25%) |
| 2 | nel retrobottega | percentuale (es. "Carta di valore: 34%", errore ±15%) |
| 3 | **anche nei negozi**, quando miri una bustina | percentuale, errore ±10% |
| 4 | nei negozi | percentuale, errore ±10%, e dice qual è la bustina migliore di ogni scaffale |
| 5 | ovunque | percentuale, errore ±5%, e la rarità più alta probabile ("forse una Segreta!") |

Uso tipico: le bustine con probabilità bassa le vendi sigillate col veicolo, quelle alte le apri. Nei negozi scegli quale bustina rubare o comprare. Con aspiratore e granata conta poco, perché prendi tutto; è **più utile a chi gioca comprando** (§3.5), che paga ogni bustina: gli serve per scegliere quelle da mettere nel Carrello. La schermata di Tutto lo scaffale non mostra nulla del Radar, perché lì si sceglie solo quante bustine prendere, non quali.

#### 9.1.3 Occhiali speciali
All'inizio i coni visivi sono invisibili (§4.1). Gli occhiali si attivano/disattivano con **V**. **Muri e scaffali bloccano i coni anche negli occhiali**: dove l'NPC non vede, non vedi nemmeno il suo cono.

| Livello | Cosa vedi |
|---|---|
| 1 | il cono diretto (rosso) dei **commessi** |
| 2 | anche la **periferia** (gialla) dei commessi |
| 3 | anche i coni di **controllori e telecamere** |

#### 9.1.4 Guanti calamita
Il primo gadget: miri una bustina lontana, tieni premuto **E** come sempre e quella vola da te, in tasca.

| Livello | Distanza | Retrobottega richiesto |
|---|---|---|
| 1 | 3 m | 1 |
| 2 | 5 m | 2 |
| 3 | 8 m | 4 |

- **Una bustina alla volta**, con la stessa durata del furto a mano: Mani veloci vale anche qui.
- **Silenziosi:** valgono le stesse regole del furto a mano, con coni, grazia e richiami (§4). L'aspiratore prende molto di più ma fa rumore, quindi i guanti restano utili nei negozi sorvegliati.
- **Prezzo:** 130 € il primo livello, 350 € il secondo. La prima sera si vedono già nel menu ma costano troppo: si comprano verso il terzo o quarto giorno, dopo aver imparato a rubare da vicino.

### 9.2 Veicolo di vendita
| Potenziamento | Effetto |
|---|---|
| **Veicolo successivo** (scala a tier, §5.2) | pickup → furgone → camion → tir → elicottero → UFO → astronave |
| **Secondo veicolo** | un gemello del tuo, che migliora insieme a lui: uno parte mentre l'altro è in viaggio (§5.2) |
| **Contatti all'ingrosso** (livelli) | +5% sul prezzo del grossista per livello |
| **Centralina di spedizione** | macchinario della Ferramenta: vendita automatica (§5.3) |

### 9.3 Giornata e strada
| Potenziamento | Effetto |
|---|---|
| **Sveglia presto** (12 livelli) | +30 s alla durata della giornata: da 4 a 10 minuti |
| **Saldi del giovedì** | il giovedì (§3.2) i prezzi d'acquisto al bancone sono −30%; si somma alla Parlantina (fino a −60%) |
| **Soffiata** | a inizio giornata sai dove è nascosta la chiave di un negozio |
| **Catalogo online** | compri i macchinari della Ferramenta ovunque, dalla scheda Ferramenta del tablet |

### 9.4 Negozi e città
| Potenziamento | Effetto |
|---|---|
| **Nuovo negozio** | aggiunge un negozio alla strada (livello 1). Al massimo 2, 4, 6, 8, 14 e 20 negozi ai livelli 1–6 del retrobottega |
| **Potenzia negozio X** (uno per volta, fino al livello 6 Megastore, **mai oltre il livello del retrobottega**) | +livello: negozio più grande, set più costosi, più bustine e box (§3.7), **più sicurezza** (§4.4) |
| **Negozio speciale: Fiera** | evento settimanale con 2 set esclusivi che si alternano (§7.1) e sorveglianza altissima; dal livello 6 del retrobottega |

**Le nuove vie non si comprano.** Con 8 negozi la prima strada è piena: le espansioni ai retrobottega 5 e 6 aprono ciascuna una **nuova via**, gratis e **a sorpresa** (il tablet non la annuncia). Sono due traverse con 6 lotti ciascuna e un tema solo estetico: la **Via delle fumetterie** (retrobottega 5) e la **Galleria** (retrobottega 6), con in fondo la piazza della Fiera (§3.1). Si pagano solo i negozi che ci aggiungi.

**I nomi dei negozi.** Ogni negozio ha un nome fisso, preso in ordine da una lista di 10, sempre la stessa: Il Mazzo, Carte & Co., Pianeta Carte, Jolly Carte, Il Collezionista, Mondo Figurine, Carta Vincente, Asso Pigliatutto, Il Doppione, Bottega delle Carte. L'11° negozio riprende dal primo nome: con più di 10 negozi i nomi si ripetono, e va bene così. Sono nomi propri e non si traducono. Li usa il resoconto serale ("Cacciato da Il Mazzo", §5.5).

### 9.5 Banda e trasporto (aiuti in strada, una tantum)
Due cose separate, che lavorano da sole senza che tu le chiami; nel tablet stanno nel filtro **Banda**.

| Aiuto | Effetto |
|---|---|
| **La Banda** | **ladri** che rubano da soli nei negozi aperti; si potenzia con Assumi ladro, Banda addestrata, Banda furtiva e Capobanda (§3.8 C) |
| **Corriere → Droni** | una sola scala di trasporto: ti aspettano fuori dal negozio, gli consegni tasche e sacco con [E] e li portano allo Scivolo (§9.5.1) |

Non ci sono complici da chiamare: Palo, Hacker e Compratore sono stati tolti (forse ritorneranno dopo la prima versione).

#### 9.5.1 Corriere e Droni (scala a tier)
Servono a non dover tornare al tuo negozio ogni volta che hai le tasche piene. Corriere e droni sono **una sola scala**: salendo di tier portano più roba e fanno prima. I **droni ti seguono per strada** e aspettano fuori dalla porta; **bicicletta e motorino stanno fermi davanti al tuo negozio** e, quando entri in un negozio, vengono a mettersi lì davanti, e così via al negozio dopo. Nessuno si chiama con un tasto e nessuno **entra nei negozi**. Quando esci miri uno di loro e premi **"[E] Consegna il carico"**, come allo Scivolo: decidi tu quando farlo partire.

| Tier | Nome | Come funziona | Capienza per viaggio | Tempo di andata/ritorno |
|---|---|---|---|---|
| 1 | **Corriere** in bicicletta | sta fermo davanti al tuo negozio e viene davanti a quello in cui entri; quando esci gli consegni tasche e sacco con [E] e torna allo Scivolo | tasche + 1 box | 75 s (cooldown) |
| 2 | Corriere in motorino | come sopra, più veloce | tasche + 2 box | 45 s |
| 3 | **Drone** | ti segue in volo e aspetta fuori; stessa consegna, ma vola allo Scivolo | tasche + 1 box | 20 s |
| 4 | Sciame di 2 droni | due droni a turno: mentre uno torna, l'altro è già disponibile | tasche + 2 box ciascuno | 15 s |
| 5 | Drone cargo | sollevano anche i box più grossi; 3 droni | tasche + 4 box ciascuno | 10 s |
| 6+ | +1 drone, +velocità (900.000 €, poi ×1,5 a livello) | — | — | −10% a livello |

**Come funziona in pratica:**
- **Quando si consegna:** per strada, con qualcosa addosso, a chi è lì con te; da dentro un negozio no. Lavorano di giorno e nei 30 s per rientrare; la sera non ci sono, e la mattina dopo sono tutti pronti.
- **Cosa prendono:** tutte le bustine di tasche e sacco e quelle pagate nel Carrello, più i box fino alla capienza (prima quelli in vista, che ti rallentano, poi Borsone e sacco). I box che avanzano restano a te: puoi darli a un altro drone.
- **La merce entra subito nel Deposito** e conta tra le bustine portate a casa; il tempo di andata e ritorno dice solo quando quel corriere è di nuovo disponibile. Se sono tutti in viaggio, accanto alle tasche si legge tra quanto torna il primo.
- **Livelli infiniti:** dal retrobottega 7, dal quarto drone in poi, con la capienza del Drone cargo.

### 9.6 Retrobottega / magazzino
I **macchinari** si comprano alla Ferramenta (§6.3); qui ci sono i potenziamenti.

| Potenziamento | Effetto |
|---|---|
| **Espandi retrobottega** (livelli, §6.1) | più spazio, sblocca nuovi macchinari |
| **Assumi sbustatore** (ognuno costa di più) | +1 dipendente, senza stipendio, con la sua scrivania da montare (§6.5) |
| **Mani da prestigiatore** (4 livelli, §6.2) | apri più in fretta al banco; liv. 2 sblocca la raffica, liv. 3 e 4 aprono 3 e 5 bustine insieme |
| **Velocità sbustatori** (scala qui sotto) | gli sbustatori aprono più bustine al minuto |
| **Bracci meccanici Mk2, Mk3** | potenziano tutti i bracci già piazzati |
| **Duplicatore: probabilità** (livelli) | 20% → 70% di probabilità di copia (§6.8) |
| **Duplicatore: qualità della copia** (livelli) | la copia vale dal 40% al 70% dell'originale |
| **Duplicatore: velocità** (Mk2, Mk3) | da 6 a 15 e 30 carte/min per duplicatore |
| **Inchiostro olografico** | le copie mantengono la variante |

**Scala "Velocità sbustatori"** (vale per tutti gli sbustatori; i tier si comprano in ordine). Sono semplici potenziamenti di velocità con un nome e un'icona buffi, così sono più riconoscibili di "Velocità +1":

| Tier | Nome | Perché sono più veloci | Bustine/min per scrivania |
|---|---|---|---|
| 0 | Mani nude | strappano la bustina coi denti | 4 |
| 1 | Taglierino | aprono la bustina con un taglio netto | 6 |
| 2 | Guanti antiscivolo | prendono le carte senza farle cadere | 8 |
| 3 | Corso di formazione | hanno imparato la tecnica giusta | 11 |
| 4 | Macchinetta del caffè | sono più svegli e lavorano più in fretta (comprata una volta, nessun costo continuo) | 15 |

**Scala "Bracci meccanici"** (il braccio si compra alla Ferramenta; i potenziamenti valgono per tutti i bracci):

| Tier | Nome | Bustine/min per braccio |
|---|---|---|
| Mk1 | Braccio meccanico | 25 |
| Mk2 | Braccio meccanico Mk2 | 40 |
| Mk3 | Braccio meccanico Mk3 (doppio braccio) | 60 |
| — | **Linea di spacchettamento automatica** (macchinario a parte, 3×5, §6.5) | 300 |
| +1… | Overclock (bracci e linee; 2 M €, poi ×1,5 a livello) | +10% a livello |

### 9.7 Il tuo negozio (vendita ai clienti)
Un'unica scala, un livello alla volta; i numeri di ogni livello sono in §5.4.

Ogni livello chiede un'espansione del retrobottega: il livello 1 si sblocca con il retrobottega 2, il 5 con il 6 (§9.0).

| Livello | Potenziamento | Effetto |
|---|---|---|
| 1 | **Apri il bancone** | apre il negozio ai clienti, solo di giorno; include il **tuo commesso** e 2 espositori |
| 2 | **Insegna luminosa** | più espositori e clienti; sblocca l'Influencer |
| 3 | **Scaffale sigillati** | più espositori e clienti; si vendono anche bustine e box |
| 4 | **Arredo di lusso** | più espositori e clienti; sblocca il Riccone |
| 5 | **Boutique** | 12 espositori, 20 clienti al minuto |

### 9.8 Meta-progressione (prestigio) — per il loop infinito
- **"Cambia città"**: si sblocca dopo aver comprato l'obiettivo finale della città (§2.1). Ricominci in una nuova città (si azzerano negozi, soldi, magazzino, potenziamenti) guadagnando **Notorietà**.
- Ogni città ha un tema; gli 11 set sono gli stessi ovunque (§7.1) e l'Album continua.
- Si riparte sempre dal retrobottega 1, con lo stesso ordine di sblocco (§9.0). I bonus possono dare in anticipo un singolo pezzo, mai un'espansione.
- **Ogni città è più dura ma più breve:** circa 17 ore la prima, poi ~10, ~9, ~9 e ~7 dalla 5ª in poi.

#### Difficoltà crescente (con tetto a 3)
Il **livello di difficoltà** è:

`d = min(numero_città_cambiate, 3)`

La difficoltà sale alla 1ª, 2ª e 3ª ripartenza; **dalla 4ª in poi resta uguale alla 3ª**.

| Cosa cambia | Formula | d = 0 (prima città) | d = 1 | d = 2 | d = 3 (massimo) |
|---|---|---|---|---|---|
| Costo di tutti i potenziamenti e dell'obiettivo finale | `× 1,5^d` | ×1 | ×1,5 | ×2,25 | ×3,38 |
| Ricavo di vendita (veicolo e clienti) | `× 0,85^d` | ×1 | ×0,85 | ×0,72 | ×0,61 |
| Velocità di crescita del sospetto | `× (1 + 0,2·d)` | ×1 | ×1,2 | ×1,4 | ×1,6 |
| Raggio dei coni visivi | `× (1 + 0,1·d)` | ×1 | ×1,1 | ×1,2 | ×1,3 |
| **Notorietà guadagnata** (ricompensa) | `× (1 + 0,5·d)` | ×1 | ×1,5 | ×2 | ×2,5 |

Tutti i moltiplicatori stanno in un'unica risorsa di dati (`DifficultyCurve`), così si bilanciano senza toccare il codice.

#### Quanta Notorietà si guadagna
`Notorietà = 10 × (1 + 0,5·d) × bonus_velocità`, dove `d` è la difficoltà della città **appena finita**.

È una quantità fissa per aver comprato l'obiettivo finale: **restare a fare soldi dopo l'acquisto non dà niente in più**. Il bonus velocità conta il giorno in cui lo compri; chi è lento non perde nulla.

| Città finita | Base | Con +20% | Con +40% | +20% entro il giorno | +40% entro il giorno |
|---|---|---|---|---|---|
| 1ª | 10 | 12 | 14 | 100 | 85 |
| 2ª | 15 | 18 | 21 | 60 | 50 |
| 3ª | 20 | 24 | 28 | 50 | 40 |
| 4ª | 25 | 30 | 35 | 50 | 40 |
| 5ª e successive | 25 | 30 | 35 | 40 | 32 |

Nella prima città le soglie si scoprono solo nella schermata delle statistiche (§2.1); dalla seconda in poi si vedono sempre.

#### Il moltiplicatore delle carte (automatico)
`valore delle carte × min(12, 1 + 0,15 × Notorietà guadagnata in tutta la partita)`

- **Arriva da solo e spendere non lo abbassa:** conta la Notorietà guadagnata, non quella rimasta. È l'unico bonus che cambia davvero la durata di una città, quindi non deve essere una scelta che si può sbagliare.
- Senza bonus velocità vale ×2,5 nella 2ª città, ×4,75 nella 3ª, ×7,75 nella 4ª, ×11,5 nella 5ª e poi il massimo, **×12**. Senza tetto, all'8ª città una partita durerebbe circa 3 ore.
- **I prezzi nei negozi lo seguono:** `prezzo della prima città × 0,85^d × moltiplicatore`. Una bustina da 4 € ne costa circa 8,50 nella 2ª città e 14 nella 3ª. Il grossista paga le sigillate sempre il 40% (box 45%) di quel prezzo, **senza applicare di nuovo lo 0,85**. Così comprare e rivendere chiuso è sempre in perdita, e giocare comprando resta circa il doppio più lungo che rubare, come nella prima città.

#### Cosa compra la Notorietà
Ogni bonus si compra una volta (o un livello alla volta) e vale **per tutte le città successive, dal primo giorno**. Non esistono bonus sul valore delle carte.

| Bonus | Effetto | Prezzo |
|---|---|---|
| **Valigetta** (2 livelli) | parti con 1.000 €, poi 5.000 € | 3, 6 |
| **Fodera doppia** (2 livelli) | +2 tasche per livello, oltre il massimo della Giacca | 2, 4 |
| **Sveglia del nonno** (2 livelli) | hai già i primi due livelli di Sveglia presto | 3, 6 |
| **Aspirapolvere della nonna** | hai già l'Aspiratore di livello 1 | 5 |
| **Corriere amico d'infanzia** | hai già il Corriere in bicicletta | 4 |
| **Cugino ladro** | hai già il primo ladro della Banda | 5 |
| **Dita allenate** | hai già Mani da prestigiatore 2 (raffica) | 4 |
| **Apprendista fedele** | uno sbustatore con la sua scrivania, appena hai il retrobottega 2 (nella Stanzetta non ci sta) | 2 |
| **Clienti affezionati** | hai già Apri il bancone | 4 |
| **Occhiali di famiglia** | hai già gli Occhiali 1 | 2 |
| **Catalogo in tasca** | hai già il Catalogo online | 2 |
| **Granata della buonanotte** | hai già la Granata di livello 1, una carica al giorno | 10 |
| **Statua** (senza limite) | la statuetta d'oro del giocatore cresce di mezzo metro a ogni acquisto; non serve a niente | 10 |

- **Dove sta la Statua**, a seconda di quante volte l'hai comprata:
  1. **1–3 acquisti (fino a 1,5 m):** statuetta nel locale davanti del tuo negozio, accanto alla Mensola dei trofei;
  2. **4–7 acquisti (fino a 3,5 m):** sul marciapiede davanti alla porta del tuo negozio;
  3. **dall'8° acquisto:** diventa un **monumento** in mezzo alla piazzetta all'inizio della strada (§3.1), con piedistallo e targa (fino ad allora lì c'è il piedistallo vuoto). Da quel momento **cresce senza limite**, mezzo metro ad acquisto. Diventare monumento sblocca il traguardo "Ego smisurato" (§2.4).

  È un bonus di Notorietà, quindi c'è in ogni città successiva, già della sua altezza.
- Tutti i bonus utili costano **62** in tutto: dopo il primo cambio se ne comprano 2–4, si hanno tutti verso la 5ª città. Poi resta la Statua.
- I livelli successivi di un pezzo avuto in anticipo si comprano con i soldi e seguono l'ordine normale (§9.0).
- La Valigetta si ferma a 5.000 €: con 25.000 € si salterebbe tutto l'inizio, arrivando al retrobottega 4 il primo giorno.
- **Si spende solo nella schermata del cambio città**, prima di arrivare nella nuova. I punti avanzati restano per il cambio dopo. Niente rimborsi.

#### La schermata del cambio città
- **Da dove si apre:** dalla scelta "Cambia città" dopo le statistiche del finale (§2.1). Chi ha scelto "Continua in questa città" cambia più tardi parlando di nuovo con l'**agente immobiliare al cancello**, **solo di sera** (di giorno non si salva, §12.5).
- **Aprirla non impegna a niente:** quattro fogli in stile Cartoleria, uno dopo l'altro, con un tasto per tornare indietro su ognuno e per chiudere tutto. Il **punto di non ritorno è solo il tasto "Parti"**, nell'ultimo foglio; fino a lì i bonus scelti si possono togliere. "Niente rimborsi" vale dopo la partenza.
- **1. Notorietà guadagnata:** stampata riga per riga come lo scontrino serale (§5.5): base 10, difficoltà (es. ×1,5), bonus velocità (es. "+20%: comprata al giorno 54, entro il 60"), totale. Sotto: punti avanzati dal cambio precedente, **punti da spendere**, e il nuovo moltiplicatore delle carte ("Le tue carte varranno ×2,5"), che arriva da solo.
- **2. Anteprima della nuova città:** nome e tema della città (§3.1), modellino dell'obiettivo finale con il suo prezzo, la difficoltà detta a parole ("Potenziamenti più cari ×1,5 · si vende a ×0,85 · commessi più svegli · coni visivi più lunghi") e le soglie del bonus velocità. **La città non si sceglie:** la prossima è una sola. Dalla 4ª in poi c'è scritto "Difficoltà massima: uguale alla città prima".
- **3. Bonus:** la stessa lista del menu dei potenziamenti (§9.0): dal meno caro, quelli già al massimo chiusi in fondo, la **Statua sempre per ultima**. Non si è obbligati a spendere e non ci sono avvisi per i punti avanzati.
- **4. Riepilogo e "Parti":** cosa perdi (negozi, soldi, magazzino, potenziamenti, macchinari) e cosa tieni (Notorietà e bonus, Bacheca e Polaroid, Album, Mensola dei trofei, Lavagnetta dei traguardi, Statua). Il tasto "Parti" è la conferma.
- **Il viaggio:** dopo "Parti", una cartina in stile Cartoleria con una linea tratteggiata da una città all'altra (~3 s, Spazio salta). Poi ci si sveglia la prima mattina nel nuovo negozio, retrobottega 1, con Bacheca, Album, Mensola dei trofei e Lavagnetta dei traguardi già al loro posto.
- **Se si esce a metà:** prima di "Parti" non è successo niente: al rientro sei dov'eri (statistiche del finale, o di sera in città) e le scelte dei bonus sono perse. A "Parti" si salva; chi esce durante il viaggio riprende dalla prima mattina della nuova città (§12.5).

#### Durate simulate
| Città | Lento (nessun bonus velocità) | +20% | +40% |
|---|---|---|---|
| 2ª | 10,7 ore, giorno 58 | 10,3 ore, giorno 56 | 8,7 ore, giorno 47 |
| 3ª | 10,1 ore, giorno 54 | 9 ore, giorno 48 | 7,9 ore, giorno 42 |
| 4ª | 10 ore, giorno 57 | 8,7 ore, giorno 49 | 7,6 ore, giorno 42 |
| 5ª e successive | ~6,9 ore, giorno 38–40 | 6,7 ore, giorno 38 | 6,7 ore, giorno 38 |

Chi compra invece di rubare impiega circa 22 ore nella 2ª, 3ª e 4ª città e 15 nella 5ª. Senza nessun bonus la 2ª città durerebbe 33 ore, la 3ª 56 e la 4ª non si finirebbe in 600 giorni. Sono stime del primo simulatore (§8.1), da rifare con quello nuovo: l'effetto della sorveglianza più severa è un'ipotesi, quindi soglie dei giorni e prezzi vanno rifiniti giocando.

---

## 10. HUD e interfaccia

### Aspetto: la Cartoleria
Tutte le schermate (HUD, tablet, resoconto serale, menu, pausa, impostazioni) hanno lo stesso aspetto, la **Cartoleria**: sembrano cose di carta del tuo negozio, attaccate con il nastro adesivo e scritte a mano. Prototipo: branch `prototype/ui-style`, cartella `prototypes/ui_style`.

- **Materiali:** carta color crema, post-it gialli, schede bianche, strisce di nastro adesivo semitrasparente; ogni pezzo è un po' storto e ha una piccola ombra. Il tablet resta un oggetto vero (§9.0), ma il suo schermo è un foglio a righe con il margine rosso.
- **Scrittura:** inchiostro scuro scritto a mano per quasi tutto; in rosso solo segni e timbri (croci, cerchi, sottolineature, "COMPRATO", "RECORD!"). Il resoconto serale usa un carattere da scontrino. I caratteri veri vanno scelti con licenza libera e con tutte le lettere delle 6 lingue (§11).
- **HUD di giorno:** orologio e soldi su un post-it in alto a sinistra; richiami come tre caselle barrate in rosso, con scritto "1 su 3"; minimappa disegnata a mano su una striscia di carta, negozi chiusi barrati; tasche come bustine di carta in basso; suggerimenti su un foglietto sotto il mirino con il tasto in un quadratino.
- **Comparsa:** quando si apre una schermata i pezzi cadono uno dopo l'altro, un po' storti, e si raddrizzano.
- **Numeri che cambiano:** il numero viene riscritto con un piccolo tremolio e accanto sale una scritta a mano ("+350 €" in verde, "−2.400 €" in rosso). Un acquisto mette un timbro rosso "COMPRATO" sulla riga; un record un timbro "RECORD!".
- **Mai un'informazione solo col colore** (§10.2): le croci, le parole e i timbri dicono la stessa cosa del rosso e del verde.
- **Caratteri:** tutti a licenza libera (SIL OFL) e inclusi nel gioco, con le lettere delle 6 lingue (§11): Patrick Hand per la scrittura a mano, tutta da `Cartoleria`; Courier Prime per lo scontrino; Barlow per le carte; Comic Neue, Pixelify Sans e Gelasio per le bustine. L'elenco è in `assets/fonts/README.md`.
- **Disposizione dell'HUD:** il post-it con giorno, ora e soldi in alto a sinistra; in alto a destra la minimappa e sotto il foglietto dei richiami; tasche in basso al centro; sotto l'orologio il foglietto del mazzetto, solo quando lo hai in mano (§7.4); se il Foglietto del primo giorno gli toglie il posto, sta accanto all'orologio.

**Fase giorno**
- Orologio della giornata e soldi (in alto)
- Tasche (in basso): un solo sacchetto, vuoto o con la bustina che spunta, e il numero accanto ("3/10"); oggetto in mano
- Prompt contestuali al centro: "[E] Ruba", "[E] Paga", "[E] Svuota tasche" ("[F] Prendi" resta nascosto, §3.5)
- Foglietto del primo giorno, in mano con J (§2.2)
- Richiami del negozio in cui ti trovi: tre caselle barrate in rosso ("1 su 3")
- Icona occhiali (attivi/disattivi) se posseduti
- Minimappa della strada con negozi aperti/chiusi

**Fase sera**
- Resoconto giornata: uno scontrino che si stampa riga per riga con i numeri che salgono; Spazio stampa tutto, poi lo strappa (§5.5)
- Tablet (Tab; di giorno si legge soltanto, dal gancio nel retrobottega): schede I miei pezzi, Ferramenta e Potenziamenti; in cima, sempre, la prossima espansione del retrobottega e la villa con le loro barre; potenziamenti in una lista sola dal meno caro, con filtri (§9.0)
- Banco da lavoro (strappo, scalata delle stelle, raffica: §6.2)
- Schermata di conferma partenza del veicolo, e pannello regole della Centralina
- Catalogo della Ferramenta: la scheda del tablet, al bancone o ovunque col Catalogo online (§6.3)
- Costruzione nel retrobottega in prima persona (griglia per terra intorno al mirino, anteprima verde/rossa), con i pezzi presi dal tablet (§6.1)
- Pannello dello Smistatore programmabile: tre cassette e gli adesivi da trascinarci sopra (§6.4)
- Album: pagina del set a sinistra, griglia del mazzetto a destra (§7.4)
- Bacheca in primo piano: 12 Polaroid da guardare, spostare e scambiare con la scatola (§2.3)
- Lavagnetta dei traguardi in primo piano, da scorrere (§2.4; si guarda anche di giorno)
- Impostazioni: Generale, Audio, Video, Controlli, Accessibilità (§10.2)

**Menu principale e pausa**
- Scelta della partita: 3 partite, ognuna con città, giorno, soldi, percentuale della villa e tempo di gioco (§12.5)
- Menu di pausa (Esc): "Ultimo salvataggio: 20 secondi fa", nessun tasto "Salva"; uscendo di giorno avvisa che la giornata ricomincerà da capo
- Menu principale: un quaderno a righe (Continua, Nuova partita, Impostazioni, Esci) e una scheda per partita. Una partita piena si continua o si cancella (con conferma); una vuota ha solo "Nuova partita". "Continua" prende la partita giocata per ultima, "Nuova partita" il primo posto libero.
- Dietro ai fogli del menu principale scorre un **video** della prima città tutta aperta, sotto una leggera velatura: 40 secondi, quattro riprese lente (strada con la villa in fondo, traversa dei fumetti, Galleria, dentro la Fiera) unite da dissolvenze, anche tra l'ultima e la prima. È registrato e non dal vivo perché costruire la città blocca il gioco circa 3,5 secondi (RX 6800 XT). Quando cambia la grafica della città si rifà con `tools/menu_video`. Nel video le insegne che cambiano con la lingua (villa e Fiera) sono senza scritta (#265).
- Il tempo di gioco è quello passato nella partita (i tick del `Run`, pausa esclusa); la percentuale della villa sono i soldi sul suo prezzo (60 milioni di €, §8.1).

### 10.1 Comandi
Tutti i comandi passano dalle azioni dell'**Input Map** di Godot, mai da tasti scritti nel codice: così si rimappano, e un controller si potrà aggiungere dopo la prima versione senza riscrivere niente.

| Azione | Tasto di default | Note |
|---|---|---|
| Camminare | WASD | |
| Guardarsi intorno | mouse | |
| Scatto | Shift (tieni premuto) | senza limite di tempo: non c'è stamina |
| Salto | Spazio | piccolo; più alto con le Scarpe con le molle |
| Accovacciarsi | C oppure Ctrl (tieni premuto) | vedi sotto |
| Interagire / Rubare | E (rubare: tieni premuto) | "[E] Ruba", "[E] Paga", "[E] Svuota tasche" (§3.5) |
| Afferrare per comprare | F | non compare mai a schermo (§3.5) |
| Aspiratore | clic destro (tieni premuto) | §3.8 |
| Granata risucchiatutto | G | §3.8 |
| Occhiali speciali | V | accesi/spenti (§9.1.3) |
| Monetina | T | la lanci dove guardi (§9.1) |
| Tablet | Tab | §9.0 |
| Foglietto | J | solo finché non è finito (§2.2) |
| Scorrere il mazzetto | rotella su / giù | §7.4; due azioni, le sole che accettano la rotella |
| Piazzare / stendere nastri | clic (nastri: tieni premuto) | §6.1 |
| Ruotare | R | in modalità costruzione (§6.1) |
| Rimettere via il pezzo in mano / uscire dalla modalità costruzione | Q | §6.1 |
| Smontare / staccare un adesivo | clic destro | smontare: solo in modalità costruzione (§6.1); adesivi: §6.4 |
| Raffica al banco da lavoro | Spazio (tieni premuto) | §6.2; al banco non si cammina, quindi non si scontra col salto |
| Apertura automatica al banco da lavoro | R | accesa/spenta, da seduti (§6.2); al banco non si costruisce, quindi non si scontra con Ruotare |
| Pausa | Esc | §12.5 |

**Accovacciarsi**
- Velocità al **50%**, niente scatto né salto.
- I coni cercano la testa del giocatore: da accovacciato sei nascosto anche dietro le cose basse (bancone, espositori, ceste), che in piedi non ti coprono (§4.1).
- Spegne il rumore delle **Scarpe a razzo** finché resti giù.
- Si può rubare anche da accovacciati.
- Il **Curioso** si insospettisce se ti vede accovacciato (+25%/s, come quando corri): un cliente vero non gira a carponi. Gli altri osservatori non ci fanno caso (§4.4).
- Non è nel Foglietto: come gli altri comandi di movimento, si scopre da soli.

**Rimappatura:** dalle opzioni (scheda Controlli, sotto la sensibilità del mouse) si cambia ogni tasto, anche con un pulsante del mouse: si clicca il tasto e si preme quello nuovo, Esc lascia tutto com'era; accovacciarsi ha due tasti, ognuno per conto suo. Un pulsante rimette i tasti di partenza. Valgono per tutte e 3 le partite. Se due azioni finiscono sullo stesso tasto il gioco lo segnala con ⚠ e il nome dell'altra, ma lo permette, tranne quando non si usano mai insieme (salto in strada e raffica al banco, ruotare e apertura automatica). I prompt a schermo e il Foglietto mostrano sempre il tasto attuale.

### 10.2 Opzioni e accessibilità
Le opzioni sono comuni alle 3 partite (§12.5).

| Scheda | Cosa contiene |
|---|---|
| **Generale** | lingua (§11), soglia della raffica e apertura automatica al banco (§6.2) |
| **Audio** | volume generale, musica, effetti, voci |
| **Video** | finestra / schermo intero, risoluzione, vsync, limite fps, qualità (bassa/media/alta; al primo avvio la sceglie la scheda video, vedi sotto), ombre (spente/ridotte/complete), campo visivo 70–100 |
| **Controlli** | sensibilità del mouse, asse Y invertito, rimappatura (§10.1) |
| **Accessibilità** | vedi sotto |

**Dove stanno:** un solo file `user://settings.cfg`, una sezione per scheda. Valori di partenza: volumi 80% / 70% / 100% / 100%, finestra 1280 × 720, vsync acceso, fps senza limite, qualità scelta dalla scheda video, ombre come la qualità, campo visivo 75°, sensibilità ×1, interfaccia 100%; la lingua è quella del sistema finché non la scegli. Un valore rovinato nel file torna al suo valore di partenza senza toccare gli altri. Nella sezione `keys` ci sono solo i comandi cambiati, in `hidden` quello che si ricorda senza mostrarlo (il suggerimento dell'apertura automatica già visto).

**Qualità di partenza** (#230): finché nel file non ce n'è una, la decide `VideoCard` dal nome e dal tipo della scheda video. Bassa per le schede integrate e quelle deboli (GTX 1050, 1060, 1650, RX 580), Media per quelle medie e per le dedicate che non riconosce (GTX 1070, 1660, RTX 2060, 3050), Alta per quelle potenti (RTX 2070, 3060, RX 6600 in su). Misurato su una GTX 1050 con `tools/city_bench`: 21–30 fps in Alta, 28–42 in Media, 67–91 in Bassa, e il limite è la scheda video; le altre schede sono messe in fila a stima. Una qualità già scritta nel file non cambia mai da sola.

**Ombre** (#232), una voce a parte dalla qualità: **spente** (né del sole né delle lampade), **ridotte** (le fanno mobili e palazzi, non chi si muove da solo: personaggi e teste delle telecamere, `MovingShadow`), **complete**. Finché non sono nel file partono come la qualità: Bassa spente, Media ridotte, Alta complete; cambiare la qualità dopo non le tocca. Servono perché una lampada ridisegna l'ombra di tutto il negozio, in sei direzioni, appena si muove qualcosa che fa ombra. In Bassa a 1080p su RX 6800 XT (`tools/city_bench`, giri alternati), complete → ridotte → spente: negozio di livello 6 da 9,1 a 5,3 a 4,6 ms e da 5.068 a 1.022 a 744 draw call; livello 3 da 6,8 a 6,3 a 5,3 ms; strada da 6,2 a 5,0 a 4,7 ms. Con le ombre spente il tetto non ferma più il sole, quindi al chiuso si spegne il sole.

**Mai solo colore** (regola fissa, non un'opzione): ogni informazione data da un colore ha anche una forma, così non serve una modalità per daltonici.
- Rarità: le stelle sulla carta (§7.2), anche sulle carte piccole di nastri, espositori e smistatore.
- Icone sopra gli NPC: "?" sospettoso, "??" indaga, "!" flagrante (§4.1).
- Coni degli Occhiali: periferia **tratteggiata**, cono diretto **pieno**.
- Anteprima di costruzione: ✓ o ✗ oltre a verde e rosso (§6.1).
- Ingresso e uscita dei macchinari: frecce di forma diversa oltre al colore.
- Cassette dello smistatore: un numero 1, 2, 3 oltre al colore dell'uscita (§6.4).
- Nastri: una, due o tre frecce alla volta per normale, veloce ed express (§6.1). Da vicino i macchinari mostrano il nome.
- Granata: il cerchio di dove arriva è pieno, quello di chi la sente è tratteggiato (§3.8).
- Grimaldello: la zona buona ha bordo e righe, un colpo sbagliato fa una ✗ (§9.1).
- Pulsanti del tablet: ✓ su quelli che si possono premere, oltre al verde (§9.0). L'ora dopo la campanella ha un "!" oltre al rosso.

**Opzioni di accessibilità**
- **Sottotitoli dei suoni** (spenti di default): una riga breve con la direzione, es. "◀ passi", "▲ Ah!", solo per i suoni che servono a giocare: passi, "Ah!" della grazia, chiavi del controllore, allarme, sirena, arrivo del Riccone e dell'Influencer. Non è un indicatore "ti vedono": dice solo quello che sentiresti.
- **Sottotitoli delle voci**, opzione separata.
- **Premi una volta invece di tenere premuto**, per ognuna di queste azioni: rubare, aspiratore, raffica, stendere nastri, scatto, accovacciarsi, mirare la granata, saltare le scene. Ognuna ha la sua voce. Nel furto, con l'opzione attiva, la grazia di 0,4 s (§4.1) si sfrutta premendo di nuovo per fermarsi.
- Oscillazione della testa camminando: sì/no.
- Scuotimento della camera (vortice, granata, cacciata), e della bustina che entra nelle tasche (§3.3): sì/no.
- Sfondo del menu principale animato (acceso di default): spento, resta un'immagine ferma.
- **Riduci i lampi**: flash delle Polaroid, chiusura a cerchio della cacciata, neon.
- Dimensione di testo e interfaccia: 100–150%. Un foglio che ingrandito non starebbe nella finestra si rimpicciolisce quanto basta; quello delle impostazioni scorre.
- Mirino sempre visibile (acceso di default); spento, compare solo sopra una cosa che si può usare.

**Niente opzione per rallentare il tempo:** la giornata da 4 minuti è il bilanciamento del gioco.

### 10.3 Suoni, musica e voci

**Voci: il borbottio.** Commessi, controllori e clienti non dicono parole vere: parlano con un **borbottio** di sillabe inventate, uguale in tutte le lingue, e con **interiezioni universali** ("Ah!", "Mh?", "EHI!"). Niente doppiaggio, quindi niente da tradurre a voce nelle 6 lingue (§11).
- Ogni carattere del commesso (Distratto, Curioso, Girovago, §4.4), il controllore e i clienti speciali avranno un **timbro proprio**, riconoscibile a orecchio. Per ora la voce è una sola, registrata da una persona vera, e cambia appena di tono da uno all'altro (`Babble`).
- Le poche frasi che contano (es. "Si chiude tra un minuto!", §2) compaiono anche scritte, tradotte con `tr()`; con i sottotitoli delle voci (§10.2) compare una riga anche per il borbottio.
- **Riccone** e **Influencer** (§5.4) si annunciano entrando con un suono loro (un "oh-ho!" da riccone, il clic di un selfie), così sai che sono arrivati anche senza vederli.

**Musica: legata ai luoghi, non alle azioni.**

| Dove | Musica |
|---|---|
| Strada, di giorno | allegra e leggera, un brano per ogni tema della città (§3.1) |
| Dentro i negozi | la **radio del negozio**: musichetta da supermercato che esce da un altoparlante nel negozio; una per livello del negozio, una propria per la Fiera. Si sente solo da dentro |
| Retrobottega, di sera | lenta e rilassata (lo-fi) |
| Banco da lavoro | la musica si abbassa e lascia spazio a strappo, tre note e fanfara (§6.2) |
| Villa e finale | un tema proprio |
| Menu | un tema proprio, anche durante il viaggio verso un'altra città |

- Niente musica di tensione quando ti scoprono: la tensione la fanno i suoni del gioco.
- **Musica royalty-free** con licenza commerciale nella prima versione; l'elenco dei brani e di dove si usano sta in `data/music.tres`, così si possono sostituire senza toccare il codice; le licenze sono in `docs/licenze.md`.
- **Una musica per volta:** due brani insieme si sentono solo durante la dissolvenza da un posto all'altro.
- Da un posto all'altro si passa con una dissolvenza (`PlaceMusic`), e un brano che torna riprende da dove era rimasto. Di sera per strada non c'è musica.

**Chi si sente sopra chi** (dall'alto in basso):
1. **Suoni che servono a giocare**, tutti in 3D dalla loro posizione: passi, "Ah!" della grazia, chiavi del controllore, allarme, sirena. Quando suonano, il resto si abbassa.
2. Aspiratore (§3.8), sempre sotto le telecamere.
3. Rumori di fondo.
4. Musica, che scende quasi a zero durante allarme e sirena.

Lo fa l'autoload `Audio`: ogni suono è una riga di `SoundBook` (che posto ha, quanto fa abbassare il resto, quante copie se ne sentono, quanto varia) e nessuno chiama `play()` da solo. Le regole per aggiungere un file sono in `assets/audio/README.md`.

**Rumori di fondo**
- **Strada:** traffico leggero e uccellini, diversi per tema della città (gabbiani al mare, campanacci in montagna, §3.1). Di sera gli animali tacciono; al chiuso la strada si sente appena.
- **Negozi:** brusio dei clienti, che cresce col livello del negozio; a negozi chiusi non c'è.
- **Retrobottega:** ogni macchinario ha il suo rumore (ronzio dei nastri, clac dello smistatore, fruscio dello sbustatore) e lo senti da dove si trova; più la fabbrica cresce, più si sente lavorare. Oltre un certo numero di copie dello stesso suono le più lontane tacciono, così cento nastri non diventano un frastuono.

**Suoni dell'interfaccia: la Cartoleria (§10).** Tutti i suoni di menu e HUD sono di carta e cancelleria, niente "bip" elettronici: fruscio dei fogli, penna che scrive quando un numero si aggiorna, timbro per "RECORD!" e "COMPRATO", nastro adesivo, stampante a scontrini e strappo dello scontrino per il resoconto serale (§5.5). Li suona `Audio.paper` (`PaperSounds`).
- Ogni pulsante risponde da solo quando ci arrivi sopra e quando lo premi; scorrendo in fretta i suoni non si sommano.
- La stampante suona finché la riga si stampa e tace durante il timbro.
- La penna scrive un numero che cambia dopo essere stato fermo; se cambia di continuo tace.

**Da dove vengono gli effetti:** librerie libere da licenza (CC0, es. Kenney e Freesound CC0) più registrazioni proprie per i suoni importanti, come lo strappo della bustina (§6.2).

---

## 11. Lingue

**Al lancio:** italiano, inglese, spagnolo, francese, tedesco, portoghese (Brasile).
- Tedesco e portoghese brasiliano li aggiungo io: su PC (Steam) sono tra le lingue più usate dopo l'inglese e usano lo stesso alfabeto, quindi costano poco.

**In un secondo momento:** cinese semplificato, russo, giapponese, coreano, polacco, turco.
- Cinese semplificato e russo sono tra le lingue più diffuse su Steam; giapponese e coreano sono forti per i giochi di collezionismo.
- Richiedono font con caratteri non latini (es. famiglia Noto Sans CJK / Cirillico), quindi meglio aggiungerle dopo aver fissato l'interfaccia.

**Come si fa in Godot:**
- Tutti i testi dell'interfaccia passano da `tr()` fin dal primo giorno; traduzioni in un file CSV (una colonna per lingua) importato da Godot.
- Lingua scelta automaticamente da quella del sistema, modificabile nelle impostazioni.
- I nomi delle carte sono parole inventate (uguali in ogni lingua); si traducono solo i 110 titoli, i tipi, i nomi dei set (11 della prima città più 22 pezzi per le altre, §7.1) e le 122 frasi buffe dell'Album (§7.2).
- Lasciare spazio nei layout: tedesco e francese sono in media 30% più lunghi dell'italiano.
- Numeri, soldi, percentuali e nomi dei tasti seguono la lingua scelta (`NumberText`, `MoneyText`, `InputKeys`): "1.000 €" in italiano, "€1,000" in inglese. Restano uguali ovunque i nomi inventati (carte, città), i nomi dei negozi e dei commessi e le interiezioni del borbottio (§10.3).
- `test/localization_test.gd` trova chiavi mancanti, celle vuote, segnaposto diversi tra le lingue, testi scritti fuori da `tr()` e lettere che mancano nei caratteri.

---

## 12. Architettura Godot

### 12.1 Struttura cartelle
```
res://
├─ assets/
│  ├─ models/        # .glb da Blender (negozi, scaffali, pickup, personaggi, nastri…)
│  ├─ materials/     # libreria dei materiali condivisi (§13)
│  ├─ environments/  # preset di luce: strada di giorno e di sera, interni
│  ├─ textures/      # decalcomanie, icone
│  ├─ audio/
│  └─ fonts/
├─ data/             # Resource .tres: set di carte, potenziamenti, negozi, clienti, DifficultyCurve
├─ localization/     # translations.csv
├─ tools/            # balance_sim: il simulatore di bilanciamento (§8.1); blackjack_sim: il vantaggio del banco (§3.11); menu_video: registra il video del menu (§10)
├─ scenes/
│  ├─ main.tscn      # bootstrap: carica il menu oppure la città
│  ├─ city/          # city.tscn (strada, traverse, villa, Fiera: un unico spazio), shop.tscn, player.tscn, vacuum.tscn, grenade.tscn
│  ├─ home/          # my_shop.tscn (locale + retrobottega), chute.tscn, vehicle_*.tscn, workbench.tscn
│  ├─ hardware/      # hardware_store.tscn (Ferramenta Industriale)
│  ├─ npc/           # clerk.tscn, guard.tscn, camera.tscn, customer.tscn, my_clerk.tscn, courier.tscn, drone.tscn, thief.tscn
│  ├─ warehouse/     # grid.tscn, belt.tscn, desk.tscn, robot_arm.tscn, sorter.tscn, prog_sorter.tscn…
│  └─ ui/            # hud.tscn, day_report.tscn, upgrades.tscn, vehicle_confirm.tscn, catalog.tscn, sorter_rules.tscn, album.tscn…
│                    # ogni cartella ha la sua visual/ con le scene visive degli oggetti (§12.6)
└─ scripts/
   ├─ autoload/      # Game, SaveSystem, EventBus, Settings, CardArt
   ├─ run/           # Run e le sue regole: simulazione, economia, carte, prestigio (niente nodi)
   ├─ city/
   ├─ home/
   ├─ npc/
   ├─ warehouse/
   └─ ui/
```

### 12.2 Dati della partita e autoload
**Tutta la partita sta in un solo oggetto di dati, il `Run`** (`RefCounted`, non un nodo): soldi, giorno, tasche, deposito, oggetti sui nastri, macchinari, potenziamenti, negozi, Notorietà, generatore casuale. Le regole che lo cambiano (simulazione a tick, economia, generazione delle carte, prestigio) sono **classi normali senza nodi**, in `scripts/run/`. Così girano anche senza scene: nei test gdUnit4 e nel simulatore di bilanciamento, che usa lo stesso codice accelerato.

- **Perché così:** la guida di Godot sconsiglia lo stato globale sparso in tanti autoload e consiglia classi leggere per i dati puri (un `Node` pesa circa tre volte un `RefCounted`, prima ancora dei dati). Salvare vuol dire scrivere un oggetto solo; "la giornata ricomincia dal cartello" vuol dire rimettere la copia del `Run` presa in quel momento.
- **Gli autoload sono pochi e sottili:**

| Nome | Responsabilità |
|---|---|
| `Game` | tiene il `Run` in corso e lo fa avanzare a 10 tick/s, staccati dagli fps; lo ferma col menu di pausa (§6.7). Tiene anche la copia della mattina |
| `SaveSystem` | salvataggio automatico in JSON, un file per partita (`user://save_1.json` … `save_3.json`) più le copie delle ultime 3 mattine (§12.5) |
| `EventBus` | segnali dei fatti avvenuti (furto riuscito, flagrante, cacciata, tasche svuotate, vendita, carta nell'album…) |
| `Settings` | impostazioni comuni alle 3 partite (lingua, audio, sensibilità, comandi, accessibilità), in un file a parte |
| `Audio` | come i suoni stanno insieme: chi fa abbassare chi, e il limite di copie dello stesso suono (§10.3) |
| `CardArt` | prepara e tiene in memoria le immagini delle carte (§12.4) |

Il timer della giornata, l'economia, la vendita (veicolo, Centralina, clienti, asta) e il prestigio non sono autoload: sono parti del `Run`, e vendite e clienti girano dentro il tick.

**Come si parlano scene e dati**
- Le scene **non cambiano mai i dati da sole**: chiedono un'azione al `Run` (`buy_upgrade(id)`, `empty_pockets(...)`, `place_machine(...)`), che controlla se si può fare.
- Lo **stato** si legge direttamente quando serve (il retrobottega a ogni fotogramma, interpolando tra un tick e l'altro).
- I **fatti** partono come segnali sull'`EventBus` e li ascolta chi è interessato: Polaroid, Foglietto, sottotitoli, audio, HUD.

**Cosa vive solo nelle scene:** commessi, controllori, telecamere, coni visivi e inseguimenti. Di giorno non si salva niente (§12.5), quindi non entrano nel `Run`: gli arrivano solo i risultati (bustine in tasca, richiami, negozio chiuso dalla granata). Anche i visitatori della Fiera (`FairCrowd`, §7.1) e i passanti (`Passersby`, §3.9) vivono solo nella scena, con un caso loro che non tocca quello del `Run`. La Banda è un timer dentro il tick; i ladri che si vedono recitano un furto già deciso, come i clienti.

**Pronto per un futuro coop (non nella prima versione):** con un solo `Run`, le azioni come unico modo di cambiarlo e la simulazione deterministica, chi ospita può tenere il `Run` e ricevere le azioni degli altri in rete. Andranno adattati gli NPC (comandati da chi ospita, attivi vicino a ogni giocatore) e decise le regole (pausa, giornata che ricomincia, soldi).

### 12.3 Dati come Resource
- `CardSetData` (nome, chi, dove, sigla, stile grafico, numero di carte per rarità, prezzo, seed, livello del negozio)
- `SetSubject` (il chi: nome plurale, 5 accessori, 5 colori, 5 titoli) e `SetPlace` (il dove: complemento, sfondo, 2 colori, 5 titoli)
- `UpgradeData` (id, categoria, costo base, crescita, livello max, effetto, livello di retrobottega richiesto per ogni livello, prerequisito)
- `ShopData` (livello, superficie, scorta di bustine e box, set in vendita, quota di Vecchie edizioni, sorveglianza, punti chiave)
- `CustomerType` (aspetto, moltiplicatore prezzo, frequenza, livello del negozio richiesto)
- `MyShopLevel` (espositori, clienti al minuto, novità, prezzo, scena del locale)
- `MachineData` (id, ingombro in celle, livello retrobottega richiesto, prezzo, velocità)
- `VehicleData` (tier, capienza, tempo di viaggio, prezzo, scena)
- `DifficultyCurve` (moltiplicatori del prestigio)
- `PrestigeBonus` (id, testi, prezzi per livello, potenziamenti che dà in anticipo; uno per bonus di Notorietà in `data/prestige/`)
- `CityTheme` (tema di una città: nomi, fondale, cancello, obiettivo finale, modellino per la Mensola, luce della strada, colore della cartina; in `data/city_themes/`)

Le carte **non** si salvano una per una: si salvano `set_id + indice + varianti + copia/originale + già duplicata + comprata`; tutto il resto è rigenerato dal seed del set, scritto nei dati e uguale in ogni città.

### 12.4 Sistemi chiave
- **Player**: `CharacterBody3D` prima persona, `RayCast3D` dalla camera per l'interazione.
- **Movimento fluido** (`SmoothMotion`): il giocatore e i personaggi si muovono nella fisica, 60 volte al secondo; tra un passo e l'altro si sposta solo quello che si vede (la camera, i modelli), così a 120 o 144 fotogrammi non va a scatti. Coni, raggi e regole usano sempre il posto vero. Un salto di oltre 1 m in un passo è un teletrasporto e non scorre.
- **Interagibili**: componente `Interactable` con le azioni disponibili ("ruba", "prendi", "paga", "apri", "svuota tasche", "parti a vendere").
- **Visione NPC**: componente `VisionCone` riutilizzabile da commessi, controllori e telecamere: test angolo + distanza + raycast di occlusione; espone `can_see_directly(target)` e `in_peripheral(target)`. Il disegno a terra è nascosto e si accende solo con gli Occhiali speciali.
- **NPC**: macchina a stati (§4.2) + `NavigationAgent3D` su `NavigationRegion3D` del negozio.
- **Negozio**: scena unica parametrica (`shop.tscn` + `ShopData`) che piazza scaffali, bancone, vetrinette, punti chiave e sorveglianza in base al livello.
- **Città**: un'unica scena `city.tscn` con strada, traverse, villa, Ferramenta e Fiera, senza caricamenti (§3.1); il tuo negozio sempre al lotto 0, retrobottega compreso, poi i lotti dei negozi posseduti nel `Run`, ognuno un'istanza di `shop.tscn`. Commessi e controllori ragionano solo nel negozio dove sei e in quelli accanto; negli altri stanno fermi al loro posto. `main.tscn` carica soltanto il menu oppure la città.
- **Immagini delle carte** (`CardArt`, §7.2): ogni carta ha l'illustrazione anche da piccola.
  - **Piccole** (128×178 px, sui nastri, nei vassoi, nelle cassette, nei mazzetti): una sola pila di texture (`Texture2DArray`) con tutte le carte della città già viste, ~120 KB l'una, ~160 MB in tutto; le carte sui nastri si disegnano insieme con un `MultiMesh`. Le copie della stessa carta usano la stessa immagine, quindi anche la linea a 24 carte/s pesca quasi sempre carte pronte.
  - **Grandi** (512×716 px, in mano, nell'Album, negli espositori, all'asta): una cache di **64 carte** (~128 MB) che butta quella usata meno di recente. Le 5 carte di una bustina si preparano quando la prendi in mano al banco da lavoro (il contenuto è noto da quando è comparsa sullo scaffale); Album ed espositori quando ti avvicini.
  - **Preparazione:** una carta ogni 2 fotogrammi al massimo, in sottofondo. Finché non è pronta la carta mostra una **faccia semplificata** (colore della rarità, cornice e stelle, condivisa). Dopo un caricamento le immagini si rifanno in sottofondo (~45 s nel caso peggiore), senza salvarle su disco.
  - **A tappe**, perché nessun fotogramma rallenti: l'illustrazione disegnata arriva dal disco in un thread (se non c'è si fotografa la creatura con `CreatureStudio`), poi questa e la faccia (`CardFace`) si disegnano in due `SubViewport` uno dentro l'altro; l'immagine si legge dalla scheda video in modo asincrono; piccola e mipmap si fanno in un thread; il caricamento delle texture torna sul thread principale. Costo misurato (#56, RX 6800 XT, `scenes/sandbox/card_gallery.tscn -- --bench`): ~1 ms di thread principale per carta. Le carte della bustina si chiedono già quando la afferri sullo scaffale (`HeldPack`), il banco da lavoro le richiede quando la prendi.
- **Bustine**: il contenuto viene generato (con seed) quando la bustina compare sullo scaffale, non quando la apri. Serve al Radar e rende le aperture riproducibili per il debug.

### 12.5 Salvataggio
**Solo automatico:** niente tasto "Salva" e nessun modo di tornare a un giorno passato.

| Quando | Cosa succede |
|---|---|
| Giri il cartello su APERTO e strappi lo scontrino | si salva la mattina: è il punto da cui riparte la giornata |
| Durante la giornata | **non si salva niente** |
| Inizio sera | si salva il risultato della giornata, prima dell'eventuale asta illegale |
| Durante la sera | ogni minuto, dopo ogni acquisto o vendita e quando esci |
| Compri l'obiettivo finale | si salva subito, prima della scena di festa |
| Premi "Parti" nel cambio città | si salva la nuova città alla prima mattina, con i bonus comprati; prima di "Parti" non si salva niente (§9.8) |

**Cosa ritrovi**
- **Uscita o crash di giorno:** la giornata **ricomincia da quando hai girato il cartello**, con le stesse scorte, l'orologio pieno e i richiami a zero. Anche macchinari, incassi e deposito tornano a quel momento. Chi esce dal menu viene avvisato: "La giornata di oggi ricomincerà da capo". Chi vuole può usarlo per rifare una giornata andata male: è accettato.
- **Uscita di sera:** tutto com'era, compresi la tua posizione, ogni oggetto sui nastri, il lavoro a metà dei macchinari e il viaggio del veicolo. I clienti non si salvano mai, perché ci sono solo di giorno.
- **Bustina che stavi aprendo:** se lo strappo non era finito torna chiusa; se era finito le carte sono già nel vassoio, senza rivedere la scalata delle stelle.
- **Resoconto serale e asta illegale:** il resoconto resta da leggere al Cartello finché non lo strappi; un'asta interrotta riparte e finisce allo stesso modo (§5.4).
- **Finale:** l'acquisto resta; salti la festa e ritrovi il rogito con le statistiche e i due post-it per continuare o cambiare città. Chi continua si sveglia la mattina dopo.
- **Ricaricare non cambia la fortuna:** contenuto delle bustine e stato del generatore casuale sono nel salvataggio (§6.7, §12.4).

**Partite**
- **3 partite**, del tutto separate: anche Notorietà, trofei, traguardi, Polaroid e Album sono della singola partita. Una partita nuova parte da zero. In comune ci sono solo le impostazioni (§10.2).
- Il cambio città continua nella stessa partita e alla città vecchia non si torna.
- Cancellare una partita chiede conferma.

**Se il file si rovina:** il gioco tiene di nascosto le copie delle **ultime 3 mattine** e le usa solo in questo caso, avvisando: "Il salvataggio è danneggiato, riprendo dal giorno 12".

**Formato:** ogni file ha un numero di versione, per aggiornare i salvataggi vecchi quando il gioco cambia (versione 2: il `Run` ricorda la città; i file della 1 erano tutti nella prima). Si scrive prima su un file temporaneo e poi si sostituisce quello buono, così un crash durante la scrittura non lo rovina. I seed si scrivono come testo, perché i numeri interi grandi perdono precisione in JSON.

### 12.6 Scene visive: la grafica separata dal codice
**Regola:** il codice non disegna niente. L'aspetto di ogni oggetto sta in una **scena visiva** (`.tscn`, in `scenes/<area>/visual/`): mesh, materiali, scritte fisse, luci decorative e le collisioni della sua forma. Il codice istanzia la scena, ci aggiunge il comportamento (`Interactable`, segnali, animazioni) e trova i punti che gli servono tramite **nodi `Marker3D` con un nome fisso**, mai con misure scritte nel codice. Negli script di gioco non si crea nessuna `BoxMesh`, `CapsuleMesh`, `CylinderMesh`, `StandardMaterial3D` o simili (le stanze di prova in `sandbox/` possono farlo).
- **Per le issue future:** ogni oggetto nuovo arriva già con la sua scena visiva, anche se è solo un segnaposto. Rifare un oggetto in Blender (§13) vuol dire cambiare solo la sua scena: stessi nomi, stessi segnaposto, stesso ingombro. Logica e test non si toccano.
- **Ogni `Marker3D` spiega cos'è** nella sua descrizione dell'editor (`editor_description`); l'elenco sotto è quello che il codice cerca.
- **Origine a terra, fronte verso +Z** come i modelli (§13); dove no, la scena lo dice nella descrizione della radice.
- **Ingombri fissi:** le misure che servono alle regole restano nel codice come costanti (bancone, bustina, profondità degli scaffali, altezza degli occhi, pianta della città, grandezza dei negozi nei dati) e `test/visual/visual_scenes_test.gd` controlla che ogni scena le rispetti e abbia tutti i suoi segnaposto.

| Scena | Cosa c'è | Nodi col nome fisso |
|---|---|---|
| `city/visual/shop_interior_l<n>.tscn` | pavimento, muri di fondo e laterali, luce; grande quanto `ShopData.size` (la indica `ShopData.interior_scene`); boiserie, quadri e lampade vengono da `shop_interior_l<n>.glb` e non hanno collisioni | `Floor`; `Lamp` (nei grandi anche `Lamp2`…), nel gruppo `shop_lamps` (al Megastore `megastore_lamps`, più fredde), e `Model/Bulbs` le lampadine, spente a negozi chiusi; al Megastore `Upper` il piano di sopra con le ringhiere (a `Shop.FLOOR_HEIGHT`) e `Stairs` le scale, dentro `ShopData.stairs` |
| `city/visual/shop_facade_l<n>.tscn` | muro di facciata con le vetrine (`shop_facade_l<n>.glb`) e la porta nel colore del livello (`ShopData.facade_scene`); non sporge più di 5 cm | `Model/Wall` il muro, che le traverse ridipingono; `Door` (istanza di `shop_door.tscn`); `DoorInside` a terra appena dentro la porta; `Sidewalk` il marciapiede dove finisci cacciato; `DoorSign` il centro della porta all'altezza del cartello |
| `city/visual/shop_front_l<n>.tscn` | quello che sporge dalla facciata sulla strada principale (`ShopData.front_scene`, script `StreetFront`): insegna, tende e arredo del marciapiede in tre varianti, scelte dal lotto così due negozi vicini non sono uguali; l'arredo ha le sue collisioni e lascia libera la porta. Origine a terra sul filo della facciata | `Words` il nome del negozio; `Model/Trim` quello che c'è sempre; `Model/Sign0`…`Sign2`, `Model/Awning0`…`Awning2`, `Model/Decor0`…`Decor2` |
| `city/visual/shop_door.tscn` | il battente; origine sul cardine | `Panel` (il corpo che gira); `Panel/ClosedSign` il cartello CHIUSO, dondola attorno alla sua origine (il chiodo); `Panel/ClosedSign/Words` |
| `city/visual/counter.tscn` | bancone e cassa, con la sua collisione; ingombro `Shop.COUNTER_SIZE`. Come scaffali, vetrinette, specchi e serranda, prende i materiali del livello da `ShopLook` | `ClerkSpot` dove sta il commesso, a terra, guardando -Z |
| `city/visual/shelf.tscn` | lo scaffale piccolo (`shelf_small.glb`), 1,2 × `Shop.SHELF_DEPTH` | `PackSpot0`…`PackSpot7` la base di ogni bustina, dall'alto a sinistra |
| `city/visual/shelf_long.tscn` | lo scaffale lungo (`shelf_long.glb`), 4 × `Shop.SHELF_DEPTH`: prende il posto di tre scaffali affiancati (`ShelfUnit`) | `PackSpot0`…`PackSpot23`, otto per campata da sinistra, ordinati come nel piccolo |
| `city/visual/game_table.tscn` | il tavolo dei due duelli coi quattro sgabelli (`game_table.glb`); con chi è seduto sta nel rettangolo `GameTable.FOOTPRINT` | `Seat0`…`Seat3` a terra sotto ogni sgabello, -Z verso il tavolo (0 contro 1, 2 contro 3); `Monster0`…`3` il centro del mostro in campo; `TablePack0`…`3` la bustina tenuta sul tavolo |
| `city/visual/pack.tscn` | la bustina e il suo corpo per il raggio; ingombro `Shop.PACK_SIZE`. La confezione la mette il codice: `CardArt.pack_material(set)`, uno per set (shader `pack_face.gdshader` con la faccia fotografata da `pack_face.tscn`); la bustina in mano e quelle del banco usano la stessa `assets/meshes/pack.tres` (da `pack.glb`), che ha una fila di spigoli dove il banco la strappa (`Workbench.STRIP`); sui nastri e nei macchinari del retrobottega c'è `pack_goods.tres`, sdraiata e colorata per istanza | `Mesh` |
| `city/anti_theft_mirror.tscn` | vetro, cornice e asta che lo regge sullo scaffale (shader in `assets/shaders/`) | `Glass`, il cui materiale riceve l'immagine della camera |
| `city/visual/security_camera.tscn` | la telecamera appesa al soffitto; origine a terra sotto di lei, guarda -Z | `Head` la parte che gira; `Head/Case` il modello `security_camera_head.glb`, con dentro `Light` le lucine rosse; `Sight` da dove parte il cono, ad altezza occhi così gli scaffali lo fermano |
| `city/visual/palazzine_kit.tscn` | i pezzi delle palazzine (`palazzine.glb`: piani terra, piani, tetti, spigolo, abbaino, comignolo), fronte verso +Z e origine a terra sul filo della facciata; `Palazzine` li mette in fila, ci mette i colori del tema (`CityTheme`) e ne fa una mesh sola con la collisione | le mesh, per nome: `ground_<l>_<a/b>`, `storey_<l>_<a/b/c>`, `roof_<l>_<pitched/flat>`, `edge`, `dormer`, `chimney` (`<l>` = larghezza in metri) |
| `city/visual/city_scenery.tscn` | il fondale fisso della città, nelle sue coordinate: terreno, strada, Ferramenta, edifici ai bordi, cancello (`villa_gate.tscn`) e collinetta con la villa (`villa_hill.tscn`); segue la pianta di `City` | `Hill/Villa` (il corpo che si vede dalla tua porta); `Edges/Gate`; `StatueSidewalk` e `StatueMonument` i posti della Statua fuori dal negozio (§9.8); `Edges/HomeWest` e `Edges/HomeSouth` gli edifici che si spostano per far posto al retrobottega |
| `city/visual/city_scenery_sea.tscn`, `_mountain`, `_tropical` | il fondale delle città dopo la prima (§3.1): ereditano `city_scenery.tscn`, cambiano i materiali e aggiungono l'arredo (`sea_decor.tscn`, `mountain_decor.tscn`, `tropical_decor.tscn`); al posto di `Edges/Gate` e `Hill` il codice mette cancello e obiettivo del `CityTheme` | gli stessi di `city_scenery.tscn` |
| `city/visual/street_furniture.tscn` | arredo dei marciapiedi con le sue collisioni, cordoli, linee e strisce pedonali, nelle coordinate della città; lontano dalle porte dei negozi | nessuno col nome fisso |
| `city/visual/hardware_store.tscn` | la Ferramenta Industriale (§6.3): facciata a z = 0, interno verso −Z | `Door` la saracinesca, con la sua `Shape`; `Counter` il bancone; `Lamp` e `Lamp2` le luci, accese solo la sera con le lampadine figlie di `Lamp`; `InteriorMin`/`InteriorMax` lo spazio dentro i muri |
| `city/visual/villa_hill.tscn` | la collinetta della villa, nelle coordinate della città: pendio, vialetto, villa con l'atrio che si attraversa, giardino con la piscina di carte, siepi e lampioni; tutto l'aspetto è in `Model` (`villa_goal.glb`) | `Villa`; `SaleSign/Words` IN VENDITA/VENDUTO; `Driveway` il vialetto (`Path3D`); `Garden/PoolMin`/`PoolMax` lo spazio del tuffo; sotto `Party/`: `EntrySpot`, `Cutout0`…`Cutout9`, `VehicleSpot`, `Firework0`…`Firework7`, `Confetti0`…`Confetti3`, `ViewSpot`/`LookSpot` la camera dopo il tuffo, `AboveSpot` quella dei titoli di coda |
| `city/visual/villa_gate.tscn` | il cancello della villa; origine a terra in mezzo alla strada, la strada è verso -X | `LeafLeft`, `LeafRight` le ante, col perno sul cardine; `Thermometer` con `Fill` (il codice la allunga), `Percent`, `PopSpot`; `AgentSpot`; `EveningSign` il cartello "Torno stasera" |
| `city/visual/yacht_goal.tscn`, `castle_goal.tscn`, `island_goal.tscn` | gli obiettivi finali di mare, montagna e tropicale, nelle coordinate della città: si raggiungono a piedi dal cancello, con le carte in piscina, a montagna nella sala del tesoro o in laguna; tutto l'aspetto è in `Model` (`yacht_goal.glb`, `castle_goal.glb`, `island_goal.glb`). L'acqua attorno è bassa: chi cade torna a riva | gli stessi di `villa_hill.tscn` |
| `city/visual/gate_sea.tscn`, `gate_mountain.tscn`, `gate_tropical.tscn` | il cancello degli altri temi: come `villa_gate.tscn` ereditano `gate_base.tscn`, che ha collisioni, cartellone e cartello | gli stessi di `villa_gate.tscn` |
| `city/visual/statue.tscn` | la Statua d'oro del giocatore, alta 1 m: il codice la scala alla sua altezza | `Mesh` |
| `city/visual/statue_plinth.tscn`, `statue_monument.tscn` | la base sul marciapiede e l'aiuola col piedistallo al centro della piazzetta; il codice allarga il piedistallo con la Statua, ma attorno si passa sempre | `StatueSpot` (nel monumento `Pedestal/StatueSpot`); `Pedestal/Mesh`, `Pedestal/Body/Shape`, `Pedestal/Words` e `WordsBack` la targa |
| `city/visual/west_square.tscn` | la piazzetta all'inizio della strada: collisioni di alberi, panchine e tavolini, origine al centro; l'aspetto è `west_square_<tema>.glb` nel fondale del tema | `Waiting` il piedistallo vuoto, che il codice toglie quando la Statua diventa monumento |
| `city/visual/cutout_base.tscn` | la base di un cartonato della festa; la sagoma è il modello del personaggio appiattito dal codice | `FigureSpot`, `Name` |
| `city/visual/firework.tscn`, `confetti.tscn` | un fuoco d'artificio e uno sbuffo di coriandoli, particelle che partono una volta | — |
| `npc/visual/agent_model.tscn` | l'agente immobiliare (`agent.glb`), in completo, cravatta e cappello a falda | gli stessi del commesso; `Bubble` quello che dice |
| `home/visual/trophy_shelf.tscn` | un ripiano della Mensola dei trofei; origine contro il muro, il fronte guarda +Z | `TrophySpot0`…`2`, `FrameSpot0`…`2` |
| `home/visual/trophy_villa.tscn`, `trophy_yacht.tscn`, `trophy_castle.tscn`, `trophy_island.tscn`, `deed_frame.tscn` | i modellini degli obiettivi finali e il Rogito incorniciato | `Words` (la targhetta; l'intestazione) |
| `city/visual/comics_street.tscn`, `gallery_street.tscn` | la Via delle fumetterie e la Galleria (§3.1), nelle coordinate della città; seguono la pianta di `CrossStreet` | `Roadworks` la grata (`street_grate.tscn`), che sparisce all'apertura; `Passage` il primo tratto, che si vede sempre; `Sign` l'insegna col nome, da aperta; `Beyond` la via vera, disegnata solo da dove si può vedere; nella Galleria `Beyond/FairPoster` la transenna col manifesto della prossima Fiera, che chiude la piazza (`Body/Shape`) quando il tendone non c'è |
| `city/visual/street_grate.tscn` | la grata che chiude l'imbocco delle traverse (`street_grate.glb`), larga 9,4 m; origine a terra sul filo delle facciate, il fronte (+Z) guarda la strada principale | `Body/Shape` più alta della grata; `Words` il cartello |
| `city/visual/comics_front.tscn`, `gallery_front.tscn` | tenda e insegna dei negozi delle traverse, davanti alla facciata del loro livello (script `ShopFront`, coi colori di muri e tende) | `Wide` si allarga con la facciata; `Wide/Awning` la tenda da colorare; `Sign/Words` il nome del negozio |
| `city/visual/opening_ribbon.tscn` | il nastro da inaugurazione, senza collisione | `Left` e `Right` le due metà, col perno sul paletto; `Bow` il fiocco; `Balloons` i mazzi che volano via |
| `city/visual/fair_interior.tscn`, `fair_facade.tscn` | il tendone della Fiera, come interno e facciata di un negozio | gli stessi di `shop_interior_l<n>` e `shop_facade_l<n>` |
| `city/visual/fair_front.tscn` | insegna, mantovana, pennoni, ingresso e bancarelle (con le loro collisioni) davanti al tendone, senza nodi col nome fisso | — |
| `npc/visual/clerk_model.tscn` | il commesso, una delle dodici persone di `ClerkModel` (`clerk.glb`); guarda -Z | `Head` il perno al collo; `Head/Eyes` gli occhi, da cui parte il cono visivo (a `Clerk.EYES_HEIGHT`); `Hand` la mano che riprende la bustina; `MarkSpot` l'icona ?/!; `BubbleSpot` la battuta; sotto `Model/armature/Skeleton3D/`: `Body0`…`Body2` le corporature, `head/Look0`…`Look11` le facce, `head/Cap`, `spine/Bowtie`, `hand_r/Phone` |
| `npc/visual/your_clerk_model.tscn` | il commesso del tuo negozio: eredita `clerk_model.tscn`, col grembiule rosso pomodoro e il papillon | gli stessi del commesso |
| `npc/visual/guard_model.tscn` | il controllore (`guard.glb`): divisa blu notte, cappello rigido, chiavi | gli stessi marker del commesso; sotto `Model/armature/Skeleton3D/`: `head/Hat` il cappello che perde, `hips/Keys` |
| `npc/visual/courier_model.tscn` | il Corriere (`courier.glb`, §9.5.1): giacca a vento, casco e borsa | gli stessi marker del commesso; `Model/armature/Skeleton3D/RiderPose` lo mette in sella |
| `npc/visual/courier_bike.tscn`, `courier_scooter.tscn` | la bicicletta e il motorino del Corriere (§9.5.1), a terra; guardano -Z | `Rider` il Corriere; `Cargo` il sacco, che si vede mentre lo porta; `WheelFront`, `WheelBack`; `FootL`/`FootR` e `GripL`/`GripR` dove vanno piedi e mani (sulla bici i piedi stanno sotto `Crank`, la pedivella) |
| `npc/visual/drone.tscn`, `cargo_drone.tscn` | il Drone e il Drone cargo (§9.5.1); l'origine è il centro del corpo | `Cargo` il carico appeso; `Rotor0`… le eliche, che girano su Y |
| `npc/visual/character_motions.tres` | il `BlendTree` delle animazioni comuni, condiviso da tutti i personaggi | — |
| `home/visual/your_shop_building.tscn` | il locale, fino al muro di mezzo col passaggio verso il retrobottega; origine al centro della porta sul lato strada, il negozio si allunga verso -Z | `ChuteSpot`, `SignSpot` (il suo +Z guarda il locale), `HomeSpot` dove ti ritrovi la sera; `InteriorMin`/`InteriorMax` gli angoli del locale dentro i muri; `WorkbenchSpot`, `LecternSpot` banco e leggio contro il muro di mezzo, dentro la Stanzetta; `BackroomSpot` dove si attacca il retrobottega; `DisplaySpot0`…`DisplaySpot11` gli espositori del tuo negozio (§5.4) nell'ordine in cui si accendono coi livelli, il loro +Z guarda chi guarda; `SealedSpot` lo Scaffale sigillati; `ClerkSpot` il tuo commesso dietro il bancone e `CounterFront` dove paga il cliente; `NamePlateSpot` la targhetta sul bancone; `DoorInside`/`DoorOutside` da dove entrano ed escono i clienti; `DecorSpot` dove si attacca l'arredo dei livelli; per l'asta illegale (§5.4) `AuctionSpot0`…`AuctionSpot2` gli incappucciati, `AuctionCardSpot` la carta sul bancone, `AuctionViewSpot` e `AuctionLookSpot` la camera e dove guarda; `TrophySpot` la Mensola dei trofei (§2.1) |
| `home/visual/covered_display.tscn` | un espositore non ancora sbloccato (§5.4), sotto il telo; stessa origine e stesso ingombro di `display_case.tscn` | `Stand` il corpo; `Words` la scritta del cartellino |
| `home/visual/display_case.tscn` | un espositore del tuo negozio (§5.4), 1,2 × 0,45 m: 4 gradini da 5 carte; le carte sono un MultiMesh colorato per rarità (`assets/meshes/display_card.tres`) | `Stand` il corpo; `Cards` il MultiMesh; `CardSpot0`…`CardSpot19` il centro di ogni carta; `BrowseSpot` dove si ferma il cliente |
| `home/visual/sealed_shelf.tscn` | lo Scaffale sigillati (§5.4, dal livello 3): 4 ripiani da 5 bustine, un box prende un ripiano intero | `Stand`; `PackSpot0`…`PackSpot19`; `BoxSpot0`…`BoxSpot3`; `BrowseSpot` |
| `home/visual/your_shop_decor.tscn` | quello che cambia nel tuo negozio coi livelli, nelle coordinate dell'edificio | `NeonSign` (livello 2), `Luxury` (4), `Boutique` (5): il codice li accende |
| `home/visual/name_plate.tscn` | la targhetta col nome del tuo commesso | `Words` |
| `home/visual/achievements_board.tscn` | la Lavagnetta dei traguardi (§2.4), 0,82 × 1,02 m, appesa ad `AchievementsSpot` dell'edificio; origine al centro contro il muro, il fronte guarda +Z | `Board` il corpo; `ViewSpot` dove arriva la telecamera; `Title`, `Count`, `Row0`…`Row4` le scritte |
| `home/visual/pin_board.tscn` | la Bacheca di sughero sopra il banco da lavoro e la scatola delle Polaroid su una mensolina lì accanto (§2.3); origine al centro del pannello, il fronte guarda +Z | `Board` il corpo; `NoteSpot` l'angolo del Foglietto; `PhotoSpot0`…`PhotoSpot11` il centro di ogni Polaroid; `Box` e `Box/BoxSpot` dove spunta l'ultima messa nella scatola |
| `home/visual/polaroid.tscn` | una Polaroid appesa; origine al centro del foglio, il fronte guarda +Z | `Paper`; `Photo` l'immagine, il cui materiale (shader `polaroid.gdshader`) si sviluppa; `Caption` la scritta a penna; `Pin` la puntina |
| `home/visual/polaroid/*.tscn` | le pose delle Polaroid, una per momento (per le carte una per chi le ha trovate): personaggi fermi nella loro posa (`PhotoPose`) e inquadratura. Il negozio, la casa e l'obiettivo intorno li mette `PolaroidSet`, dalle loro scene; per vederle tutte: `scenes/sandbox/polaroid_gallery.tscn` | `Camera`, `Look` il punto che inquadra; dove servono `CardSpot` (`CardSpot0`…`4` per la Bustina d'oro), `PackSpot<n>`, `MachineSpot<n>` |
| `player/visual/player_model.tscn` | il giocatore visto da fuori, nelle Polaroid: modello `player.glb` | gli stessi del commesso |
| `npc/visual/customer_model.tscn` | un cliente del tuo negozio: `CustomerModel` accende una delle dodici persone, il Riccone o l'Influencer; oltre i 12 m passa alla versione leggera | gli stessi del commesso; sotto `Model/armature/Skeleton3D/`: `Looks/Cap`, `Looks/Beanie`, `Looks/TopHat` (il Riccone), `Looks/Shades` (l'Influencer), `Carry/Bag` la borsa dopo aver pagato |
| `npc/visual/table_player.tscn` | chi gioca a carte ai tavoli dei negozi (§3.7): eredita `customer_model.tscn`, seduto, con le carte in mano | gli stessi del cliente; `HandL`, `HandR`, `FootL`, `FootR` dove vanno mani e piedi (`PhotoPose`); `Pocket` la base della bustina nella tasca dietro |
| `npc/visual/passerby_model.tscn` | un passante della strada (§3.9): eredita `customer_model.tscn`, con due tasche dietro in fondo alla maglia (`back_pocket.glb`) che seguono il bacino | gli stessi del cliente; sotto `Model/armature/Skeleton3D/Hips/`: `PocketR`, `PocketL` la base di quello che sporge |
| `npc/visual/hooded_model.tscn` | un incappucciato dell'asta illegale (§5.4): modello `hooded.glb`, faccia in ombra e occhi che brillano | gli stessi del commesso; `Bid` il prezzo sopra la testa; sotto `Model/armature/Skeleton3D/Hood/`: `Rim0`…`Rim2` il bordo colorato, uno per incappucciato |
| `npc/visual/thief_model.tscn` | un ladro della Banda (§3.8 C): `ThiefModel` sceglie uno dei tre membri o il Capobanda | gli stessi del commesso |
| `home/visual/auction_stand.tscn` | il piedistallo della carta all'asta, sul bancone | `Card` la carta, il cui materiale riceve l'immagine |
| `home/visual/backroom_l<n>.tscn` | la stanza del retrobottega di livello n, grande quanto `Backroom.size` (§6.1), con la stradina del veicolo (`backroom_yard.tscn`) dietro il muro di fondo; origine al centro del muro di mezzo, si allunga verso -Z | `LeftWall`, `RightWall`, `BackWall` (con la stradina dentro, nel nodo `Garage`) i muri che si spostano all'espansione, e `FrontWallLeft`/`FrontWallRight` dove la stanza è più larga del locale; oltre il 6 il codice allunga la stanza del Capannone (`Backroom.build`) e aggiunge moduli a `Trim` (sui muri che si allungano), `Roof/Beams` e `Roof/Neons`, che dicono passo e numero nei metadati `step` e `count`; `InteriorMin`/`InteriorMax` |
| `home/visual/backroom_yard.tscn` | la stradina dietro il varco (§5.2), uguale a ogni livello; le palazzine attorno le mette il codice | `Threshold` il muro invisibile sulla soglia (strato fisico 4, ferma solo il giocatore); `GarageSpot` dove arriva il retro del veicolo, con `Twin0`/`Twin1` per i due gemelli col Secondo veicolo; `RoadSpot` la strada dove si gira; `GarageMin`/`GarageMax` lo spazio occupato |
| `home/visual/machines/<id>.tscn` | un macchinario del retrobottega (§6.1), radice `MachineModel` (i nastri un `Node3D`); origine a terra al centro dell'ingombro, il davanti da dove esce la merce è **-Z**. Non ha collisioni: il corpo solido lo fa il codice da `MachineData`. Bocche con la tendina verde dove la merce entra, scivoli col labbro arancione dove esce. Le parti mobili le muovono i nodi `MachineMotion` della scena, seguendo i tick della simulazione: se il macchinario è fermo stanno ferme | `Goods` dove si vede la merce che ha dentro; nella scrivania `Basket` il fondo del cestino delle carte e `Worker` dove sta lo sbustatore; nei nastri `Model/Straight`, `Model/FromLeft`, `Model/FromRight` le tre forme, di cui il codice tiene una, e `Model/Into`, `OutOf`, `Slide`, `Side` i pezzi in più verso bocche, scivoli e nastri di fianco, che il codice tiene solo dove servono; `chute_slope` della radice dice quanto salgono gli scivoli; nel braccio `TierFront`/`TierBack` la scritta Mk1–Mk3 |
| `home/visual/machines/floor_arrow_in.tscn`, `floor_arrow_out.tscn` | le frecce per terra: chevron verde dove la merce entra, freccia piena arancione dove esce; disegnate verso -Z | — |
| `home/visual/pickup.tscn`, `van.tscn`, `truck.tscn`, `semi.tscn`, `helicopter.tscn`, `ufo.tscn`, `spaceship.tscn` | i veicoli della scala (§5.2), uno per tier; la cabina guarda -Z, il carico +Z verso il varco; larghi al massimo metà stradina, così due gemelli stanno affiancati | `Cab`, `Bed`, `Bed/Cargo` (il carico, che il codice alza tenendo fermo il fondo: `cargo.gdshader` ne fa comparire gli scatoloni uno alla volta), `StatusSpot` il cartellino; `Rotor` (elicottero), `Beam` (UFO) e `Flame` (Astronave) per la partenza; ruote (`Wheel`, `Wheel2`…) e portelli (`Tailgate`, `Tailboard`, `DoorL`/`DoorR`, `Ramp`, `Hatch`) sono nodi a parte col perno al posto giusto |
| `city/visual/old_editions_sign.tscn` | la targa "Vecchie edizioni" sulla fascia del primo scaffale delle Vecchie edizioni (§7.1) | `Words` |
| `city/visual/cabinet.tscn` | la vetrinetta chiusa a chiave dei box (§3.6), con l'ingombro di uno scaffale | `Door`, `Door/Lock`, `BoxSpot0`…`BoxSpot3` |
| `city/visual/box.tscn` | un box da 12 bustine, nella vetrinetta e in mano. `box.tres` è salvata nelle misure della bustina, così la confezione del set ci cade giusta, e la scala di `Mesh` la riporta alle sue | `Mesh`; sotto, `Trim` la fascia col bollino e `Trim/Count` la scritta «×12» |
| `city/visual/key.tscn` | la chiave della vetrinetta | `Mesh` |
| `city/visual/secret_room.tscn` | la stanza segreta (§3.10): pavimento, muri, teca, luce e gli indizi davanti allo scaffale; il varco nel muro lo taglia `SecretRoom` | `Room` (`Lamp`, `Case`, `Note` il biglietto del casinò), `Clues` (`Leak`) |
| `city/visual/casino.tscn` | il casinò nascosto (§3.11), con modelli provvisori: vicolo, porta con lo spioncino, scala e locale sotto terra; origine a terra al centro della porta, il vicolo va verso +Z | `Alley/Lit` la luce accesa quando è aperto; `Door` (il perno è sul cardine), `Door/Hatch`, `Door/Eyes`; `Bubble` la battuta; `Room` scala e locale, con `RouletteSpot` e `BlackjackSpot` dove vanno i tavoli e `Bouncer` |
| `city/visual/roulette_table.tscn` | il tavolo della roulette (§3.11), con modelli provvisori; origine a terra al centro, chi gioca sta verso +Z; ruota e panno sono disegnati in `assets/textures/casino/` | `Body/Shape`, `Wheel/Numbers` la ruota, `Ball`, `CardSpot` dove va la carta puntata, `Result` il numero uscito |
| `city/visual/blackjack_table.tscn` | il tavolo del blackjack (§3.11), con modelli provvisori; origine a terra al centro, chi gioca sta verso +Z | `Body/Shape`, `CardSpot` dove va la carta puntata, `Rules` le regole del banco, scritte dal codice |
| `city/visual/key_spot_*.tscn` | i nascondigli della chiave: cassa, giacca, vaso, cassetto, zerbino | `KeySpot` |
| `home/visual/chute.tscn` | lo Scivolo con la sua collisione | — |
| `home/visual/sign.tscn` | il Cartello APERTO/CHIUSO, con le due facce ai lati della vetrina | `Inside`, `Outside` (le scritte che cambia il codice) |
| `ui/visual/card_face.tscn` | la faccia della carta (512×716, script `CardFace`, impaginazione Figurina): fondo del colore della rarità, cornice uguale per tutti i set (`assets/textures/card/`), scritte, simbolo del tipo, stelle; la fotografa `CardArt` | `Window/Art` (l'illustrazione), `Window/ArtBlank`, `Frame` (`Line`, `Band`), `FullArtShade`, `Name`, `Type` (`Ring`, `Paper`, `Disc`, `Glyph0`…`Glyph5`), `Stats/Attack/Value`, `Stats/Defense/Value`, `Stars`, `BigStars` (Full art), `Number`, `Title`, `CopyStamp`, `GoldStamp/Value` (il timbro dorato); `FullArtStatsSpot` (`Marker2D`) dove scendono le statistiche nelle Full art |
| `ui/visual/creature_studio.tscn` | il set fotografico delle creature (script `CreatureStudio`): luci, camera, sfondo, le parti di `creature_parts.glb` e gli accessori e gli sfondi dei set di `set_parts.glb` nascosti, il filtro degli stili Fumetto, Pixel, Neon e Schizzo (`creature_style.gdshader`); il Museo cambia invece i materiali (`creature_marble.tres`, `creature_gold.tres`) | `Parts`, `SetParts`, `Creature` (dove si monta la creatura), `Camera`, `WorldEnvironment`, `StyleFilter` |
| `ui/visual/pack_face.tscn` | la faccia della bustina di un set (512×752, script `PackFace`): una confezione per stile col nome del set, una sua creatura e "5 carte"; i nodi con `metadata/paint` prendono i colori del set. La fotografa `CardArt` una volta per set | `Classic`, `Comic`, `Pixel`, `Neon`, `Museum`, `Sketch`, ognuna con `Name1`, `Name2`, `Count`, `Art` |

---

## 13. Pipeline Blender → Godot

Le regole di aspetto (forme, bevel, budget di triangoli, colori, luce) sono nella guida di stile [`docs/art-style.md`](docs/art-style.md); qui c'è come un modello arriva nel gioco.

- **Modellazione cartoon smussata:** bevel su ogni spigolo e *Shade smooth by angle*, nel budget di triangoli della guida di stile (§1 della guida).
- **Materiali condivisi, niente texture per gli oggetti.** In Blender ogni parte usa un materiale **chiamato come uno della libreria** `res://assets/materials/` (plastica, plastica lucida, tessuto, legno, vernice, metallo, stagnola, vetro, carta, gomma, emissivo, intonaco, più i 2–3 materiali del colore del negozio). All'import uno script (`EditorScenePostImport`, predefinito per tutte le scene in `[importer_defaults]` di `project.godot`) **sostituisce ogni materiale con quello condiviso dello stesso nome**, così nessun modello si porta dietro copie; un nome sconosciuto dà un avviso. Per ridipingere un negozio si cambiano 2–3 materiali, non i modelli. Ogni materiale è `res://assets/materials/<nome>.tres` con il prefisso della famiglia (`wood_light`, `metal_steel`, `paint_shop`…); l'elenco e come usarli in Blender sono in `blender/README.md`.
- **Texture solo per decalcomanie e dettagli** che uno shader non sa fare. Piastrelle, scacchi e facce sono shader (`res://assets/shaders/`); le scritte sono `Label3D`, così si traducono.
- Scala: 1 unità Blender = 1 m; asse forward coerente; origine alla base dell'oggetto.
- Export **glTF binario (`.glb`)** in `res://assets/models/` → Godot importa automaticamente.
- Usare i **suffissi di import di Godot** per le collisioni: `-col` (mesh + collisione), `-colonly` (solo collisione), `-convcol` (convessa).
- Nomi oggetti in inglese snake_case (`shelf_small`, `counter`, `display_case`, `pickup_truck`).
- **Personaggi:** corpo a fagiolo con **scheletro condiviso** (16 ossa: radice, bacino, busto, testa, braccia e gambe a tre ossa, niente dita), testa con il perno al collo, faccia dipinta dal materiale `skin` (parametri d'istanza `skin`, `expression`, `blink`, `look`, niente blend shape). Animazioni esportate nel `.glb` con nomi fissi (`idle`, `walk`, `phone`, `work`, `grab` in loop; `surprise` e `shout` una volta) e guidate in Godot da un `AnimationTree`; la testa la gira il codice sopra l'animazione (`HeadTurn`). La scena visiva ha lo script `CharacterModel`, che il personaggio comanda senza toccare ossa né animazioni. La pipeline (scheletro, nomi, export) è in `blender/README.md`, fissata dal commesso (#95).
- Il retrobottega va modellato a **moduli** (pareti, pavimento a piastrelle della griglia) così si allarga a ogni livello senza rifare il modello.
- **Luce:** quattro preset (`LightPreset`: un `Environment` più le lampade che accende, per gruppo) in `res://assets/environments/`: `street_day`, `street_evening`, `shop_interior`, `your_shop`; mare, montagna e tropicale hanno il loro giorno (`street_day_sea`, `street_day_mountain`, `street_day_tropical`), scelto dal `CityTheme`. Li mescola `CityLighting`: l'ora sceglie tra i due della strada (cielo, nebbia, sole, lampioni), il posto dove sei sceglie luce d'ambiente, esposizione ed effetti; ogni cambio (una porta, l'arrivo della sera) scivola in ~1 s, senza scatti. Le lampade stanno nei gruppi `street_lamps`, `shop_lamps`, `megastore_lamps`, `your_shop_lamps`, `backroom_lamps`; le ombre delle lampade dei negozi spariscono oltre 12 m (`distance_fade`), se no 8 negozi costano ~5 ms di CPU anche dalla strada. Tonemapping AgX, ombre morbide in qualità Media/Alta.
- **Illuminazione globale: né SDFGI né lightmap; il rimbalzo della luce lo fanno SSIL + SSAO** (misurato in #93 con `scenes/sandbox/light_bench.tscn`, strada con tutti gli 8 negozi, 1080p). Le lightmap si cuociono nell'editor su geometria fissa, ma la città si compone mentre giochi (i negozi del Run nei lotti, colori e livelli che cambiano): per la strada non si possono usare; restano un'opzione per gli interni dei kit di negozio quando arrivano i modelli veri. SDFGI non migliora la GPU (1,7 contro 1,9 ms) e costa ~1,5 ms di CPU a fotogramma (64 contro 72 fps): non vale quello che dà con SSIL già acceso.
- **Prestazioni della luce** (RX 6800 XT, 1080p, strada con 8 negozi): GPU 1,8 ms con tutti i preset, 1,1 ms senza effetti (qualità Bassa). Una scheda media (circa metà di questa) starebbe sui ~4 ms di GPU: la scheda video non è il limite. Il limite è la CPU che prepara i disegni: circa 1 µs per ogni draw call, e ogni oggetto ne costa una per passata (profondità, colore, ogni fascia d'ombra del sole, ogni faccia d'ombra di una lampada). Non è la logica di gioco: spegnere commessi, script della città, HUD e giocatore non cambia gli fps. Su una scheda media vera non è ancora stato provato.
- **Meno draw call** (nella strada da 72 a 95 fps): il sole fa ombra in 2 fasce sfumate fino a 40 m; gli arredi dei negozi (scaffali, bustine, bancone, specchi, commessi) stanno sullo strato di disegno 2, che il sole non usa per le ombre perché sono sotto un soffitto; i muri dei negozi hanno un `OccluderInstance3D` (occlusion culling acceso) così dalla strada non si disegna quello che c'è dentro; le bustine di un negozio si disegnano con una `MultiMeshInstance3D` per colore, mentre il corpo con le azioni resta per posto. Cose nuove ripetute tante volte vanno fatte allo stesso modo.
- **Niente lavoro per ciò che non si vede** (#145; `tools/city_bench`, RX 6800 XT e Ryzen 7 5800X, 1080p, qualità Alta, 20 negozi: misure alternate: negozio di livello 5 da 34 a 134 fps, Galleria da 68 a 128, Fiera da 71 a 207, strada da 140 a 196). Gli specchi ridisegnano il negozio: riprende solo quello che hai davanti entro 12 m, uno per fotogramma e al massimo 20 volte al secondo, senza ombre di lampade; la sua camera esiste solo entro 36 m. Gli scheletri li fa avanzare `CharacterModel`: a ogni fotogramma entro 10 m, 30 volte al secondo fino a 25 m, 15 oltre, 8 dietro la camera, mai se il personaggio è nascosto. La minimappa si ridisegna solo quando cambia: si sposta la freccetta. I parametri d'istanza degli shader bastano per circa 4.000 mesh in tutta la città, anche nascoste: chi sta in gruppo (visitatori della Fiera, giocatori ai tavoli) tiene solo i pezzi della sua persona (`CustomerModel.keep_only_person`, #174). In qualità Bassa si spengono SSAO, SSIL e bagliore e le ombre hanno il bordo netto.
- **Disegno su un thread separato** (`rendering/driver/threads/thread_model`): provato in #145, con una sola misura, dà un altro 20–70% di fps, ma Godot 4.8 lo segna come sperimentale: resta spento finché non è stabile.

**Verificato con una prova reale (Blender 5.3.1 → Godot 4.8):**
- Export: `export_format='GLB'`, `export_yup=True`, `export_apply=True` (modificatori applicati), `export_image_format='NONE'` (nessuna immagine dentro i `.glb`: Godot ne estrarrebbe una copia per ogni modello).
- Scala 1:1 e origine alla base arrivano intatte. Assi: Blender (x, y, z) → Godot (x, z, −y); il lato che in Blender guarda verso −Y (vista frontale) in Godot guarda verso +Z, cioè il "fronte" dei modelli di Godot.
- Suffissi: `-col` → mesh + `StaticBody3D` con forma concava; `-colonly` → solo `StaticBody3D` concavo (anche figlio di un'altra mesh); `-convcol` → mesh + forma convessa. Il suffisso sparisce dal nome del nodo (`shelf_small-col` → `shelf_small`).
- **Sostituzione dei materiali per nome all'import** (`res://scripts/import/material_post_import.gd`, #92): ogni superficie del `.glb` il cui materiale si chiama come un `.tres` della libreria prende quello condiviso (il `.001` dei doppioni di Blender si ignora); un nome sconosciuto resta com'è e dà un avviso con il nome del file. Gli script di `blender/` leggono colore, ruvidità e metallo dagli stessi `.tres`, così in Blender si vede già l'aspetto del gioco.
- I sorgenti `.blend` stanno **fuori** da `res://` (per esempio in `blender/` alla radice del repo), altrimenti Godot prova a importarli da solo.
- L'import funziona anche headless (`godot --headless --path . --import`), quindi la pipeline può girare in CI.
- Nel progetto: gli script in `blender/` (vedi `blender/README.md`) rifanno i modelli; i test in `test/import/` controllano materiali condivisi, nomi sconosciuti, suffissi, assi, scala e budget di triangoli.
- **Prestazioni** (prototipo di #90, 1080p, RX 6800 XT): 5,5–7,6 ms di GPU con tutti gli effetti, ~1 ms senza; quasi tutto è delle ombre morbide in qualità Ultra (~4,8 ms), SSAO + SSIL + bagliore insieme < 1 ms.

**Asset da produrre:** l'elenco completo, per personaggi, negozi per livello, città, tuo negozio, retrobottega e carte, è nella guida di stile (§8). Ogni asset arriva con la sua scena visiva (§12.6).

---

## 14. Roadmap a milestone

| # | Milestone | Contenuto | "Fatto" quando… |
|---|---|---|---|
| **M0** | Base del progetto | struttura cartelle, autoload (`Game`, `SaveSystem`, `EventBus`, `Settings`, `CardArt`) e `Run` vuoti, `tr()` e CSV lingue, player in prima persona in una stanza grigia | ci si muove e si interagisce con un cubo |
| **M1** | Furto e acquisto | negozio singolo, scaffali con bustine, ruba/prendi/paga, tasche | si possono rubare e comprare bustine |
| **M2** | Stealth | commesso con `VisionCone`, sospetto, flagrante, 3 richiami, cacciata e porta chiusa | si può essere cacciati da un negozio |
| **M3** | Giornata | strada con il tuo negozio + 2 negozi, scivolo, deposito, timer, chiusura | loop giorno → sera → resoconto → nuovo giorno |
| **M4** | Carte e vendita | generazione procedurale set/carte, banco da lavoro, pickup con conferma | si aprono bustine e si guadagna |
| **M5** | Potenziamenti | tablet con la scheda Potenziamenti, prime categorie (tasche, scarpe, occhiali, radar, espansione retrobottega), salvataggio | il primo loop incrementale è completo e giocabile |
| **M6** | Magazzino | Ferramenta, griglia e livelli del retrobottega, costruzione in prima persona, nastri, baia, scrivanie e sbustatori | lo spacchettamento si automatizza |
| **M7** | Box e chiavi | vetrinette, chiave nascosta, trasporto box, scorte dei negozi | si possono rubare box |
| **M8** | Sicurezza avanzata | controllori, telecamere, livelli negozio | negozi potenziati più difficili |
| **M9** | Vendita avanzata | scala dei veicoli, smistatori (anche programmabile), nastro al veicolo, Centralina, bancone con il tuo commesso e clienti, duplicatore | il negozio guadagna anche mentre sei fuori |
| **M9a** | Furti massicci | aspiratore, granata risucchiatutto, Banda | si rubano migliaia di bustine al giorno |
| **M9b** | Città e Banda | nuove vie, corriere e droni, bracci meccanici, set multipli, album | progressione a medio termine |
| **M10** | Finale, prestigio e rifinitura | villa e cartellone a termometro, scena finale e statistiche, cambia città, Notorietà, difficoltà, trofei e traguardi, bilanciamento, audio, lingue extra | loop infinito |

**MVP giocabile = M0–M5.**

---

## 15. Decisioni prese e domande aperte

**Decise:**
- Prima persona.
- Stile grafico cartoon 3D curato, approvato sul prototipo di #90: forme smussate, materiali condivisi al posto della palette, faccia dei personaggi dipinta da shader con tre espressioni, colore del negozio per livello, luce d'interno con ombre morbide e AgX. Anche le creature delle carte seguono il cartoon (parti modulari smussate, ≤ 3.000 triangoli). Regole nella guida di stile `docs/art-style.md` (§1, §7.2, §13).
- Il tuo negozio a inizio strada; tasche svuotate nello Scivolo, o consegnate a Corriere e Droni (§3.4, §9.5.1). Niente scivoli a metà strada.
- Veicolo di vendita nel retrobottega: vendita manuale con conferma in qualunque momento; vendita automatica con la Centralina (§5.2, §5.3).
- Scala dei veicoli: pickup → furgone → camion → tir → elicottero → UFO → astronave (§5.2).
- Clienti solo di giorno (cartello su APERTO), appena compri "Apri il bancone", con il tuo commesso in cassa; nessuno entra se gli espositori sono vuoti (§5.4).
- Clienti senza gusti: 1–3 carte a caso, +30% anche sulle copie, fuori dalla saturazione del mercato; speciali solo Riccone (paga il doppio) e Influencer (+30% di clienti il giorno dopo). Un guadagno in più del 12–19%, che cala al 4–8% a fine partita, anche se passa da loro gran parte dell'incasso (§5.4).
- Il tuo negozio cresce con un'unica scala a 5 livelli (§5.4).
- Asta illegale: evento raro di fine giornata sulla carta più cara rimasta negli espositori, pagata da 1,6 a 9,3 volte (§5.4).
- Negozio pieno = linea ferma, lo risolve il giocatore con uno Splitter, che manda tutto dall'altro lato se uno è pieno (§6.4).
- Retrobottega a griglia che cresce per livelli; spazio dimensionato sui macchinari di ogni fase (§6.1).
- Macchinari comprati alla Ferramenta Industriale, il negozio di fronte al tuo (§6.3).
- Smistatore programmabile: tre cassette, una per uscita, su cui si trascinano gli adesivi delle carte volute; conta l'ordine delle cassette e l'ultima prende tutto il resto. 8 adesivi, nessuna "e", niente filtro per set né per tendenza; il vassoio sotto la carta prende il colore dell'uscita (§6.4).
- Macchinari, clienti e vendita automatica lavorano anche mentre rubi; macchinari e veicolo anche la sera (§6.7).
- Una sola simulazione a tick, uguale dentro e fuori dal retrobottega; la scena è solo una vista. Carte come oggetti singoli, nastri da 2/4/8 oggetti/s, linea automatica con 3 uscite; deterministica, niente guadagni a gioco chiuso (§6.7).
- La giornata inizia girando il cartello APERTO/CHIUSO sulla vetrina del tuo negozio (§2).
- Duplicatore di carte a probabilità, potenziabile; niente copie di copie, copie escluse dall'album ma vendibili a tutti (§6.8).
- Niente fornitore: le bustine arrivano solo rubando o comprando; per le grandi quantità ci sono aspiratore, granata risucchiatutto e Banda (§3.8).
- Aspiratore a ritmo costante, con le bustine che ondeggiano senza ruotare; il rumore conta solo per chi ti ha in periferia (§3.8 A).
- Vortice della granata che cambia col raggio: Tromba d'aria, Sciacquone, Buco nero (§3.8 B).
- Dopo la granata decide il rumore: se qualcuno la sente, sirena e 7 s per uscire prima della saracinesca; se scappi il negozio resta aperto, se non ci riesci chiude fino a domani. Se nessuno la sente non succede niente. Granata silenziosa a 4 livelli (§3.8 B).
- Giornata da 4 a 10 minuti (Sveglia presto); di giorno furti e, volendo, bustine al banco, espositori e veicolo a mano; tutto il resto la sera (§2, §3.2).
- Scorte dei negozi finite, rifornite ogni mattina (§3.7).
- 11 set per città da 120 carte, con più Segrete e Leggendarie nei set avanzati; il primo negozio che raggiunge un livello porta un set, il secondo l'altro (§7.1).
- Set vecchi sul 20% degli scaffali, "Vecchie edizioni": un solo set al giorno per negozio, a caso (§7.1).
- Fiera: 2 set esclusivi che si alternano, uno a settimana (§7.1).
- Uno stile grafico per livello: Classico, Fumetto, Pixel, Neon, Museo e, alla Fiera, Schizzo (§7.2).
- Sulla carta lo stile cambia solo l'illustrazione, il resto ha sempre il colore della rarità; la bustina invece ha una confezione propria per ogni stile (§7.2).
- Gli 11 set della prima città, con nomi, accessori, sfondi e colori (§7.1).
- Gli stessi 11 set in ogni città, perché le illustrazioni disegnate hanno lo sfondo dentro; l'Album continua dopo il cambio città (§7.1).
- Carte identiche per tutti i giocatori, in ogni città e in ogni partita (§7.1).
- 10 titoli per set; frasi buffe solo per le 122 Segrete e Leggendarie della prima città, nell'Album; nessun effetto sulle carte (§7.2).
- Completare un set non dà bonus, solo un traguardo: 11 per i set della prima città più uno per averli tutti. Le carte messe nell'album non si possono togliere (§7.4).
- Giorni della settimana: si parte di lunedì; Fiera la domenica, Saldi del giovedì il giovedì, sommati alla Parlantina; l'HUD mostra "Lun · Giorno 6" (§3.2).
- La Statua cresce senza limite: statuetta in negozio, poi davanti alla porta, dall'8° acquisto monumento nella piazzetta all'inizio della strada, chiusa dalle case (§9.8).
- Merce comprata al bancone con un segno "comprata" che passa a carte e copie, per contare l'incasso da compravendita (§3.5).
- Traguardi: 32 senza vantaggi (12 dei set e 20 scherzosi), una volta per partita, anche sovrapposti alle Polaroid; sulla Lavagnetta dei traguardi a gessetto nel locale davanti, accanto alla Mensola, da vicino con E e da scorrere; quelli da sbloccare sono "???" con il conteggio in cima; un post-it storto quando se ne sblocca uno (§2.4).
- Album con un posto per numero che raccoglie anche le singole varianti; il Raccoglitore tiene ciò che manca e lascia passare doppioni e copie. "Manca nell'album" guarda solo il numero (§6.4, §7.4).
- A mano: l'Album è un librone su un leggio accanto al banco da lavoro, dove si porta il mazzetto e si sceglie da una griglia (§7.4).
- Errori di stampa di valore diverso: nome ×3, Attacco/Difesa ×5, illustrazione capovolta ×7; si vedono anche nel mazzetto dell'Album, ma l'etichetta compare solo a cose fatte (§7.2, §7.4).
- Moltiplicatori dei set per livello del negozio (§7.1) e curva di bilanciamento verso la villa (§8.1).
- Sbustatori comprati una volta, tutti uguali, con la loro scrivania, nessuno stipendio; scala di velocità poi bracci meccanici (§6.5, §9.6).
- Leggendarie uniche: 5 carte fuori dai set, una per stanza segreta, da 250 €. Furto lento dalla teca; lasciarlo a metà fa suonare l'allarme. Pagina speciale nell'Album che non si completa; il Duplicatore non le copia (§7.5).
- Casinò sotto la Via delle fumetterie, solo di sera: una porta in un vicolo e una parola d'ordine, scritta su un biglietto in una delle prime 3 stanze segrete; trovata una volta vale in ogni città (§3.11).
- Roulette europea con le probabilità vere: si punta una carta, se vince torna col timbro dorato ×2, ×3 o ×36, che si può rigiocare fino a ×36 in tutto; le copie non si puntano, e il timbro resta visibile nell'Album senza contare come variante (§3.11, §7.2).
- Blackjack con le 48 Comuni del set base, solo "carta" e "sto": il banco sta su ogni 17, il blackjack paga ×2,5, vantaggio del banco dal 3,1% in su. Il timbro può avere un decimale (§3.11).
- Passanti in strada, 1 su 4 con una bustina o una carta che sporge: si sfila da dietro mentre camminano, nessuno ti becca, la sera hanno le tasche vuote (§3.9).
- Stanze segrete: 5 negozi per città scelti a caso, uno tra i primi 2; dal livello 2 e restano potenziando. Si aprono con una leva camuffata da bustina; se ti vedono vale come un furto e il passaggio resta chiuso (§3.10).
- Casinò nascosto con roulette e blackjack veri: si puntano carte, mai soldi. Niente classificazione ufficiale per età: il gioco esce su Steam, che non la chiede; si compila comunque il suo questionario (fonti e rischi in `docs/eta-consigliata.md`, #288).
- 3 richiami per qualunque negozio, in tutto e non per commesso; anche il controllore ne dà 1 alla volta (§4.3).
- Nessuna confisca: chi ti prende non ti toglie mai le bustine in tasca o nel sacco; torna sullo scaffale solo l'oggetto rubato che hai in mano, box compreso (§4.3).
- Controllore: guarda sempre, giro fisso per la giornata. Telecamere: fanno scattare l'allarme e il commesso ti insegue; se ti raggiunge è 1 richiamo, se esci prima niente (§4.4).
- Commessi con tre caratteri (Distratto, Curioso, Girovago), sempre più numerosi e mescolati col livello del negozio; 0,4 s di grazia prima del flagrante (§4.1, §4.4).
- Specchi antitaccheggio sopra gli scaffali per capire chi ti guarda, nessun indicatore sull'HUD (§4.1).
- Cacciata con scena completa la prima volta nella giornata, lampo le successive (§4.2).
- Coni invisibili all'inizio, visibili con gli Occhiali speciali; i muri li bloccano anche negli occhiali (§9.1.3).
- Il gioco è rubare; giocare comprando è possibile ma molto più difficile e lungo circa il doppio, e il gioco non lo spiega (§3.5).
- Primo giorno: un Foglietto con cinque cose da fare, staccato dalla Bacheca; il gioco dice cosa fare e con quale tasto, mai come. Orologio fermo fino al primo Scivolo, Segreta garantita solo il primo giorno, prima sera compresa (§2.2).
- Bacheca con 12 Polaroid scattate in automatico: 14 momenti la prima volta nella partita più ogni obiettivo finale, in posa e viste da fuori; le altre nella scatola. Nessun vantaggio, seguono il giocatore nel cambio città (§2.3).
- I trofei delle città stanno sulla Mensola dei trofei, nel locale davanti, separata dalla Bacheca (§2.1).
- Obiettivo finale: comprare la villa in fondo alla strada (60 M €); sblocca il cambio città; un trofeo diverso per città (§2.1).
- Finale: si compra solo di sera; si sale a piedi il vialetto tra i cartonati dei personaggi che applaudono e ci si tuffa nella piscina di carte (~45–60 s, saltabile); statistiche sul rogito "Atto di acquisto" con timbro "VENDUTO", poi incorniciato sulla Mensola dei trofei; titoli di coda solo la prima volta; scelta con due post-it; chi continua si sveglia la mattina dopo e può visitare la villa. Stessa scena per yacht, castello e isola, con il rogito della città più una riga per tutta la partita (§2.1).
- Prestigio con difficoltà crescente, tetto alla 3ª ripartenza; città più dure ma più brevi, da 17 ore a circa 7 (§9.8).
- Notorietà: quantità fissa per l'obiettivo finale più un bonus velocità a fasce di giorni; niente in più per chi resta a fare soldi (§9.8).
- Il valore delle carte sale da solo con la Notorietà guadagnata, +15% a punto fino a ×12, e i prezzi dei negozi lo seguono (§9.8).
- 12 bonus permanenti da 62 punti in tutto, quasi sempre pezzi avuti in anticipo; si spende solo al cambio città, poi resta la Statua (§9.8).
- Aspetto delle carte: colore della rarità su tutta la carta più stelle, creature 3D cartoon da parti modulari, smussate e con i materiali condivisi; Full art solo per Segrete e Leggendarie; errori di stampa come dati sbagliati, non segnalati (§7.2).
- Apertura delle bustine a mano: strappo con il mouse, carte normali distribuite da sole, scalata delle stelle sulla carta dello slot raro; raffica con freno da Ultra rara in su (§6.2).
- Bustina da 3 Comuni, un jolly che può dare qualunque rarità e uno slot raro; Bustina d'oro 1 su 1.000 con 5 carte almeno Ultra rare (§7.2).
- Olografiche 4% di tutte le carte, Full art 5% di Segrete e Leggendarie, errori di stampa 1 su 1.000, cumulabili (§7.2).
- Il jolly Raro o superiore arriva coperto e ha la sua scalata; la Bustina d'oro ne ha 5 in fila (§6.2).
- Valore medio della bustina salito da ~3,3 a ~4 €, prezzi in negozio invariati: comprare a prezzo pieno è una scommessa che va male 2 box su 3 (§3.5, §8.1).
- Costruzione nel retrobottega in prima persona, griglia intorno al mirino; pezzi comprati nel menu dei Pezzi da montare, niente area di consegna; curve automatiche, nessun pezzo curva; macchinari con ingresso dietro e uscita davanti tranne la scrivania sbustatore; si ruotano anche da piazzati; ruotare e smontare i pezzi piazzati solo in modalità costruzione; i nastri trascinano il giocatore; colli di bottiglia solo a vista (§6.1).
- Pezzi da montare in un tablet tirato fuori con Tab: lista per livello del retrobottega, livelli futuri bloccati in fondo, clic per prenderli in mano; scheda Ferramenta per comprare col Catalogo online (§6.1).
- Salvataggio solo automatico; chi esce di giorno ricomincia la giornata da quando ha girato il cartello, di sera riprende dal punto esatto. 3 partite separate, nessun ritorno a giorni passati, copie nascoste delle ultime 3 mattine solo per i file rovinati (§12.5).
- Ordine di sblocco: il livello del retrobottega apre tutti i gruppi di potenziamenti, dentro un gruppo si compra liberamente e per espandere bastano i soldi; si vede solo il prossimo gruppo. Aspiratore → Banda → granata. Un negozio non supera mai il livello del retrobottega (§9.0).
- Un solo tablet per comprare tutto: I miei pezzi, Ferramenta e Potenziamenti. Di giorno è appeso nel retrobottega e si guarda soltanto, la sera si apre ovunque; potenziamenti in una lista sola dal meno caro, con le cose mai viste in cima e quelle al massimo chiuse in fondo; al bancone della Ferramenta si usa lo stesso tablet (§6.3, §9.0).
- Guanti calamita: primo gadget, rubano a distanza una bustina alla volta e in silenzio (§9.1.4).
- Corriere e droni sono una sola scala di trasporto: i droni ti seguono, bici e motorino vengono davanti al negozio in cui entri, senza tasto per chiamarli; il carico glielo consegni tu con [E]; Sciame e Drone cargo restano comodità (§9.5.1).
- Niente complici: Palo, Hacker e Compratore tolti per ora. La Banda resta un'automazione a parte, con ladri, Banda addestrata, Banda furtiva e Capobanda (§9.5).
- Primi 20 giorni: retrobottega 2 verso il giorno 5–6, primo sbustatore al 7, retrobottega 3 al 13–14, aspiratore al 15–16, retrobottega 4 al 22–25; listino completo dei livelli 1–3 (§8.2).
- Box da 12 bustine: un bonus, non una tappa obbligata (§3.6).
- Deposito senza limiti e senza penalità: le bustine non aperte restano lì. Il freno è il prezzo delle sigillate, 40% del prezzo in negozio (box 45%): aprire rende in media 2,5 volte tanto (§5.1, §5.2).
- Chi compra si regge su Parlantina (fino a −30%) e Carrello della spesa da 10 oggetti, dal retrobottega 2, e su Tutto lo scaffale dal 4 (§3.5).
- Tutto lo scaffale: si sceglie quante bustine per set, non quali; niente Radar nella schermata, consegna subito nel Deposito, scorte del negozio consumate fino al mattino dopo (§3.5).
- Bilanciamento provato con un simulatore: villa a 60 M € verso il giorno 100, ~17 ore, chi compra circa il doppio; retrobottega 6 a 4 M €; listino dei livelli 4–6 (§8.1, §8.3).
- Comodità economiche: 29.000 € in tutto al livello 4, 300.000 € al 5, 500.000 € al 6. Non allungano la partita; il Radar serve soprattutto a chi gioca comprando (§8.3, §9.1.2).
- Secondo veicolo: un gemello che migliora insieme al primo, 150.000 € (§5.2).
- Le nuove vie si aprono gratis e a sorpresa con i retrobottega 5 e 6 (§9.4).
- Città: strada dritta con il tuo negozio all'inizio e la villa su una collinetta in fondo, cancello chiuso ai piedi; 8 lotti da 20 m, strada piena di palazzine attaccate dal primo giorno, senza varchi; negozi uguali dentro e fuori, che crescono soprattutto in profondità e ai lati prendono il posto delle palazzine. Due traverse da 6 lotti, Via delle fumetterie e Galleria, chiuse da "Lavori in corso" fino all'apertura; la Fiera in una piazza in fondo alla Galleria. Nessuno Scivolo nelle nuove vie (§3.1).
- Livelli infiniti dal retrobottega 7: ×1,5 a livello per scarpe, droni e Overclock (§8.3).
- Nel veicolo 1 carta occupa 1 slot, così la sua capienza conta davvero (§5.2).
- Saturazione: ogni carta uguale venduta nello stesso giorno vale l'1% in meno della prima, minimo 40% (§7.3).
- Corriere più lento (75 e 45 s), altrimenti i droni non aggiungono niente (§9.5.1).
- Lingue: IT, EN, ES, FR, DE, PT-BR al lancio (§11).
- Audio: NPC che borbottano sillabe inventate con interiezioni universali ("Ah!", "Mh?", "EHI!"), niente doppiaggio; musica legata ai luoghi con la radio del negozio, nessuna musica di tensione; i suoni che servono a giocare sono in 3D e stanno sopra tutto; interfaccia con suoni di carta; musica royalty-free ed effetti CC0 (§10.3).
- Comandi: WASD, Shift scatto, Spazio salto, C/Ctrl accovacciarsi, Q rimette via il pezzo, V occhiali; tutto rimappabile, niente controller nella prima versione (§10.1).
- Accovacciarsi: lento, nasconde dietro le cose basse, zittisce le scarpe a razzo; il Curioso si insospettisce se ti vede accovacciato (§10.1).
- Accessibilità: mai un'informazione solo col colore; sottotitoli dei suoni con direzione, opzione "premi una volta" per ogni azione da tenere premuta, comfort (oscillazione, scuotimento, lampi, testo); niente rallentamento del tempo (§10.2).
- Architettura: tutta la partita in un solo `Run` di dati senza nodi, pochi autoload sottili (`Game`, `SaveSystem`, `EventBus`, `Settings`, `CardArt`); vendite e clienti dentro il tick; le scene chiedono azioni, leggono lo stato e ascoltano i fatti; NPC solo nelle scene (§12.2).
- Un'unica scena per tutta la città, NPC attivi solo vicino al giocatore (§12.4).
- Illustrazione su tutte le carte: piccole tutte in memoria (~160 MB), grandi al massimo 64 (~128 MB), preparate in sottofondo con una faccia semplificata nell'attesa (§12.4).
- Coop fino a 4 giocatori fuori dalla prima versione, ma l'architettura resta adatta (§12.2).
- Menu e HUD nello stile Cartoleria: carta, post-it e nastro adesivo, scritto a mano con segni e timbri rossi; i pezzi cadono storti e si raddrizzano, i numeri si riscrivono con un tremolio (§10).
- Resoconto serale: uno scontrino unico stampato riga per riga (bottino, incassi e totale, notizie, eventi speciali, in tendenza), circa 8 s; timbro "RECORD!" con il record di prima; Spazio stampa tutto, poi strappa lo scontrino. Si legge girando il Cartello e strappandolo comincia la giornata dopo (§5.5).
- Città dopo la prima: stessa pianta e distanze, cambia solo l'esterno secondo un tema legato all'obiettivo (provincia, mare, montagna, tropicale dalla 4ª); in fondo alla strada sempre un cancello con agente e termometro; nomi inventati uguali in tutte le lingue; un brano della strada per tema; modellini con targhetta sulla Mensola dei trofei, isole uguali dalla 4ª (§2.1, §3.1).

**Aperte:**
- Nessuna al momento.
