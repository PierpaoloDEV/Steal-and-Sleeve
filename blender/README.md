# Sorgenti Blender

Qui stanno i sorgenti dei modelli (SPEC §13). Il file `.gdignore` tiene questa cartella fuori dall'import di Godot.

Ogni modello ha uno script che lo costruisce e lo esporta, così si può rifare da zero:

```
blender -b -P blender/models/shelf_small.py
```

Lo script salva il `.blend` accanto a sé e il `.glb` in `assets/models/`. Al prossimo avvio, o con `godot --headless --path . --import`, Godot lo importa e sostituisce il materiale `palette` con `assets/materials/palette.tres`.

- `palette.py`: i 64 colori, con nomi come `wood_3`. Per cambiarne uno, modificalo qui e lancia `blender -b -P blender/make_palette.py`, senza riesportare i modelli.
- `pipeline.py`: scatole con le UV sulla palette, il materiale `palette` e l'export con i parametri giusti.
- `fixtures/import_check.py`: il modello di prova usato dai test in `test/import/`.

Se modelli a mano in Blender, segui le stesse regole:
- 1 unità = 1 m, con l'origine alla base.
- Il fronte guarda la vista frontale (−Y).
- Usa un solo materiale chiamato `palette`, con la texture in *Closest*.
- Per le collisioni usa i suffissi `-col`, `-colonly` e `-convcol`.
