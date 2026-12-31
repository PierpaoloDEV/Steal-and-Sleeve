# Prototipo: creature nuove, fotografate prima in Blender (#228)

Da buttare. Domanda: se le creature delle carte si preparano prima in Blender e si salvano come immagini, vengono meno monotone di quelle montate nel gioco?

Sei carte del set base, una per rarità, con sei corpi diversi: cane coi bigodini, lumaca in un vaso di gerani, uccello con la cassetta della posta, idra in assemblea, ciclope col citofono, drago antenna. Cornice, sfondo e testi sono quelli del prototipo Scrigno (`../card_direction`, #221): di nuovo c'è solo la creatura ritagliata.

```
blender -b --factory-startup -P creatures.py -- tutte <cartella> 1024 128
godot --path ../.. res://prototypes/card_creatures/main.tscn -- --out=C:/tmp/carte
```

Blender scrive PNG; in `renders/` ci sono gli stessi convertiti in WebP (qualità 88). Confronto con oggi in `screenshots/`.

**Misure:** 52–130 KB per creatura a 1024 px, 29–100 KB a 640 px (qualità 85). Per 1.320 creature sono circa 70–110 MB, stimati da queste sei.

**Limiti:** le sei creature sono modellate una per una e superano i 3.000 triangoli. Per 1.320 servono corpi con parametri e parti intercambiabili. Provato solo lo stile Classico, senza Full art né olografiche.

## Seconda prova: illustrazioni intere, in tema col set

Richiesta dell'utente: provare anche carte disegnate, mostri dentro il condominio, immagini caricate dal disco. Tre scene (porta del vicino, corrimano delle scale, ascensore), ognuna in 3D (Cycles) e disegnata: stessi modelli, ma colori a tre toni, tratteggio e linee a inchiostro (EEVEE e Freestyle).

```
blender -b --factory-startup -P scenes.py -- <porta|scale|ascensore> <3d|disegno> <cartella> 1
godot --path ../.. res://prototypes/card_creatures/scenes.tscn -- --out=C:/tmp/carte
```

Ogni scena è fatta di due immagini 1024x940 (in `renders/` convertite in WebP, qualità 86): `_full` tutta la scena, `_cut` solo la creatura, che dalla Rara in su va sopra la cornice. Confronto in `screenshots/scene.png`.

**Misure:** `_full` 46–81 KB, `_cut` 37–81 KB; circa 6 ms per aprire ogni file (RX 6800 XT, file già in cache). Per 1.320 carte circa 100 MB, stimati da queste tre.

**Limiti:** con lo sfondo dentro l'immagine non si possono più rimescolare "chi" e "dove" nelle altre città (SPEC §7.1). Il pelo disegnato sembra ancora un po' fatto di foglie.

**Esito (utente, 2026-12-31):** piacciono le scene disegnate; da cambiare l'impaginazione.

## Terza prova: tre impaginazioni a inchiostro

Al posto della Scrigno, tre impaginazioni nello stesso tratto del disegno, con l'illustrazione più grande. Le cornici sono SVG scritti in `layouts.gd`. Le scene sono solo tre: le altre rarità le riusano.

- **1 · Vignetta:** riquadro storto da fumetto, nome su una targhetta in alto, didascalia in basso.
- **2 · Grande scena:** illustrazione quasi a tutta carta, nome su un nastro piatto, dati in un foglio in basso.
- **3 · Figurina:** tipo, stelle, Attacco e Difesa in colonna a sinistra, nome grande in basso.

```
blender -b --factory-startup -P scenes.py -- <porta|scale|ascensore> disegno <cartella> 1 1200
godot --path ../.. res://prototypes/card_creatures/layouts.tscn -- --out=C:/tmp/carte
```

Le immagini alte 1200 sono in `renders/*_alta_*`. Confronti in `screenshots/layout*.png`.

**Da sistemare in produzione:** nell'immagine `_cut` Freestyle disegna anche le linee nascoste dietro gli oggetti della scena (si vede sulla porta, che infatti non la usa).

**Esito (utente, 2026-12-31):** scelta la **3 · Figurina**.

## Figurina sui casi difficili

```
godot --path ../.. res://prototypes/card_creatures/figurina.tscn -- --out=C:/tmp/carte
```

Immagini in `screenshots/figurina.png` e `screenshots/in_mano.png`. Reggono i titoli più lunghi degli 11 set nelle 6 lingue (il peggiore è francese: da 28 a 20 px), il nome più lungo (da 58 a 51 px), Full art, i tre errori di stampa, il timbro COPIA e la carta in mano. Nella Full art olografica i riflessi tingevano stelle e numeri: `holo_full.gdshader` li sfuma verso la colonna.

**Non provato:** gli altri stili dei set, la carta sui nastri e negli espositori, i tempi di montaggio della faccia nel gioco.
