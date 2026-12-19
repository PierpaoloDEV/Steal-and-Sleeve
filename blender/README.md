# Sorgenti Blender

Qui stanno i sorgenti dei modelli (SPEC §13). Il file `.gdignore` tiene questa cartella fuori dall'import di Godot. L'aspetto (forme, bevel, budget di triangoli, colori) segue la guida di stile [`docs/art-style.md`](../docs/art-style.md).

Ogni modello ha uno script che lo costruisce e lo esporta, così si può rifare da zero:

```
blender -b -P blender/models/shelf_small.py
```

Lo script salva il `.blend` accanto a sé e il `.glb` in `assets/models/`. Al prossimo avvio, o con `godot --headless --path . --import`, Godot lo importa e sostituisce ogni materiale con quello condiviso dello stesso nome in `assets/materials/`.

- `pipeline.py`: scatole smussate (`rbox`, con bevel e *Shade smooth by angle*), `join` per unire le parti, `material(nome)` per prendere un materiale della libreria e l'export con i parametri giusti. Stampa i triangoli del modello.
- `models/`: uno script per modello.
- `fixtures/import_check.py`: il modello di prova usato dai test in `test/import/`.

## Materiali

I modelli **non hanno texture né colori propri**: ogni parte usa un materiale **chiamato come uno della libreria** `assets/materials/` (guida di stile §3). In Godot conta solo il nome; all'import lo script `scripts/import/material_post_import.gd` mette al suo posto il `.tres` condiviso, così nessun modello se ne porta dietro una copia e cambiare un `.tres` cambia tutti i modelli, senza riesportarli.

Negli script usa `pipeline.material("wood_light")` (o passa il nome a `rbox`): crea in Blender un materiale con quel nome e con colore, ruvidità e metallo letti dal `.tres`, così in Blender si vede già come sarà nel gioco. Un nome che non è nella libreria ferma lo script con l'elenco dei nomi buoni.

| Famiglia | Nomi |
|---|---|
| Plastica | `plastic_cream`, `plastic_dark`, `plastic_glossy_cream`, `plastic_glossy_yellow` (lucida, con clearcoat) |
| Tessuto | `fabric_shirt`, `fabric_pants`, `fabric_cream` |
| Legno | `wood_light`, `wood_dark` (verniciato, con clearcoat) |
| Vernice | `paint_cream` (cornici, bordi), `paint_wainscot` (boiserie) |
| Metallo | `metal_steel`, `metal_gold`, `metal_brass`, `metal_copper` |
| Stagnola | `foil` (bianca: il colore è quello di vertice o d'istanza della `MultiMesh`) |
| Vetro | `glass` (trasparente), `glass_glow` (lampade, leggermente emissivo) |
| Carta | `paper_cream` |
| Gomma | `rubber_dark` |
| Emissivo | `emissive_warm` (lampadine), `emissive_screen` (schermi) |
| Intonaco | `plaster_warm` (muri), `plaster_ceiling` (soffitti) |
| **Colore del negozio** | `paint_shop`, `fabric_shop`, `plastic_shop` |

- **Il colore del negozio** va sulle parti che lo prendono (fascia dello scaffale, grembiule, insegna): i tre materiali `*_shop` sono verde acqua, il colore del livello 1; il negozio li ridipinge per il suo livello (guida di stile §5).
- **Serve un materiale nuovo?** Aggiungi `assets/materials/<nome>.tres` (uno `StandardMaterial3D` con `resource_name` uguale al nome del file), con il prefisso della famiglia. Poi usalo in Blender con lo stesso nome.
- **Nomi sconosciuti:** all'import Godot lascia il materiale com'è e scrive un avviso `il materiale "…" non è nella libreria`. Il suffisso `.001` dei doppioni di Blender viene ignorato.

## Se modelli a mano

Segui le stesse regole degli script:
- 1 unità = 1 m, con l'origine alla base.
- Il fronte guarda la vista frontale (−Y).
- Bevel su ogni spigolo (raggi nella guida di stile §1) e *Shade smooth by angle*; resta nel budget di triangoli.
- Solo materiali con il nome di uno della libreria; niente immagini (esporta con *Images: None*).
- Per le collisioni usa i suffissi `-col`, `-colonly` e `-convcol`.
