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

**Esito:** da decidere con l'utente.
