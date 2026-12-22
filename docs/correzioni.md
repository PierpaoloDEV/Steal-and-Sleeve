# Correzioni: seconda parte di sviluppo

> **Da non iniziare adesso.** Queste correzioni si fanno solo quando sono finite tutte le milestone del piano di sviluppo attuale (issue GitHub 89). Fino ad allora il file si può solo leggere o allungare con nuove voci.

Elenco delle correzioni da fare dopo la prima parte di sviluppo, nate provando il gioco. Ogni voce può diventare una issue su GitHub; quando succede, si scrive il numero nella tabella.

Le **domande aperte** vanno decise prima di iniziare la voce. Le **proposte** non sono ancora decisioni.

| # | Correzione | Stato | Issue GitHub |
|---|---|---|---|
| C1 | [Lo scontrino si legge al Cartello, non a inizio sera](#c1--lo-scontrino-si-legge-al-cartello-non-a-inizio-sera) | dopo le milestone | – |
| C2 | [Spacchettare a mano anche di giorno](#c2--spacchettare-a-mano-anche-di-giorno) | dopo le milestone | – |
| C3 | [Strada piena di palazzine, senza spazi vuoti](#c3--strada-piena-di-palazzine-senza-spazi-vuoti) | dopo le milestone | – |

---

## C1 – Lo scontrino si legge al Cartello, non a inizio sera

**Oggi:** appena comincia la sera compare lo scontrino del resoconto e il giocatore resta bloccato finché non lo strappa. Alla chiusura ci sono 30 s per rientrare; chi resta fuori viene riportato a casa e perde quello che ha in tasca.

**Come deve essere:** quando la giornata finisce non compare nessuno scontrino. Se sei fuori vieni riportato nel tuo negozio e prosegui subito con lo spacchettamento e la vendita delle carte. Lo scontrino compare quando provi ad aprire il negozio per passare alla giornata dopo: lo leggi, lo strappi e comincia la giornata nuova.

**Deciso:**
- lo scontrino compare girando il Cartello su APERTO; strapparlo fa partire la giornata dopo;
- chi viene riportato a casa perde le bustine che ha in tasca, come oggi.

**Restano come oggi**, salvo ripensamenti: i 30 s per rientrare dopo la chiusura, il rientro forzato anche per chi è in strada e la conferma del Cartello, che viene prima dello scontrino.

**Fatto quando:**
- [ ] all'inizio della sera non compare nessuno scontrino e il giocatore può muoversi subito;
- [ ] chi è ancora fuori dopo i 30 s si ritrova nel proprio negozio, senza la merce che aveva in tasca;
- [ ] da lì può aprire bustine e vendere carte;
- [ ] girando il Cartello e confermando compare lo scontrino; quando lo strappa comincia la giornata dopo;
- [ ] lo scontrino conta anche gli incassi della sera appena passata, una volta sola;
- [ ] uscendo dalla partita prima di strapparlo, al rientro è ancora sera e il resoconto non è perso.

**Dove toccare:** `scripts/city/city.gd` (`_watch_day`, `_bring_home`, `_show_report`), `scripts/run/run.gd` (`close_shops`, `_stranded`, `_begin_evening`, `_make_report`, `open_shop`), `test/city/day_cycle_test.gd`, `test/run/run_report_test.gd`, `test/run/run_day_test.gd`; SPEC §2, §3.2, §5.5.

---

## C2 – Spacchettare a mano anche di giorno

**Oggi:** al banco da lavoro si aprono bustine solo di sera. Di giorno le aprono soltanto i macchinari della logistica. È una regola voluta dello SPEC ("Giorno = solo furti", §2), quindi va cambiata anche lì.

**Come deve essere:** il giocatore può spacchettare a mano al banco anche durante il giorno.

**Fatto quando:**
- [ ] di giorno, con bustine nel Deposito, il banco apre le bustine come di sera;
- [ ] le carte aperte di giorno finiscono nel vassoio e si ritrovano la sera;
- [ ] se la giornata finisce mentre sei seduto al banco, l'apertura in corso non si rompe e non si perdono carte;
- [ ] la Segreta garantita del primo giorno esce una volta sola, anche se le prime bustine si aprono di giorno.

**Deciso:** aprire le bustine di giorno serve solo a divertirsi e a far vedere al giocatore che si può fare. Quindi:
- l'orologio continua a scorrere mentre si spacchetta;
- si possono aprire anche i box, con le stesse regole della sera;
- prendere il mazzetto, caricare il veicolo e riempire gli espositori restano cose della sera.

**Dove toccare:** `scripts/run/run.gd` (`can_open_packs`, `next_packs`, `can_open_box`, `_first_evening_secret`), `scripts/run/first_day.gd`, `scripts/home/workbench.gd` (`_tray_use`), `test/run/run_bench_test.gd`, `test/city/workbench_test.gd`; SPEC §2, §2.2, §6.2.

---

## C3 – Strada piena di palazzine, senza spazi vuoti

**Oggi:** la strada ha 8 lotti da 20 m separati da vicoletti da 2 m. I lotti senza negozio sono vuoti, con il cartello "Affittasi", e i negozi piccoli hanno spazio libero ai lati. Da questi varchi si vede oltre la strada.

**Come deve essere:** una strada piena di palazzine attaccate l'una all'altra, senza spazi in mezzo. Dove ora c'è "Affittasi" ci deve essere già una palazzina. Le facciate continue chiudono anche la mappa: oltre non si vede niente.

**Fatto quando:**
- [ ] nessun lotto vuoto lungo la strada, dal primo giorno;
- [ ] nessun varco tra una palazzina e l'altra, nemmeno ai lati dei negozi piccoli;
- [ ] camminando lungo tutta la strada non si vede mai il vuoto dietro le palazzine;
- [ ] un negozio nuovo sostituisce la palazzina del suo lotto, e uno potenziato si allarga, senza mai aprire buchi;
- [ ] le palazzine sono abbastanza varie da non sembrare la stessa ripetuta;
- [ ] la villa in fondo si vede ancora dalla porta del tuo negozio (SPEC §3.1).

**A cosa servono oggi gli spazi vuoti** (SPEC §3.1):
- **i lotti "Affittasi"** tengono il posto dei prossimi negozi: si parte con 2 e la strada ne tiene 8;
- **lo spazio ai lati dei negozi** serve a farli crescere: la facciata passa da 8 m (livello 1) a 20 m (Megastore), quanto tutto il lotto;
- **i vicoletti da 2 m** sono solo uno stacco estetico tra le facciate.

Nessuno di questi motivi richiede uno spazio vuoto: il posto lo tengono le palazzine, che vengono sostituite quando serve.

**Deciso:**
- la strada è tutta piena di palazzine fin dal primo giorno, attaccate l'una all'altra;
- quando arriva un negozio nuovo, la palazzina di quel lotto sparisce e al suo posto c'è il negozio;
- se il negozio è più stretto del lotto, ai lati ci sono palazzine strette che riempiono il resto; quando sale di livello lasciano il posto al negozio più largo, fino al Megastore che occupa tutto il lotto;
- i cartelli "Affittasi" spariscono;
- i vicoletti spariscono;
- gli imbocchi delle due traverse restano, perché servono alla issue GitHub 80, ma sopra e dietro la recinzione non si deve vedere il vuoto.

**Dove toccare:** `scripts/city/city.gd` (`LOT_WIDTH`, `LOT_COLUMNS`, `_build_lots`, `_sync_lots`, `_for_rent_sign`), `scenes/city/visual/city_scenery.tscn`, `for_rent_sign.tscn` e `shop_facade_l1…l6.tscn` nella stessa cartella, `scripts/ui/minimap.gd`, modelli nuovi in `blender/`, `test/city/city_test.gd`, `test/city/street_growth_test.gd`, `test/visual/visual_scenes_test.gd`; SPEC §3.1 e `docs/art-style.md`.

---

## Modello per le prossime voci

```markdown
## C4 – Titolo

**Oggi:** cosa succede adesso.

**Come deve essere:** cosa deve succedere.

**Fatto quando:**
- [ ] …

**Domande aperte:**
- …

**Dove toccare:** file e sezioni dello SPEC.
```
