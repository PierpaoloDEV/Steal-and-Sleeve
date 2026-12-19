# PROTOTIPO usa e getta: stile cartoon 3D (#90)

Domanda: il gioco può passare dal low-poly a colori piatti (§1, §13) a un **cartoon 3D curato**, con forme smussate, materiali che si distinguono, ombre morbide, occlusione ambientale e una faccia cartoon espressiva?

Avvio: `Godot_v4.8 --path prototypes/cartoon_style`. Tasti 1-4 = inquadrature, E = effetti on/off.
Schermate: `-- --shots <cartella>`. Tempi: `-- --bench`.
Modelli: `blender -b -P prototypes/cartoon_style/blender/build.py` (rifà i `.glb` in `models/`).

## Cosa c'è
- **Commesso**: corpo a fagiolo, grembiule con pettorina e striscia, targhetta, cappellino con visiera, nasone. La **faccia è dipinta sulla pelle** da uno shader (SDF, nessuna texture, nessuna UV: usa le coordinate della testa): occhi bianchi con pupille e riflesso, palpebre, sopracciglia e bocca. Tre espressioni: tranquillo (occhi aperti, sorriso), sospettoso (palpebre basse, un sopracciglio alzato, sguardo di lato, bocca storta), arrabbiato (sopracciglia a V, palpebre inclinate, broncio). Lo shader ha già `blink` e `look` per sbattere le palpebre e muovere lo sguardo. (Prima versione con visiera nera e occhi luminosi: scartata dall'utente.)
- **Scaffale** in legno smussato con pannello forato, insegna e bustine di stagnola metallizzata con l'etichetta.
- **Bancone** con registratore di cassa (schermo luminoso), campanello dorato.
- **Angolo di negozio**: pavimento a scacchi (shader), boiserie, finestra con il sole, due lampade a sospensione.
- Luce: sole dalla finestra con ombre morbide (PCSS), due lampade con ombre morbide, SSAO, SSIL, bagliore, tonemapping AgX, MSAA 4×.

## Note per la decisione

**Costo per modello** (con script Blender, materiali Principled, bevel + smooth):

| Modello | Triangoli | Materiali | Tempo stimato (a mano, un artista) |
|---|---|---|---|
| Commesso | 11.400 | 10 | 1–2 giorni (modello + rig semplice); varianti di colore ~1 ora |
| Scaffale | 2.600 | 5 | 2–3 ore |
| Bustina | 500 | 2 | 1 ora (colore per istanza, niente texture) |
| Bancone con cassa | 3.700 | 8 | 3–4 ore |
| Angolo di negozio | 9.000 | 8 | mezza giornata per kit di pareti modulari |

Texture: **nessuna**. I colori stanno nei materiali condivisi (plastica lucida, tessuto opaco, legno, metallo, vernice), i dettagli disegnati (occhi, piastrelle) sono shader, le scritte sono `Label3D`. Questo sostituisce la palette 256×256: per cambiare il colore di un negozio basta cambiare 2-3 materiali.

**Prestazioni in Forward+** (1920×1080, RX 6800 XT, media su 120 frame, tempo GPU):

| Effetti | Angolo | Espressioni | Scaffale | Bancone |
|---|---|---|---|---|
| Tutti | 6,6 ms | 7,4 ms | 7,6 ms | 5,5 ms |
| Senza SSIL | 6,3 | 6,9 | 7,1 | 5,1 |
| Solo ombre morbide | 5,9 | 6,5 | 6,7 | 4,7 |
| Nessuno | 1,1 | 1,4 | 1,2 | 0,9 |

- Quasi tutto il costo (~4,8 ms) è delle **ombre morbide in qualità Ultra** (`soft_shadow_filter_quality=4`, PCSS su sole e lampade). SSAO + SSIL + bagliore insieme costano < 1 ms. In gioco: qualità Media o Alta nelle impostazioni, e ombre solo sulle luci principali.
- Draw call 80–190 per inquadratura, CPU < 0,5 ms. Le bustine sono un'istanza ciascuna (128 per due scaffali): nel gioco vero vanno in `MultiMeshInstance3D` con il colore per istanza.
- 11.000 triangoli per commesso: ok fino a decine di personaggi a schermo; per la folla della Fiera serve un LOD (~3.000).

**Animare il commesso**:
- Rig semplice: radice, bacino, busto, testa, 2 braccia (spalla, gomito, mano), 2 gambe (anca, ginocchio, piede): ~15 ossa. Corpo a fagiolo = skinning facile, niente dita.
- La **testa** è già un nodo separato con il perno al collo (`head`): il cono visivo può seguirla come oggi.
- Le espressioni non chiedono blend shape: sono parametri dello shader (`expression`, `blink`, `look`), guidati dallo stato del commesso (tranquillo, sospettoso, indaga, flagrante).
- Animazioni di §13: idle, walk, point/"EHI!", push-out, unpack al banco. In Godot con un `AnimationTree` (blend tra idle e walk + one-shot per le altre).

## Cosa non è deciso qui
- Il ladro e i clienti (stesse regole, altre proporzioni).
- La facciata e la strada; la sera.
- Le carte (#91 decide se seguono il cartoon o restano low-poly modulari).
