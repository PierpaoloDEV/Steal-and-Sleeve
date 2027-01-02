# Sorgenti Blender

Qui stanno i sorgenti dei modelli (SPEC §13). Il file `.gdignore` tiene questa cartella fuori dall'import di Godot. L'aspetto (forme, bevel, budget di triangoli, colori) segue la guida di stile [`docs/art-style.md`](../docs/art-style.md).

Ogni modello ha uno script che lo costruisce e lo esporta, così si può rifare da zero:

```
blender -b -P blender/models/shelf_small.py
```

Lo script salva il `.blend` accanto a sé e il `.glb` in `assets/models/`. Al prossimo avvio, o con `godot --headless --path . --import`, Godot lo importa e sostituisce ogni materiale con quello condiviso dello stesso nome in `assets/materials/`.

- `pipeline.py`: scatole smussate (`rbox`, con bevel e *Shade smooth by angle*), forme lisce per i personaggi (`ball`, `capsule`, `shell` per grembiuli e cupole, `cut` per i bordi netti), `join` per unire le parti, `material(nome)` per prendere un materiale della libreria e l'export con i parametri giusti. Stampa i triangoli del modello.
- `character.py`: scheletro condiviso, pesi, animazioni comuni ed export dei personaggi (sotto, "Personaggi").
- `people.py`: le forme dei personaggi, corpo e vestiti; `hair.py`: capelli, baffi, barbe e occhiali.
- `street_kit.py`: pezzi leggeri per la strada, le traverse e la Fiera, tutti in una mesh sola per oggetto (sotto, "Strada, traverse e Fiera").
- `shelf_kit.py`: gli scaffali dei negozi, larghi quanto serve (`shelf_small`, `shelf_long`), coi ripiani alle altezze dei `PackSpot`.
- `goal_kit.py`: obiettivi, cancelli, fondali e Statua (sotto, "Obiettivi, cancelli e fondali").
- `models/`: uno script per modello.
- `external.py` ed `external/`: i modelli scaricati da altri (sotto, "Modelli esterni").
- `cards/`: le illustrazioni disegnate delle carte (sotto, "Illustrazioni delle carte").
- `fixtures/import_check.py`: il modello di prova usato dai test in `test/import/`.

## Skill

Per modellare con Claude si usano le skill in `.claude/skills/`; quale per quale lavoro è scritto nella guida di stile, §9. Se una skill contraddice questo file o la guida di stile, **valgono i nostri documenti**.

## Illustrazioni delle carte

Le scene disegnate delle carte (SPEC §7.2) si fanno in `cards/` e finiscono in `assets/cards/`: non sono modelli del gioco, quindi qui i colori sono liberi e i materiali sotto non c'entrano.

```
godot --headless --path . -s res://blender/cards/list_cards.gd -- VER                    # nomi, titoli e rarità
uv run --no-project --with pillow blender/cards/make.py VER <cartella> 1-40 97           # disegna e fa i fogli
uv run --no-project --with pillow blender/cards/make.py VER <cartella> 1-120 --save      # in assets/cards/set_ver
```

I numeri sono quelli stampati sulle carte. Ci vogliono ~3 secondi a carta. Dopo `--save` serve un `godot --headless --path . --import`.

- `ink_kit.py`: materiali a tre toni con tratteggio, contorni Freestyle, forme, foto.
- `monsters.py`: `monster(...)`, un mostro componibile (corpo, pelle, occhi, bocca, mani, corna, cappello), e i cinque accessori del set base. `with posed(at, rot, size)` gira e scala tutto quello che si crea dentro (profilo, a testa in giù, sdraiato, minuscolo); `legs="seduto"` lo mette seduto.
- `posters/manifesti.svg`: cartelli, manifesti, bollette e zerbino, disegnati in Inkscape, uno per gruppo. Si ritoccano lì, poi `uv run --no-project blender/cards/posters/export.py <inkscape>` rifà i PNG e nelle scene si appendono con `ink_kit.poster("gatto", ...)`. **Niente parole**, solo figure: le carte sono le stesse in tutte le lingue.
- `set_con.py`: i luoghi del set base e una funzione per carta. Quello che si crea prima di `yield` è lo sfondo, dopo è la creatura, che può uscire dalla cornice.
- `set_uni.py`: le cinque Leggendarie uniche (SPEC §7.5), carte da 1 a 5, tutte in una stanza segreta viola e oro. Il vetro è fatto di bordi e riflessi, perché questi materiali non hanno trasparenze.
- `props.py`: oggetti di scena buoni per ogni set (ombrello, palloncini, sedia, corona, zeta del sonno, lineette, note…).
- `styles.py`: la **variante dell'inchiostro** di ogni set, dal suo livello: classico, fumetto (retino), pixel, neon, marmo, matita. La applicano da soli i materiali di `ink_kit.py` e `finish.py`: le scene si scrivono uguali. `CARD_STYLE=neon` davanti a un comando prova un'altra variante. Nei file dei set corna e accessori passano da `ink_kit.trim(colore)`, che sulle statue di marmo dà l'oro.
- `finish.py`: scrive i `.webp` del gioco, con `_out` dalla Rara in su se qualcosa esce dalla finestra; aggiunge i pixel, il bagliore del neon e il foglio a quadretti.

### Un set nuovo

Un file `set_<sigla>.py` come `set_con.py`: una decina di luoghi, i corpi del tema e una funzione `card_<n>()` per ognuna delle 120 carte, che finisce con `k.draw_cards("<SIGLA>", globals())`. Il tema è il **nome del set**: chi ci sta è una verdura, un'auto, un elettrodomestico… non il mostro generico del condominio con un cappello. Ogni carta è una piccola scena buffa che segue il titolo; pose, forme, colori e inquadrature cambiano di continuo, e le Segrete e le Leggendarie hanno una scena su misura: sono le ultime carte, da 113 ai livelli 1 e 2, da 112 al 3, da 109 al 4 e alla Fiera, da 105 al 5.

Errori già fatti, da non rifare:
- la faccia si deve vedere: niente mani, cappelli o oggetti davanti a occhi e bocca; di profilo la mano dal lato della camera va in basso;
- la finestra della carta taglia un po' i bordi dell'immagine: niente di importante a meno del 6% dal bordo;
- gli oggetti tenuti in mano stanno più avanti della pancia (y circa -1,5; col pelo -2,3) e le mani li toccano davvero;
- fogli, fette e bandiere vanno girati verso la camera, di taglio spariscono; una bocca disegnata non deve uscire dal corpo;
- chi è sdraiato visto dall'alto vuole la camera alta (`eye_at=(-0.4, -8.8, 9.5)`) e lo spazio dietro la testa, sennò entra nel muro;
- `ball(..., rot=)` vuole i gradi; un `tube` con `per=1` e angoli vivi si spezza: meglio un tubo per tratto;
- al neon servono sfondi scuri; `glow=1` non prende ombre, va bene per cieli, luci e lineette;
- niente parole né personaggi che ricordano film, giochi o marchi.

Le carte 1, 83 e 119 vengono ancora dal prototipo, `prototypes/card_creatures/scenes.py`.

## Materiali

I modelli **non hanno texture né colori propri**: ogni parte usa un materiale **chiamato come uno della libreria** `assets/materials/` (guida di stile §3). In Godot conta solo il nome; all'import lo script `scripts/import/material_post_import.gd` mette al suo posto il `.tres` condiviso, così nessun modello se ne porta dietro una copia e cambiare un `.tres` cambia tutti i modelli, senza riesportarli.

Negli script usa `pipeline.material("wood_light")` (o passa il nome a `rbox`): crea in Blender un materiale con quel nome e con colore, ruvidità e metallo letti dal `.tres`, così in Blender si vede già come sarà nel gioco. Un nome che non è nella libreria ferma lo script con l'elenco dei nomi buoni.

| Famiglia | Nomi |
|---|---|
| Plastica | `plastic_cream`, `plastic_dark`, `plastic_glossy_cream`, `plastic_glossy_yellow` (lucida, con clearcoat) |
| Plastica colorata (accessori e sfondi dei set) | `plastic_red`, `plastic_orange`, `plastic_terracotta`, `plastic_green`, `plastic_leaf`, `plastic_sky`, `plastic_blue`, `plastic_purple`, `plastic_magenta`, `plastic_cyan`, `plastic_grey` |
| Tessuto | `fabric_shirt`, `fabric_pants`, `fabric_cream` |
| Tessuto (divise) | `fabric_navy`, `fabric_sky` (controllore), `fabric_teal`, `fabric_red` (agente), `fabric_orange` (corriere), `fabric_tomato` (il tuo commesso) |
| Tessuto (clienti, Banda, incappucciati) | `fabric_night`, `fabric_plum`, `fabric_burgundy`, `fabric_pink`, `fabric_petrol`, `fabric_mustard` |
| Legno | `wood_light`, `wood_dark` (verniciato, con clearcoat), `wood_walnut` (scuro e opaco, per i piani larghi), `wood_cork` (sughero) |
| Vernice | `paint_cream` (cornici, bordi), `paint_wainscot` (boiserie), `paint_night` (nero del Megastore), `paint_tomato` (accento del tuo negozio), `paint_slate` (ardesia della Lavagnetta), `paint_gold` e `paint_steel` (cornici oro e acciaio: il metallo vero, all'aperto, prende il colore del cielo) |
| Metallo | `metal_steel`, `metal_gold`, `metal_brass`, `metal_copper` |
| Stagnola | `foil` (bianca: il colore è quello di vertice o d'istanza della `MultiMesh`) |
| Vetro | `glass` (trasparente), `glass_clear` (vetrine e porte dei negozi, quasi invisibile), `glass_glow` (lampade, leggermente emissivo), `window_pane` (finestre delle palazzine, opaco) |
| Carta | `paper_cream`, `paper_white` |
| Gomma | `rubber_dark` |
| Emissivo | `emissive_red` (lucine della telecamera), `emissive_warm` (lampadine), `emissive_screen` (schermi), `emissive_sign` (insegna luminosa), `emissive_neon` (tubi gialli) |
| Intonaco | `plaster_warm` (muri), `plaster_ceiling` (soffitti) |
| Intonaco (facciate delle altre città) | `plaster_white`, `plaster_sky`, `plaster_coral`, `plaster_mint`, `plaster_sun`; per le palazzine anche `plaster_ochre`, `plaster_rose` |
| Pietra e roccia | `stone_grey`, `stone_dark`, `stone_white`, `rock_grey`; per le traverse `stone_mauve` (asfalto delle fumetterie), `stone_peach` |
| Marmo intarsiato della Galleria | `tile_cream`, `tile_terracotta`, `tile_green` |
| Terreno e acqua (altre città) | `sand_light`, `grass_alpine`, `snow_white`, `water_sea`, `water_lagoon` |
| Piante e tetti (altre città) | `fir_green`, `palm_green`, `thatch_straw`, `roof_slate`, `roof_terracotta`, `wood_bleached` |
| Prati e colline | `grass_lawn`, `grass_alp`, `sand_beach` (`ShaderMaterial` a chiazze, `lawn.gdshader`), `hill_near`, `hill_far`, `hill_alpine`, `hill_jungle`, `rock_alpine`, `rock_volcano` |
| Mare aperto | `water_open_sea`, `water_open_lagoon` (`open_water.gdshader`: chiara a riva, scura al largo) |
| Villa e obiettivi | `plaster_villa`, `floor_villa`, `paving_villa`, `cobble`, `deck_teak`, `tile_pool`, `bamboo`, `window_warm` (finestre accese), `pool_card` (le carte in piscina) |
| Facciate ai bordi | `facade_<tema>` (`edge_facade.gdshader`), solo sulle scatole di `Edges` |
| Vortici | `vortex_wind`, `vortex_ribbon`, `vortex_dust` (tromba d'aria), `vortex_drain`, `vortex_foam` (gorgo), `vortex_void`, `vortex_ring`, `vortex_shard` (buco nero): `ShaderMaterial` che girano da soli, vedi "Merce e attrezzi del ladro" |
| Pelle | `skin` (uno `ShaderMaterial` che dipinge anche la faccia, vedi "Pelle e faccia") |
| Capelli | `hair` (uno `ShaderMaterial`: il colore è un parametro d'istanza) |
| Plastica (creature) | `plastic_white` (occhi, denti), `plastic_mouth` (interno della bocca), `plastic_pink` (lingua) |
| **Creature** | `creature_body`, `creature_belly`, `creature_shade`, `creature_accent`, `creature_stage`, `creature_stage_top`, `creature_backdrop`, `creature_backdrop_dark` (sfondi dei set): i colori vengono dai parametri d'istanza, vedi "Creature delle carte" |
| Macchinari | `paint_machine_<id>`, uno per macchinario, dello stesso colore di `MachineData.color` (un test controlla); `belt_band`, `fast_belt_band`, `express_belt_band` (la gomma, che scorre con uno shader); `marking_in`, `marking_out` (le frecce per terra) |
| **Colore del negozio** | `paint_shop`, `fabric_shop`, `plastic_shop`; per le facciate `paint_shop_2`…`_6` e `fabric_shop_2`…`_6`, uno per livello |

- **Il colore del negozio** va sulle parti che lo prendono (fascia dello scaffale, grembiule, insegna): i tre materiali `*_shop` sono verde acqua, il colore del livello 1; il negozio li ridipinge per il suo livello (guida di stile §5).
- **Serve un materiale nuovo?** Aggiungi `assets/materials/<nome>.tres` (uno `StandardMaterial3D` con `resource_name` uguale al nome del file), con il prefisso della famiglia. Poi usalo in Blender con lo stesso nome.
- **Nomi sconosciuti:** all'import Godot lascia il materiale com'è e scrive un avviso `il materiale "…" non è nella libreria`. Il suffisso `.001` dei doppioni di Blender viene ignorato.

## Personaggi

Tutti i personaggi (guida di stile §2) usano **lo stesso scheletro e le stesse animazioni**, scritti una volta sola in `character.py`. Uno script di personaggio (`models/clerk.py`, `guard.py`, `agent.py`, `courier.py`, `customer.py`, `thief.py`, `hooded.py`, `player.py`) fa solo le forme, con `people.py`: crea una `Person` con il suo busto e la sua testa, le aggiunge i vestiti dicendo a quale osso appartengono, e `people.finish` la scala, la lega allo scheletro, aggiunge le animazioni, stampa i triangoli ed esporta (il budget lo controlla `test/visual/visual_scenes_test.gd`).

- Busto e testa sono **superfici ad anelli** (`Skin`). Un vestito è un pezzo della stessa superficie staccato di pochi millimetri (`wrap`): segue da solo la forma che copre.
- `models/clerk.py` contiene tutti i commessi: tre corpi (`Body0`…`Body2`) e dodici facce (`Look0`…`Look11`). In Godot `ClerkModel` accende la coppia giusta; **l'ordine di `LOOKS` è lo stesso nei due file**.
- `models/customer.py` contiene tutti i clienti: quattro corpi (`Body0`…`Body3`), dodici capigliature (`Look…`) con la parte che sta sotto un cappello separata da quella sopra (`Top…`), il Riccone (`Rich`) e l'Influencer (`Influencer`). Chi porta cosa lo dice `CustomerModel.PEOPLE`, con altezza e colori; ai tavoli si siedono solo i `SEATED`, senza la tunica che coprirebbe la bustina nella tasca.
- Ogni pezzo dei clienti ha una versione leggera col nome che finisce in `Far` (`far=` in `people.finish`): `CustomerModel` la mostra oltre i 12 m, e tiene la folla sotto i 3.100 triangoli a testa.
- `models/customer_looks.py`, `customer_bag.py` e `hood_rims.py` sono gli accessori che il codice accende e spegne (cappelli, borsa, bordo del cappuccio): un modello a parte, attaccato all'osso con un `BoneAttachment3D`.
- `models/thief.py` fa i tre membri della Banda e il Capobanda (`Boss`), `scale` 0,9; `ThiefModel.set_member` sceglie chi è.
- Gli incappucciati hanno la pelle in ombra e gli occhi che brillano: è il parametro `glow` di `skin.gdshader`.

```
blender -b -P blender/models/clerk.py
```

Esce `assets/models/clerk.glb` con mesh pesata, scheletro e animazioni, più `blender/models/clerk.blend` per guardarlo.

### Scheletro condiviso

16 ossa, con questi nomi (il lato sinistro `_l` è a +X, il personaggio guarda −Y):

| Osso | Genitore | Cosa muove |
|---|---|---|
| `root` | — | tutto; non deforma, porta il molleggio |
| `hips` | `root` | bacino e pancia |
| `spine` | `hips` | busto, spalle |
| `head` | `spine` | testa, nasone, cappellino; perno al collo |
| `upper_arm_l/_r` | `spine` | braccio dalla spalla al gomito |
| `forearm_l/_r` | `upper_arm_*` | avambraccio |
| `hand_l/_r` | `forearm_*` | mano a pallina (il telefono è attaccato a `hand_r`) |
| `thigh_l/_r` | `hips` | coscia dall'anca al ginocchio |
| `shin_l/_r` | `thigh_*` | gamba |
| `foot_l/_r` | `shin_*` | scarpa |

- Le giunture sono in `character.BONES`, misurate sul personaggio di riferimento alto 1,67 m. `character.armature(scale)` le scala: il commesso è scalato di 1,11 perché gli occhi stiano a 1,62 m (`Clerk.EYES_HEIGHT`, l'altezza del cono visivo), quindi è alto 1,86 m. Clienti più alti o più bassi (±15%) cambiano solo `scale`.
- I pesi si danno con `character.bind(parte, regola)`: il nome di un osso (parte rigida: mani, scarpe, testa) o una funzione che sfuma tra due ossa (`character.limb` per gomiti, ginocchia e vita).
- Un oggetto rigido in mano (telefono, chiavi) va su un osso con `character.attach_to_bone`: in Godot diventa un `BoneAttachment3D` con dentro la mesh, col nome dell'oggetto.

### Animazioni

Nomi fissi: il codice li usa (`CharacterModel.MOTIONS`, `SURPRISE`, `SHOUT`). A 30 fps, ognuna parte dal fotogramma 0.

| Nome | Loop | Cosa fa | Quando (commesso) |
|---|---|---|---|
| `idle` | sì | fermo, respira | fermo, sospettoso, indaga |
| `walk` | sì | cammina; un ciclo di 1 s sono due passi, 1,5 m | quando si muove; il passo segue la velocità |
| `phone` | sì | telefono in mano davanti al petto | Distratto al telefono |
| `work` | sì | mani avanti in basso | alla cassa, il Girovago che sistema lo scaffale |
| `grab` | sì | braccio teso che tiene per il colletto | cacciata |
| `surprise` | no | saltello indietro, braccia in su | si accorge di te ("Ah!") |
| `shout` | no | si sporge e punta il dito | richiamo ("EHI!", "FUORI!") |

- **La testa non è nelle animazioni:** dove guarda (girarsi, guardare in basso il telefono o la cassa) lo decide il codice, che gira il nodo `Head` della scena visiva; il modificatore `HeadTurn` copia la rotazione sull'osso `head` sopra l'animazione. Così il cono visivo e la testa che si vede vanno sempre insieme, e la testa gira prima del corpo (SPEC §4).
- Le pose si scrivono come rotazioni in gradi attorno agli assi del mondo, relative al padre (vedi il commento in `character.py`). Ogni animazione finisce in una traccia NLA col suo nome e l'export le porta tutte (`export_animation_mode="NLA_TRACKS"`).
- **Il loop si mette all'import**, in `clerk.glb.import` (`_subresources` → `animations` → `settings/loop_mode = 1`): un personaggio nuovo copia quel blocco.
- Un'animazione nuova: aggiungila in `character.add_animations` (vale per tutti), riesporta i personaggi e collegala nell'`AnimationTree` della scena visiva.

### Pelle e faccia

La pelle (testa, mani, naso) usa il materiale `skin` della libreria: uno `ShaderMaterial` (`assets/shaders/skin.gdshader`) che dipinge la faccia (guida di stile §2.1). Non ci sono texture: lo shader legge la posizione dalle UV, che lo script calcola (`people.face_uv`):

- **UV** = (x, altezza sopra il collo) del vertice **a riposo**, in metri del personaggio di riferimento: la faccia resta ferma sulla testa anche quando lo scheletro si muove. Gli occhi stanno a 0,255 m sopra il collo, a ±0,078 m.
- **UV2** = (profondità verso il davanti, 1 sul naso): la faccia si disegna solo davanti, il naso prende un tono più rosa della pelle.

Tono, espressione, battito delle palpebre e sguardo sono **parametri d'istanza** dello shader (`skin`, `expression`, `blink`, `look`), come il colore dei capelli (`hair`, che dipinge anche le sopracciglia): il materiale resta uno solo per tutti i personaggi. Li imposta `CharacterModel`.

- `hair.gdshader` e `skin.gdshader` stanno spesso sulla stessa mesh, e lì i parametri d'istanza si dividono gli stessi posti: ognuno ha il suo `instance_index`, e `hair` ha lo stesso nei due shader. Un parametro nuovo prende un indice libero.

### In Godot

La scena visiva di un personaggio (es. `scenes/npc/visual/clerk_model.tscn`, SPEC §12.6) ha lo script `CharacterModel` e:

- `Model`: il `.glb`, girato di 180° perché il personaggio guardi −Z;
- `AnimationTree`: il `BlendTree` condiviso `scenes/npc/visual/character_motions.tres`, con `motion` (una `Transition` tra `idle`, `walk`, `phone`, `work`, `grab`; `walk` passa da `walk_speed`) e sopra due `OneShot`, `surprise` e `shout`;
- `Model/armature/Skeleton3D/HeadTurn`: il modificatore che gira la testa come `Head`;
- `Head` (perno al collo) con `Eyes`, e i `Marker3D` che il codice cerca (`Hand`, `MarkSpot`, `BubbleSpot`).

Gli oggetti rigidi stanno sotto un nodo **col nome del loro osso**: `Model/armature/Skeleton3D/head/Hat`, `spine/Bowtie`, `hips/Keys`, `hand_r/Phone`.

Il codice del personaggio non tocca né ossa né animazioni: chiama `set_motion`, `react`, `show_phone`, `set_skin`, `set_hair` (i commessi anche `set_person`) e imposta `mood` e `look`.

## Creature delle carte

Le creature delle carte (SPEC §7.2, guida di stile §7) si montano in Godot con parti comuni, tutte in `models/creature_parts.py` → `assets/models/creature_parts.glb` (e il `.blend`). Le parti sono oggetti separati, uno per nome, e il gioco le combina secondo la ricetta della carta (`CreatureRecipe`, montata da `CreatureStudio`):

| Parte | Nomi | Note |
|---|---|---|
| Corpo | `body_0`…`body_7` | 7 forme di rotazione (`lathe` in `pipeline.py`) e un cubo smussato; origine a terra |
| Occhi, bocca | `eyes_0`…`eyes_7`, `mouth_0`…`mouth_7` | origine al centro, il davanti guarda −Y in Blender |
| Corna | `horn_0`…`horn_7` | solo il corno sinistro: il destro è lo stesso specchiato |
| Il resto | `arm` (perno alla spalla), `foot`, `brow`, `belly`, `stage` (la pedana) | |

Ogni corpo ha dei vuoti figli che dicono dove vanno le altre parti: `body_<n>_Top` (la cima), `_Eyes`, `_Mouth`, `_Belly`, `_ArmL`/`_ArmR`, `_HornL`/`_HornR`, `_FootL`/`_FootR`. Lo script li mette sulla superficie del corpo (`ray_cast`), quindi cambiando la forma di un corpo si spostano da soli.

I colori non sono nei materiali: i sei `creature_*` sono `ShaderMaterial` di `assets/shaders/creature.gdshader`, che prende i colori dai **parametri d'istanza** `body_color`, `accent_color`, `stage_color` (la palette del set) e `backdrop_color` (il fondo del set); `creature_belly` è il corpo schiarito, `creature_shade` scurito. Lo script si ferma se la creatura più pesante supera i 3.000 triangoli.

### Accessori e sfondi dei set

Le parti proprie dei set della prima città (SPEC §7.2) sono in `models/set_parts.py` → `assets/models/set_parts.glb`: per ognuno degli 11 set, 5 accessori `accessory_<sigla>_0`…`_4` (nell'ordine della tabella di §7.1) e lo sfondo `background_<sigla>`, 66 modelli.

- **Accessori:** origine sulla cima della testa (il vuoto `body_<n>_Top`), larghi al più ~1,1 m così non si incastrano con le corna. Ognuno sta nei triangoli che avanzano alla creatura più pesante (3.000 in tutto): lo script si ferma se uno li supera.
- **Sfondi:** origine al centro della pedana; il muro sta a +Y 3,2 m e tutto resta tra x ±4,5 m e z da −3 a 5 m, cioè quello che inquadrano le carte normali e le Full art. Al più 2.000 triangoli. Muri e pavimenti usano `creature_backdrop` e `creature_backdrop_dark`, che prendono i colori dello sfondo del set.
- Gli accessori usano i materiali colorati della libreria (`plastic_red`, `plastic_leaf`…), non la palette: un ciuffo di carota resta verde in ogni set.

## Facciate dei negozi

`shop_kit.py` ha i pezzi (muro coi vani, vetrina, tenda, insegna, tavolino, fioriera, bicicletta) e la tabella `LEVELS` con i materiali di ogni livello. Li montano due script:

- `models/shop_facades.py` → `shop_facade_l<1-6>.glb` e `shop_door.glb`. Una facciata ha tre oggetti: `Wall` il muro (le traverse lo ridipingono), `Inside` la parete vista da dentro, `Front` vetrine e cornici. La vetrina è incassata nel muro ed è chiusa dietro: dalla strada non si vede dentro. Niente sporge più di 5 cm, lo controlla un test.
- `models/shop_fronts.py` → `shop_front_l<1-6>.glb`: quello che sporge. `Trim` c'è sempre; `Sign0…2`, `Awning0…2` e `Decor0…2` sono varianti, e `StreetFront` ne tiene una per tipo. L'arredo porta le sue collisioni (`-convcolonly`) e si ferma prima della porta, dove si apre il battente e aspettano i corrieri.

L'origine è a terra al centro del filo della facciata. Le vetrine sono in `WINDOWS`: le tende stanno sulle stesse misure, quindi si spostano insieme. Se cambi `SIGNS`, cambia anche `Words` in `shop_front_l<n>.tscn`.

## Interni e mobili dei negozi

- `models/shop_interiors.py` → `shop_interior_l<1-6>.glb`, un interno per livello con l'origine al centro del pavimento. Oggetti: `Kit` quello che sta su muri e soffitto, `Lamps` le lampade, `Bulbs` quello che fa luce (la scena lo spegne a negozio chiuso), `Stairs` le scale del Megastore. Muri, pavimento e soffitto pieni restano scatole della scena. `-- 3 5` rifà solo i livelli scritti.
- `Wall` è un muro visto di fronte: `run` corre per tutta la lunghezza saltando la porta, `panels` fa i riquadri, `slab` una lastra. Gli scaffali stanno a 2 cm dal muro, quindi dietro di loro niente sporge più di `FLAT`; `MIRRORS` dice dove pendono gli specchi, da lasciare liberi. Il budget è 10.000 triangoli a interno: lo script si ferma se lo superi.
- Le lampade stanno sotto le `Lamp*` della scena: se sposti una luce sposta anche la lampada, se no la macchia sul soffitto resta senza padrone.
- `models/shop_furniture.py` → `counter`, `cabinet`, `cabinet_door` (origine sul cardine), `mirror_frame`, `old_editions_board`, `shutter_slat`, `shutter_roll`. Sono fatti coi materiali del livello 1; per gli altri livelli `scripts/city/shop_look.gd` li cambia **per nome** (anche negli scaffali), quindi il nome del materiale conta. Lo schienale degli scaffali è `plastic_cream`, a parte dai bordi `paint_cream`, così resta chiaro a ogni livello.
- I pavimenti sono materiali `floor_shop_<n>` (e `floor_fair`, il tavolato della Fiera) sullo shader `assets/shaders/shop_floor.gdshader` (doghe, piastrelle, moquette), disegnati in metri.

## Il tuo negozio e il retrobottega

- `models/your_shop.py` → `your_shop` (facciata `Wall`, `Inside`, `Front`; locale `Kit`, `Lamps`, `Bulbs`; origine dell'edificio, a terra al centro della porta) e le novità dei livelli `home_neon_sign`, `home_boutique`, `home_luxury`. Usa le vetrine di `shop_kit.py` e i quadri di `shop_interiors.py`, col suo aspetto nella riga 0 di `LEVELS`.
- `models/home_furniture.py` → i mobili e gli oggetti: `home_counter`, `display_case`, `display_cover` (il telo col cartellino), `sealed_shelf`, `name_plate`, `open_sign`, `chute`, `achievements_board`, `pin_board`, `push_pin`, `trophy_shelf`, `deed_frame`, `auction_stand`, `workbench`, `lectern`, `tablet_hook`, `wall_tablet`. Le quote dei ripiani, del sughero e dell'ardesia sono quelle dei marker delle scene: se le sposti, sposta anche loro. Un test controlla che nessun modello copra una scritta o una Polaroid.
- `models/trophies.py` → `trophy_villa`, `trophy_yacht`, `trophy_castle`, `trophy_island`.
- Coi nomi in fondo si rifanno solo quelli: `blender -b -P blender/models/home_furniture.py -- lectern chute`.

**Il kit del retrobottega.** `models/backroom.py` → `backroom_kit.glb`, un oggetto per pezzo, in tre stili: `home` (livelli 1–2), `store` (3–4), `hall` (dal 5). `<stile>_wall` e `<stile>_beam` sono lunghi 1,5 m come una cella e le scene li ripetono con una `MultiMesh` (nodi `Trim`, `Beams`, `Neons`); `<stile>_doorway` e `<stile>_bay…` sono i pezzi unici attorno al passaggio e al varco del garage. `backroom_kit.glb.import` salva ogni mesh in `assets/meshes/backroom/<nome>.tres` (`_subresources` → `save_to_file`) coi materiali della libreria (`use_external`): si rifanno a ogni import, non modificarli a mano. **Se un pezzo usa un materiale nuovo, aggiungilo in quel file.**

I nodi ripetuti hanno due metadati: `step`, il passo dei moduli e delle file, e `count`, quanti sono. Oltre il livello 6 `Backroom` li legge per aggiungere moduli, così niente si stira.

## Merce e attrezzi del ladro

Quattro script fanno più modelli ciascuno, una funzione per modello col nome del `.glb`. Li esporta `pipeline.build_all`, che si ferma se uno supera il suo budget; coi nomi in fondo rifà solo quelli: `blender -b -P blender/models/goods.py -- pack key`.

- `models/goods.py` → `pack`, `pack_goods` (la bustina sdraiata del retrobottega), `box`, `box_trim`, `key`.
- `models/key_spots.py` → `key_spot_doormat`, `key_spot_drawer`, `key_spot_jacket`, `key_spot_register`, `key_spot_vase`. La chiave non è nel modello: la mette il codice su `KeySpot`, e un test controlla che non resti sepolta.
- `models/thief_tools.py` → `security_camera_mount`, `security_camera_head`, `vacuum_tube`, `vacuum_nozzle`, `vacuum_wide_nozzle`, `grenade`.
- `models/vortices.py` → `vortex_tornado`, `vortex_drain`, `vortex_black_hole`.

**Mesh salvate a parte.** `pack`, `pack_goods`, `box` e `box_trim` servono al codice o a una `MultiMesh` come mesh e non come scena: il loro `.glb.import` le salva in `assets/meshes/<nome>.tres` (`_subresources` → `save_to_file`) coi materiali della libreria (`use_external`). Si rifanno a ogni import: non modificare i `.tres` a mano.

**La faccia della bustina** la dipinge `pack_face.gdshader`, che legge la posizione del punto nella bustina (0,15 × 0,22 × 0,025 m). Per questo `box` è esportato schiacciato in quelle misure e la scena lo riallarga. Se sposti il taglio della striscia in `pack`, cambia anche `Workbench.STRIP`: un test controlla che coincidano.

**I vortici** girano negli shader (`vortex_*.gdshader`; tromba d'aria e gorgo ondeggiano insieme grazie a `vortex_sway.gdshaderinc`), non con un'animazione: le UV dicono il giro (u) e la quota (v). Il `metadata/preview_color` del materiale è il colore con cui si vedono in Blender.

## Macchinari del retrobottega

`models/machines.py` → un `.glb` per macchinario, col nome del suo id, più `floor_arrow_in` e `floor_arrow_out`. Coi nomi in fondo rifà solo quelli: `blender -b -P blender/models/machines.py -- splitter merger`. Il davanti, da dove esce la merce, è **+Y** (in Godot −Z); l'origine è a terra al centro dell'ingombro.

- **Bocche e scivoli** si mettono con `mouth` e `chute`, al centro di ogni cella (`lanes`): è lì che arrivano i nastri. Un test controlla che ci siano dove dicono i dati.
- **Quello che si muove** è un oggetto a parte con l'origine sul perno (`part`: `Roller0`, `Blade0`, `Pointer`, `Lid`, `TurretA`…). Come si muove lo dicono i nodi `MachineMotion` della scena in `scenes/home/visual/machines/`, che seguono i tick della simulazione: per cambiare un movimento non serve toccare né il codice né il modello.
- **I nastri** hanno tre forme nello stesso file (`Straight`, `FromLeft`, `FromRight`) e il codice tiene quella giusta. La gomma la dipinge `belt_band.gdshader`: nei tratti dritti legge le UV (u di traverso, v lungo il percorso), nelle curve u dice solo da che parte si gira e il resto lo ricava dalla posizione.
- **Quanto pesano:** `tools/backroom_bench/backroom_bench.tscn` misura i millisecondi di un capannone pieno. La scheda video rallenta il clock quando ha poco da fare, quindi i numeri di giorni diversi non si confrontano: fai girare prima e dopo **a turno**, più volte, e guarda la mediana.

## Veicoli, mezzi del corriere e droni

`models/vehicles.py` → un `.glb` per veicolo della scala (`pickup`, `van`, `truck`, `semi`, `helicopter`, `ufo`, `spaceship`); `models/courier_rides.py` → `courier_bike`, `courier_scooter`, `drone`, `cargo_drone`. I pezzi comuni (scocche, vetri, ruote, fari, scatoloni) stanno in `vehicle_kit.py`. Coi nomi in fondo si rifanno solo quelli. Il davanti è **+Y** (in Godot −Z), l'origine a terra; per i droni è il centro del corpo.

- **La scena eredita dal `.glb`**: gli oggetti di Blender sono già i nodi che il codice cerca (`Wheel…`, `Rotor…`, `Crank`, `Cargo`), quindi non rinominarli. `Cab-convcolonly` e `Bed-convcolonly` diventano i due `StaticBody3D` che portano i comandi del garage.
- **Quello che si muove** (ruote, eliche, portelli, sponde) è un oggetto a parte con l'origine sul perno: `part`.
- **`hollow` toglie le facce che non si vedono**, per stare nei 4.000 triangoli. `V.LOW` dice quanto si può guardare da sotto: `ON_WHEELS` per chi sta a terra, `-1` per chi vola.
- **Il carico** (`stack` o `cargo`) ha il materiale `cargo`. Il garage schiaccia `Bed/Cargo` in altezza quanto è pieno il veicolo; `cargo.gdshader` lo legge al contrario e fa comparire gli scatoloni interi, uno alla volta. Colore e turno stanno nella prima UV, la quota dal fondo nella seconda: li scrive `cargo`, non toccarli a mano.
- **Il posto è contato:** nel garage stanno due gemelli affiancati, quindi larghezza ≤ 2,2 m, muso entro 2,7 m dall'origine (tranne il Tir) e coda entro 2,9 m. Bici e motorino hanno sella, pedali e manopole dove li cercano i segnaposto `Foot…` e `Grip…` della scena.

## Palazzine

`models/palazzine.py` → `assets/models/palazzine.glb`: il kit delle palazzine che riempiono la strada (SPEC §3.1). Ogni pezzo è un oggetto, col numero di metri di facciata nel nome: `ground_<1-8>_<a|b>` (portone e finestre, o bottega chiusa), `storey_<1-8>_<a|b|c>` (persiane, balcone, fioriere), `roof_<1-8>_<pitched|flat>`, più `edge`, `dormer`, `chimney`. Non tutte le larghezze hanno tutte le varianti: i pezzi stretti non hanno balcone né bottega.

- Un pezzo è solo ciò che sporge dal muro (il fronte è −Y, l'origine al centro della base sul filo della facciata); il muro pieno dietro lo fa `scripts/city/palazzine.gd`, che allarga i pezzi di poco per riempire giusto e fonde la fila in una mesh sola.
- `plaster_warm`, `paint_shop` e `roof_slate` sono segnaposto: il codice ci mette muro, persiane e tetto del tema (`house_walls`, `house_accents`, `house_roofs` in `data/city_themes/`).
- Le altezze (3,1 m il piano terra, 2,95 m i piani) sono anche costanti di `Palazzine`; un test controlla che coincidano.

## Strada, traverse e Fiera

Cinque script fanno i luoghi della città (SPEC §3.1), una funzione per modello col nome del `.glb`; coi nomi in fondo rifanno solo quelli. Usano `street_kit.py`: un `Batch` raccoglie centinaia di pezzi in una mesh sola, un materiale per superficie, perché qui contano i disegni più dei triangoli. `box`, `prism`, `lathe`, `ball` e `tube` sono pieni, `sheet` è un telo, `flat` e `decal` sono disegni piatti visti da un lato solo; `at(x, y, z, giro)` sposta tutto quello che viene dopo.

- `models/street.py` → `street_lamp`, `street_furniture`, `street_trim` (cordoli, linee e strisce), `opening_ribbon`. L'arredo è già al suo posto nelle coordinate della città: le posizioni sono in `GROUPS`, e un test controlla che non finisca davanti alla porta di un negozio.
- `models/hardware_store.py` → `hardware_store`, `hardware_shutter` (la saracinesca), `hardware_lights`: quello che brilla è a parte perché in Godot sta sotto `Lamp`, accesa solo la sera. Niente sporge più di 20 cm sul marciapiede.
- `models/comics.py` → `comics_front`, `comics_street`; `models/gallery.py` → `gallery_front`, `gallery_street`. Le vie sono nelle coordinate della città (y = −z di Godot) e i loro oggetti hanno i nomi che cerca il codice: `Passage`, `Sign`, `Beyond` (e `FairPoster`, la transenna col manifesto che chiude la piazza). Nelle facciate `Wide` è disegnato largo 1 m, il codice lo allarga e ricolora tutta `Awning`: quello che non deve cambiare colore va in un'altra mesh.
- `models/fair.py` → `fair_interior`, `fair_facade`, `fair_front`. Gli scaffali stanno a 2 cm dai teli: sotto 1,9 m niente sporge di più. La piazza, in `gallery.py`, si abbassa sotto il tavolato dove si monta il tendone (`TENT`).

Le collisioni della Ferramenta, delle vie e del tendone restano scatole delle scene; arredo e bancarelle portano le loro (`-convcolonly`).

## Obiettivi, cancelli e fondali

Qui si lavora nelle **coordinate della scena di Godot** (x, y in su, z): i numeri si copiano dalle collisioni. `goal_kit.Sculpt` accumula i pezzi (`box`, `lathe`, `tube`, `sheet`, tetti, finestre, palme, abeti…) dentro `with s.at(x, y, z, ry=…)`, e `export` si ferma se il modello supera il budget.

- `models/villa_goal.py`, `yacht_goal.py`, `castle_goal.py`, `island_goal.py` → l'obiettivo col paesaggio attorno, un solo nodo `Model` nella scena. Collisioni, `Marker3D`, scritte e carte restano nella scena: se sposti un muro, sposta anche la sua forma.
- `models/gates.py` → `gate_<tema>` e `gate_<tema>_leaf` (l'anta sinistra; la destra è la stessa girata), `gate_board`, `evening_sign`. `models/party.py` → `cutout_base`.
- `models/edges.py` → `edges_<tema>` ed `edges_home_<tema>`, i tetti delle schiere ai bordi. Le case sono larghe `HOUSE`, come `house` in `edge_facade.gdshader`: se cambi uno cambia l'altro.
- `models/west_square.py` → `west_square_<tema>`, selciato e arredo della piazzetta della Statua. Le case attorno le fa `City`; le collisioni, uguali nei quattro temi, sono in `west_square.tscn`: se sposti un albero o una panchina, spostali anche lì.
- `models/decor.py` → `sea_decor`, `mountain_decor`, `tropical_decor`, `gulls`, `parrots`.
- `models/statue.py` → `statue` (il `player.glb` messo in posa e reso d'oro: se cambia il giocatore, rilancialo), `statue_plinth`, `statue_roundabout`, `statue_pedestal`.
- Le superfici (`sheet`) si vedono da un lato solo: se una parete sparisce, inverti l'ordine delle righe.

## Modelli esterni

I modelli riempitivi scaricati (KayKit, Kenney, Quaternius) entrano così:

1. riga nel [registro delle licenze](../docs/licenze.md);
2. originali e file di licenza in `external/<pacchetto>/` (fuori dall'import di Godot);
3. uno script in `models/` che usa `external.py`: `load` importa, `recolor` dà a ogni casella di colore della texture un materiale della libreria e butta la texture, `resize` porta in metri. Una casella dimenticata ferma lo script con l'elenco.

L'esempio è `models/kaykit_cabinet.py`. Sulle parti piccole (pomelli, cornici) meglio la vernice del metallo: da vicino il metallo, senza niente da riflettere, sembra nero. Il modello finito segue le stesse regole dei nostri: misure vere, origine alla base, budget di triangoli, collisione.

## Se modelli a mano

Segui le stesse regole degli script:
- 1 unità = 1 m, con l'origine alla base.
- Il fronte guarda la vista frontale (−Y).
- Bevel su ogni spigolo (raggi nella guida di stile §1) e *Shade smooth by angle*; resta nel budget di triangoli.
- Solo materiali con il nome di uno della libreria; niente immagini (esporta con *Images: None*).
- Per le collisioni usa i suffissi `-col`, `-colonly` e `-convcol`.
