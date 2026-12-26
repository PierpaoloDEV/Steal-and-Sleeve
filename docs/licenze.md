# Registro delle licenze

> Ogni file fatto da altri che entra nel progetto ha una riga qui **nello stesso commit**. Il gioco si vende: entra solo ciò che permette l'uso commerciale.

## Regole

1. **Leggi la licenza sulla pagina di quel file**, non quella del sito: su OpenGameArt e Freesound ogni file ha la sua.
2. **Vanno bene:** CC0, MIT, SIL OFL. **CC-BY** solo se non c'è un'alternativa CC0, e allora l'autore va nei crediti del gioco. Se una pagina offre più licenze, scegli la CC0 e scrivilo.
3. **Non vanno bene:** "solo uso personale", NC (non commerciale), ND (niente modifiche), SA e GPL (obblighi su ciò che ne deriva), licenza mancante o poco chiara, personaggi e marchi esistenti.
4. **Tieni il file di licenza originale** accanto ai file: modelli in `blender/external/<pacchetto>/`, audio in `assets/audio/licenses/<pacchetto>/`, caratteri in `assets/fonts/<carattere>/`. Se il pacchetto non ne ha uno, salva lì il testo della pagina in `LICENSE.txt`.
5. **Aggiungi la riga** con: nome, autore, pagina (il file preciso, non la home), licenza, data in cui l'hai scaricato, dove si usa. Un file tolto dal gioco perde la sua riga.
6. **IA:** se la pagina dice che è stata usata, scrivilo nelle note: i negozi come Steam chiedono di dichiararlo.

## Modelli

| Nome | Autore | Pagina | Licenza | Scaricato | Dove si usa | Note |
|---|---|---|---|---|---|---|
| `cabinet_small_decorated` di Furniture Bits 1.0 | Kay Lousberg (KayKit) | [GitHub](https://github.com/KayKit-Game-Assets/KayKit-Furniture-Bits-1.0) (commit `96d5930`), [itch.io](https://kaylousberg.itch.io/furniture-bits) | CC0 1.0 | 2026-12-23 | `assets/models/kaykit_cabinet.glb`, prova di #136: non è ancora in nessuna scena | ricolorato con i nostri materiali; niente IA |

## Musica

Nessun file per ora.

## Voci, effetti e ambiente

| Nome | Autore | Pagina | Licenza | Scaricato | Dove si usa | Note |
|---|---|---|---|---|---|---|
| `assets/audio/flat/tear.wav` | noi (registrazione propria) | — | nostra | con #57 | strappo della bustina (`BenchSounds`) | confermato da Domenico il 2026-12-25; si tiene questo |
| `assets/audio/voices/ah.wav`, `mh.wav`, `talk.wav` | Flynn413 | [Talk_Default_High01](https://freesound.org/people/Flynn413/sounds/618161/) | CC0 1.0 | 2026-12-24 | voci di tutti i personaggi (`Babble`) | primi tre pezzi del file, in mono e allo stesso volume |
| `assets/audio/voices/ehi.wav` | Flynn413 | [Talk_Fear_High02](https://freesound.org/people/Flynn413/sounds/618173/) | CC0 1.0 | 2026-12-24 | "EHI!" e "FUORI!" di commessi e controllori (`Babble`) | secondo pezzo del file, in mono e allo stesso volume |
| `assets/audio/world/clerk_step_1.wav` … `_6.wav` | Red Library (USC, Craig Smith) | [R10-05 Footsteps on Hard Tile Floor](https://archive.org/details/Red_Library_Footsteps_1) | CC0 1.0 | 2026-12-25 | passi dei commessi (`clerk_step`) | sei passi tagliati dal file |
| `assets/audio/world/guard_keys_1.wav` … `_4.wav` | Red Library (USC, Craig Smith) | [R15-81 Metal Clanking Coins](https://archive.org/details/Red_Library_Foley_Props_1) | CC0 1.0 | 2026-12-25 | chiavi del controllore (`guard_keys`) | monetine rese più acute |
| `assets/audio/flat/vacuum_loop.wav` | Red Library (USC, Craig Smith) | [R16-47 Vacuum Running Closer](https://archive.org/details/Red_Library_Machines_1) | CC0 1.0 | 2026-12-25 | motore dell'aspiratore (`vacuum`) | reso più acuto, con meno forza attorno a 1760 Hz |
| `assets/audio/world/guard_whistle_1.wav` … `_3.wav` | strongbot | [metal whistle](https://freesound.org/people/strongbot/sounds/568995/) | CC0 1.0 | 2026-12-25 | fischietto del controllore (`guard_whistle`) | tre fischi tagliati dall'anteprima OGG in alta qualità della pagina |
| `assets/audio/flat/closing_bell.wav` | Red Library (USC, Craig Smith) | [R04-40 Department Store Chimes](https://archive.org/details/Red_Library_Bells_Horns_Whistles) | CC0 1.0 | 2026-12-25 | campanella di chiusura (`closing_bell`) | tre rintocchi tagliati dal file, resi più acuti |
| `assets/audio/world/siren_loop.wav` | Red Library (USC, Craig Smith) | [R18-45 European Siren](https://archive.org/details/Red_Library_Sirens) | CC0 1.0 | 2026-12-25 | sirena della granata (`siren`) | due "ni-no" tagliati dal file, resi un po' più lenti e gravi |
| `assets/audio/world/alarm_loop.wav` | Red Library (USC, Craig Smith) | [R20-21 Telephone Rings - Metal Bell](https://archive.org/details/Red_Library_Communications) | CC0 1.0 | 2026-12-25 | allarme dei negozi (`alarm`) | due squilli tagliati dal file, resi più acuti |
| `assets/audio/world/grenade_tick_1.wav` … `_6.wav` | Red Library (USC, Craig Smith) | [R20-16 Mechanical Clock Tick-Tocks](https://archive.org/details/Red_Library_Machines_2) | CC0 1.0 | 2026-12-25 | ticchettio della granata (`grenade_tick`) | sei ticchettii tagliati dal file, resi più acuti |
| `assets/audio/world/grenade_wind_loop.wav` | Red Library (USC, Craig Smith) | [R21-38 Good Mechanical Wind](https://archive.org/details/Red_Library_Nature_Wind) | CC0 1.0 | 2026-12-25 | risucchio della granata (`grenade_wind`) | reso più acuto |
| `assets/audio/world/grenade_pop_1.wav` … `_3.wav` | Red Library (USC, Craig Smith) | [R30-41 Pull Corks Out of Bottle](https://archive.org/details/Red_Library_Foley_Props_5) | CC0 1.0 | 2026-12-25 | vortice che si chiude (`grenade_pop`) | tre tappi tagliati dal file, resi più gravi |
| `assets/audio/world/courier_bell_1.wav` … `_3.wav` | Red Library (USC, Craig Smith) | [R04-61 Bicycle Bell](https://archive.org/details/Red_Library_Bells_Horns_Whistles) | CC0 1.0 | 2026-12-25 | campanello del corriere (`courier_bell`) | tre scampanellate tagliate dal file |
| `assets/audio/world/courier_horn_1.wav`, `_2.wav` | Red Library (USC, Craig Smith) | [R12-45 Car Horn Beeps](https://archive.org/details/Red_Library_Bells_Horns_Whistles) | CC0 1.0 | 2026-12-25 | clacson del corriere (`courier_horn`) | due colpi di clacson, resi più acuti |
| `assets/audio/world/courier_engine_loop.wav` | Red Library (USC, Craig Smith) | [R16-55 Outdoor Small Gas Engine](https://archive.org/details/Red_Library_Machines_1) | CC0 1.0 | 2026-12-25 | motorino del corriere (`courier_engine`) | reso più veloce e acuto |
| `assets/audio/flat/bench_deal_1.wav` … `_6.wav` | Red Library (USC, Craig Smith) | [R17-43 Card Game](https://archive.org/details/Red_Library_Foley_Props_4) | CC0 1.0 | 2026-12-26 | carte posate (`bench_deal`) | sei colpi di carta tagliati dal file |
| `assets/audio/flat/bench_flip_1.wav` … `_3.wav` | Red Library (USC, Craig Smith) | [R17-43 Card Game](https://archive.org/details/Red_Library_Foley_Props_4) | CC0 1.0 | 2026-12-26 | carta che si gira (`bench_flip`) | tre fruscii tagliati dal file |
| `assets/audio/flat/bench_rarity0.wav` | Red Library (USC, Craig Smith) | [R17-43 Card Game](https://archive.org/details/Red_Library_Foley_Props_4) | CC0 1.0 | 2026-12-26 | carta Comune girata (`bench_rarity0`) | un fruscio tagliato dal file |
| `assets/audio/flat/bench_star0.wav` … `bench_star5.wav`, `bench_rarity1.wav` … `bench_rarity5.wav`, `bench_golden.wav`, `bench_holo.wav` | noi, con i campioni di Versilian Studios | [VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE) | CC0 1.0 | 2026-12-26 | stelle, frasi delle rarità, luce dorata e olografiche (`BenchSounds`) | composti in REAPER con arpa, glockenspiel, timpani e trombe |
| `assets/audio/flat/bench_drum.wav` | noi, con i campioni di Versilian Studios e Virtuosity | [VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE), [Virtuosity Drums](https://github.com/sfzinstruments/virtuosity_drums) | CC0 1.0 | 2026-12-26 | tamburo della scalata (`bench_drum`) | timpano e cassa insieme |

## Caratteri

Tutti SIL OFL 1.1: elenco e provenienza in [`assets/fonts/README.md`](../assets/fonts/README.md).

## Strumenti

Servono a sviluppare; il file di licenza è nella loro cartella.

| Nome | Licenza | Dove |
|---|---|---|
| gdUnit4 | MIT | `addons/gdUnit4/` |
| Funplay MCP for Godot | MIT | `addons/funplay_mcp/` |
| Skill di Claude per grafica e audio | MIT e Apache 2.0 | `.claude/skills/`, provenienza in [`CREDITS-grafica-audio.md`](../.claude/skills/CREDITS-grafica-audio.md) |

## Fonti scelte

Da qui si parte quando serve un file nuovo. Licenze controllate il 2026-12-23 sulle pagine, tranne dove è scritto: vanno rilette comunque al momento di scaricare.

| Uso | Fonte | Licenza | Note |
|---|---|---|---|
| Modelli riempitivi | [KayKit](https://kaylousberg.itch.io/) | CC0 | i pacchetti gratuiti sono anche su [GitHub](https://github.com/KayKit-Game-Assets) |
| Modelli riempitivi, effetti, interfaccia | [Kenney](https://kenney.nl/assets) | CC0 | il sito blocca i controlli automatici: licenza da rileggere nel browser |
| Modelli riempitivi | [Quaternius](https://quaternius.com/) | CC0 | controllato [Buildings Pack](https://quaternius.com/packs/buildings.html) |
| Musica | [Tallbeard Music Loop Bundle](https://tallbeard.itch.io/music-loop-bundle) | CC0 | niente IA |
| Musica | [Saucer Lane](https://sheetwise.itch.io/saucer-lane-cafe-bgm-loops) e [Soft Rooms](https://sheetwise.itch.io/soft-rooms-bgm-loops) | CC0 | l'autore dichiara che un assistente IA ha aiutato a scrivere il codice che le compone; nessun modello che genera audio |
| Musica | [Bossa Shop Theme](https://opengameart.org/content/bossa-shop-theme-in-low-fi-and-hd) | CC0 o CC-BY 3.0 | prendiamo la CC0 |
| Voci | [Babble Engine](https://github.com/wrongfloor-dev/babble-engine) | MIT | provato e scartato (#148): le voci sintetiche suonano inquietanti |
| Ambiente ed effetti | [OpenGameArt](https://opengameart.org/) e [Freesound](https://freesound.org/) | solo i file CC0 | da Freesound si scarica a mano dal sito, non con l'API |

**Escluse:** Sonniss, Sketchfab e tutto ciò che non permette l'uso commerciale.
