# Come testare in automatico la logica in Godot 4.8

Ricerca per l'issue #3 (figlia della mappa #1). Data: 15 dicembre 2026.

**Domanda.** Quale strumento usare per i test automatici della logica di gioco in GDScript su Godot 4.8: generazione deterministica delle carte da seed (`CardDB`), calcolo dei prezzi, simulazione a tick della logistica (`WarehouseSim`). Il progetto è su Godot 4.8 (`config/features=PackedStringArray("4.8", ...)` in `project.godot`).

## Risposta breve

**gdUnit4**, presa dal ramo che supporta Godot 4.7+ (v7, oggi `master`; in alternativa l'ultima v6.2.x, verificando che giri su 4.8). Motivi: è l'unico dei due framework principali che **testa già Godot 4.8 nella propria CI** (prima con 4.8.dev/rc, ora sta passando a `4.8-stable`), è molto attivo (commit e release ogni poche settimane), gira headless da riga di comando con report JUnit/HTML e ha una GitHub Action ufficiale. GUT è una buona alternativa ma oggi dichiara supporto solo fino a Godot 4.7.

Attenzione: Godot 4.8-stable è uscito il 10 dicembre 2026, cinque giorni fa. **Nessuno dei due framework ha ancora una release che dichiari ufficialmente "4.8-stable" come supportata.** Vedi la sezione "Incertezze".

## Il quadro su Godot 4.8

- Godot `4.8-stable` pubblicato il 2026-12-10 ([release godotengine/godot](https://github.com/godotengine/godot/releases/tag/4.8-stable)).
- Le regressioni tipiche tra versioni minori di Godot toccano proprio i framework di test: per esempio Godot 4.7 ha introdotto un controllo più rigido sui tipi di ritorno, che ha costretto GUT a cambiare il comportamento dei "doubles" (release note di [GUT 9.7.0](https://github.com/bitwes/Gut/releases/tag/v9.7.0)) e gdUnit4 a richiedere le nuove `directory_rules` dei warning ([migrazione v7](https://github.com/godot-gdunit-labs/gdUnit4/blob/master/documentation/doc/_first_steps/migration-v7.md)). Quindi conta molto chi sta già testando su 4.8.

## Confronto

| | gdUnit4 | GUT (Godot Unit Test) | Script "fai da te" (`-s`) |
|---|---|---|---|
| Repo | [godot-gdunit-labs/gdUnit4](https://github.com/godot-gdunit-labs/gdUnit4) (ex MikeSchulze/gdUnit4) | [bitwes/Gut](https://github.com/bitwes/Gut) | nessuno |
| Supporto dichiarato | v6.2.x: Godot 4.5 → 4.7.1; `master` (v7.0.0): 4.7, 4.7.1, **4.8.dev7** ([README, Compatibility Overview](https://github.com/godot-gdunit-labs/gdUnit4#compatibility-overview)) | 9.7.1 (ramo `godot_4_7`): 4.7.x; `main`: 4.6.x ([README](https://github.com/bitwes/Gut#readme)). Nessun ramo o issue su 4.8 | quello del motore |
| CI propria su 4.8 | Sì: la matrice testa `4.7`, `4.7.2`, `4.8-rc2`; è aperto il task automatico per passare a `4.8-stable` ([issue #1566](https://github.com/godot-gdunit-labs/gdUnit4/issues/1566), [ci-pr.yml](https://github.com/godot-gdunit-labs/gdUnit4/blob/master/.github/workflows/ci-pr.yml)) | Il repo non ha workflow GitHub Actions (`.github/workflows` assente) | n/a |
| Attività | Ultimo push 2026-12-15; release v6.2.0 (lug), 6.2.1 (ago), 6.2.2 (ott), 6.2.3 (1 nov 2026) ([releases](https://github.com/godot-gdunit-labs/gdUnit4/releases)) | Ultimo push 2026-08-18; release 9.6.0 (feb), 9.7.0 (giu), 9.7.1 (9 lug 2026) ([releases](https://github.com/bitwes/Gut/releases)) | n/a |
| Riga di comando | `addons/gdUnit4/runtest.sh -a res://test` (Windows: `runtest.cmd`), Godot indicato da `GODOT_BIN` o `--godot_binary`. Exit code 0 / 100 (fallimenti) / 101 (warning). Report `index.htm` + JUnit `results.xml` ([doc CLI](https://godot-gdunit-labs.github.io/gdUnit4/latest/advanced_testing/cmd/), [runtest.sh v6.2.3](https://github.com/godot-gdunit-labs/gdUnit4/blob/v6.2.3/addons/gdUnit4/runtest.sh)) | `godot -s addons/gut/gut_cmdln.gd -d --path . -gdir=res://test/unit -ginclude_subdirs -gexit -gjunit_xml_file=results.xml`. Exit code 0 / 1 ([doc Command Line](https://gut.readthedocs.io/en/latest/Command-Line.html)) | `godot --headless -s res://test/run.gd`, uscita con `quit(codice)` |
| Headless | Supportato di default; il vecchio flag `--ignoreHeadlessMode` è deprecato e senza effetto. In headless avvisa solo che i test che dipendono dal rendering (screenshot, texture di viewport) non funzionano ([GdUnitTestCIRunner.gd](https://github.com/godot-gdunit-labs/gdUnit4/blob/master/addons/gdUnit4/src/core/runners/GdUnitTestCIRunner.gd)) | Da 9.6.0, se gira headless ignora `pause_before_teardown` ed esce da solo a fine test ([release 9.6.0](https://github.com/bitwes/Gut/releases/tag/v9.6.0)) | Sì |
| CI | GitHub Action ufficiale [gdUnit4-action](https://github.com/godot-gdunit-labs/gdUnit4-action) (v1.4.3, nov 2026) che scarica Godot, esegue i test e pubblica il report | Nessuna action ufficiale: si scarica Godot a mano nel workflow e si lancia il comando sopra | Come GUT |
| Classi di sola logica | Suite `extends GdUnitTestSuite`, assert fluenti (`assert_int(x).is_equal(5)`), test parametrizzati, mock/spy, benchmark in arrivo | Script `extends GutTest`, assert classici (`assert_eq`), test parametrizzati, doubles/stub, doubling dei singleton (`Time`, `OS`...) | Solo `assert()` o controlli a mano, nessun report |
| Scene | "Scene runner" per caricare una scena, simulare input, attendere segnali e frame | Si aggiungono nodi con `add_child_autofree`, simulazione input, attese su segnali/frame | A mano |
| Editor | Pannello nell'editor + menu "Crea test" | Pannello nell'editor; estensione VS Code | Nessuno |

## Cosa serve a Steal&Sleeve

I primi target di test sono logica pura, senza rendering:

- `CardDB`: stessa seed → stesse carte. È un test parametrizzato ("per questi seed, l'output è questo"); entrambi i framework lo fanno bene.
- calcolo prezzi: funzioni pure, test con tabelle di casi.
- `WarehouseSim`: simulazione a tick indipendente dal rendering (SPEC, "La logistica è simulata a tick discreti"). Se la simulazione espone un metodo tipo `step()`/`tick()` chiamabile a mano, si testa come una classe normale, senza aspettare frame veri.

Quindi la differenza tra i framework non sta nelle funzioni di base, ma in: **supporto a Godot 4.8 oggi**, comodità in CI, manutenzione. Su tutti e tre gdUnit4 è avanti.

Lo script "fai da te" (`extends SceneTree` lanciato con `godot --headless -s`) funziona senza dipendenze e non si rompe con gli aggiornamenti di un addon, ma non ha report, test parametrizzati, mock né output leggibile. Ha senso solo come ripiego temporaneo se entrambi gli addon dessero problemi su 4.8.

## Raccomandazione

1. Usare **gdUnit4**. Installarlo in `addons/gdUnit4`, test in `res://test/`.
2. Versione: provare per prima l'ultima **release v6.2.x** (v6.2.3), che è stabile; se dà errori su 4.8, passare a `master` (v7, che dichiara 4.8.dev7 ed è già testato in CI su 4.8-rc2) o alla prima release v7 appena esce. Da v7 serve la regola `debug/gdscript/warnings/directory_rules` che esclude `res://addons/gdUnit4` se il warning `inferred_declaration` è attivo.
3. Locale: `runtest.cmd -a res://test` con `GODOT_BIN` impostato. CI: `gdUnit4-action` su GitHub Actions.
4. Progettare `CardDB`, prezzi e `WarehouseSim` come classi senza dipendenze dalla scena (dati in ingresso, risultato in uscita; il tick chiamabile a mano), così i test restano veloci e girano headless.

GUT resta il piano B: ha più storia, documentazione ampia e assert semplici; se gdUnit4 desse problemi, si passa a GUT ramo `godot_4_7` (verificandolo su 4.8).

## Incertezze

- **Nessuna release di nessuno dei due framework dichiara ancora 4.8-stable.** Il segnale più forte è la CI di gdUnit4 già verde su 4.8-rc2 e il task in corso per 4.8-stable; non ho eseguito di persona i test su 4.8-stable. Va confermato con una prova reale: installare l'addon e far girare un test banale headless.
- Non è verificato se GUT 9.7.1 funzioni su 4.8: il README non lo dichiara e non ho trovato issue né rami dedicati.
- L'attività di GUT è più lenta (nessun push da agosto 2026), ma il progetto non è archiviato: "più lento" non vuol dire "abbandonato".
- Altre opzioni (es. WAT) non sono credibili: WAT non riceve push da luglio 2023 ([AlexDarigan/WAT](https://github.com/AlexDarigan/WAT)).
