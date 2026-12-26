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
| `assets/audio/world/applause_loop.wav` | Red Library (USC, Craig Smith) | [R02-06-Medium Crowd Applause](https://archive.org/details/Red_Library_Crowds_Applause) | CC0 1.0 | 2026-12-26 | applausi della festa (`applause`) | cinque secondi tagliati dal file |
| `assets/audio/world/firework_1.wav` … `_3.wav` | Red Library (USC, Craig Smith) | [R04-31-Popping Balloons](https://archive.org/details/Red_Library_Foley_Props_4), [R09-59-Clicking Fire](https://archive.org/details/Red_Library_Fire) | CC0 1.0 | 2026-12-26 | fuochi d'artificio (`firework`) | tre palloncini resi molto più gravi, con sopra lo scoppiettio del fuoco |
| `assets/audio/world/thermometer_pop.wav` | Red Library (USC, Craig Smith) | [R30-41-Pull Corks Out of Bottle](https://archive.org/details/Red_Library_Foley_Props_5), [R28-11-Glass Windows Break](https://archive.org/details/Red_Library_Crashes) | CC0 1.0 | 2026-12-26 | termometro che scoppia (`thermometer_pop`) | un tappo reso più grave e vetri più acuti |
| `assets/audio/world/card_dive.wav` | Red Library (USC, Craig Smith) | [R28-55-Thumps on Large Hollow Wooden Surface](https://archive.org/details/Red_Library_Impacts), [R22-38-Crush Leaves and Twigs](https://archive.org/details/Red_Library_Foley_Props_3), [R17-54-Turning Magazine Pages](https://archive.org/details/Red_Library_Foley_Props_2) | CC0 1.0 | 2026-12-26 | tuffo nelle carte (`card_dive`) | un tonfo, foglie secche e pagine sovrapposti |
| `assets/audio/flat/stamp.wav` | Red Library (USC, Craig Smith) | [R22-43-Small Wood Drawer Close](https://archive.org/details/Red_Library_Foley_Props_3), [R17-43-Card Game](https://archive.org/details/Red_Library_Foley_Props_4) | CC0 1.0 | 2026-12-26 | timbro di rogito, traguardi, "RECORD!", "COMPRATO" e set completi (`stamp`) | un cassetto che si chiude e una carta |
| `assets/audio/flat/ui_touch_1.wav` … `_4.wav` | Red Library (USC, Craig Smith) | [R17-43-Card Game](https://archive.org/details/Red_Library_Foley_Props_4) | CC0 1.0 | 2026-12-26 | voce sfiorata col mouse o coi tasti (`ui_touch`) | quattro tocchi di carta, resi più acuti |
| `assets/audio/flat/ui_press_1.wav` … `_3.wav` | Red Library (USC, Craig Smith) | [R17-43-Card Game](https://archive.org/details/Red_Library_Foley_Props_4) | CC0 1.0 | 2026-12-26 | pulsante premuto (`ui_press`) | tre colpi di carta, resi un po' più acuti |
| `assets/audio/flat/ui_sheet_1.wav` … `_3.wav` | Red Library (USC, Craig Smith) | [R17-54-Turning Magazine Pages](https://archive.org/details/Red_Library_Foley_Props_2) | CC0 1.0 | 2026-12-26 | foglio che arriva o se ne va (`ui_sheet`) | tre pagine tagliate dal file |
| `assets/audio/flat/ui_pen_1.wav` … `_3.wav`, `ui_signature.wav` | Red Library (USC, Craig Smith) | [R09-64-Pen or Tape Scratches](https://archive.org/details/Red_Library_Foley_Props_1) | CC0 1.0 | 2026-12-26 | penna che scrive un numero e firma del rogito (`ui_pen`, `ui_signature`) | tratti tagliati dal file |
| `assets/audio/flat/ui_tape.wav` | Red Library (USC, Craig Smith) | [R20-12-Paper Rips](https://archive.org/details/Red_Library_Foley_Props_4) | CC0 1.0 | 2026-12-26 | nastro adesivo (`ui_tape`) | uno strappo, senza i bassi |
| `assets/audio/flat/receipt_print_1.wav` … `_4.wav` | Red Library (USC, Craig Smith) | [R19-50-Teletype Machine Printing](https://archive.org/details/Red_Library_Communications), [R16-41-Typewriter Roller Movements](https://archive.org/details/Red_Library_Communications) | CC0 1.0 | 2026-12-26 | stampante di scontrino e rogito (`receipt_print`) | una telescrivente resa più acuta, con lo scatto di un rullo all'inizio |
| `assets/audio/flat/receipt_tear.wav` | Red Library (USC, Craig Smith) | [R20-12-Paper Rips](https://archive.org/details/Red_Library_Foley_Props_4) | CC0 1.0 | 2026-12-26 | scontrino strappato (`receipt_tear`) | uno strappo tagliato dal file, reso un po' più grave |
| `assets/audio/flat/auction_knock.wav` | Red Library (USC, Craig Smith) | [R09-26-Various Knocks](https://archive.org/details/Red_Library_Doors) | CC0 1.0 | 2026-12-26 | bussata dell'asta (`auction_knock`) | tre colpi tagliati dal file, resi più gravi |
| `assets/audio/flat/auction_gavel.wav` | Red Library (USC, Craig Smith) | [R22-36-Bang on Wooden Table](https://archive.org/details/Red_Library_Foley_Props_3) | CC0 1.0 | 2026-12-26 | martelletto dell'asta (`auction_gavel`) | due colpi tagliati dal file, resi più acuti |
| `assets/audio/flat/auction_bid_1.wav` … `_10.wav`, `assets/audio/world/garage_countdown.wav` | noi, con i campioni di Versilian Studios | [VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE) | CC0 1.0 | 2026-12-26 | rilanci dell'asta (`auction_bid`) e conto alla rovescia dell'Astronave (`garage_countdown`) | composti in REAPER col glockenspiel |
| `assets/audio/world/garage_cough.wav` | Red Library (USC, Craig Smith) | [R02-25-Sputtering Propeller](https://archive.org/details/Red_Library_Aircraft_Props) | CC0 1.0 | 2026-12-26 | pickup che tossisce (`garage_cough`) | l'avviamento tagliato dal file |
| `assets/audio/world/garage_van_horn.wav` | Red Library (USC, Craig Smith) | [R12-42-Old Car Horn](https://archive.org/details/Red_Library_Bells_Horns_Whistles) | CC0 1.0 | 2026-12-26 | clacson del furgone (`garage_van_horn`) | due colpi dello stesso clacson |
| `assets/audio/world/garage_truck_horn.wav` | Red Library (USC, Craig Smith) | [R04-22-Long Car Horn Blast](https://archive.org/details/Red_Library_Bells_Horns_Whistles) | CC0 1.0 | 2026-12-26 | clacson del camion (`garage_truck_horn`) | reso più grave |
| `assets/audio/world/garage_semi_horn.wav` | Red Library (USC, Craig Smith) | [R20-24-Diesel Train with Air Horn](https://archive.org/details/Red_Library_Trains) | CC0 1.0 | 2026-12-26 | tromba del Tir (`garage_semi_horn`) | reso più grave |
| `assets/audio/world/garage_rotor.wav` | Red Library (USC, Craig Smith) | [R03-02-Helicopter Flying in Place](https://archive.org/details/Red_Library_Aircraft_Misc) | CC0 1.0 | 2026-12-26 | rotore dell'elicottero (`garage_rotor`) | sei pezzi sempre più veloci |
| `assets/audio/world/garage_ufo.wav` | Red Library (USC, Craig Smith) | [R04-52-Sci-Fi Oscillation](https://archive.org/details/Red_Library_Sci-Fi) | CC0 1.0 | 2026-12-26 | UFO che parte (`garage_ufo`) | reso più acuto |
| `assets/audio/world/garage_rocket.wav` | Red Library (USC, Craig Smith) | [R19-38-Rocket Fly By](https://archive.org/details/Red_Library_Aircraft_Misc) | CC0 1.0 | 2026-12-26 | decollo dell'Astronave (`garage_rocket`) | reso un po' più grave |
| `assets/audio/world/guest_rich.wav` | Red Library (USC, Craig Smith) | [R18-26-Open and Close Latches on Wooden Case](https://archive.org/details/Red_Library_Machines_2), [R04-61-Bicycle Bell](https://archive.org/details/Red_Library_Bells_Horns_Whistles), [R15-81-Metal Clanking Coins](https://archive.org/details/Red_Library_Foley_Props_1) | CC0 1.0 | 2026-12-26 | arriva il Riccone (`guest_rich`) | una serratura, un campanello e monetine |
| `assets/audio/world/guest_influencer.wav` | Red Library (USC, Craig Smith); noi, con i campioni di Versilian Studios | [R20-02-Manual Typewriter](https://archive.org/details/Red_Library_Communications), [VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE) | CC0 1.0 | 2026-12-26 | arriva l'Influencer (`guest_influencer`) | tasti di macchina da scrivere come scatti e un arpeggio d'arpa |
| `assets/audio/world/polaroid.wav` | Red Library (USC, Craig Smith) | [R16-41-Typewriter Roller Movements](https://archive.org/details/Red_Library_Communications), [R28-06-Cory Electric Knife Sharpener](https://archive.org/details/Red_Library_Tools) | CC0 1.0 | 2026-12-26 | scatto della Polaroid (`polaroid`) | un rullo da macchina da scrivere e il motorino di un affilacoltelli |
| `assets/audio/flat/street_province_loop.wav` | Red Library (USC, Craig Smith) | [R20-05-Distant Traffic in City](https://archive.org/details/Red_Library_Ambience_2) | CC0 1.0 | 2026-12-26 | strada della città di provincia (`street_province`) | tratto tagliato dal file |
| `assets/audio/flat/animals_province_loop.wav` | Red Library (USC, Craig Smith) | [R04-34-Bird Songs](https://archive.org/details/Red_Library_Animals_Birds) | CC0 1.0 | 2026-12-26 | uccellini della città di provincia (`animals_province`) | tratto tagliato dal file |
| `assets/audio/flat/street_sea_loop.wav` | Red Library (USC, Craig Smith) | [R23-46-Beach Waves](https://archive.org/details/Red_Library_Water_2) | CC0 1.0 | 2026-12-26 | mare della città di mare (`street_sea`) | tratto tagliato dal file |
| `assets/audio/flat/animals_sea_loop.wav` | Red Library (USC, Craig Smith) | [R04-46-Seagulls at Beach](https://archive.org/details/Red_Library_Animals_Birds) | CC0 1.0 | 2026-12-26 | gabbiani della città di mare (`animals_sea`) | tratto tagliato dal file |
| `assets/audio/flat/street_mountain_loop.wav` | Red Library (USC, Craig Smith) | [R23-39-Small Stream or River](https://archive.org/details/Red_Library_Water_2) | CC0 1.0 | 2026-12-26 | fondo del borgo di montagna (`street_mountain`) | tratto tagliato dal file |
| `assets/audio/flat/animals_mountain_loop.wav` | Red Library (USC, Craig Smith) | [R25-19-Foley Cow Bell](https://archive.org/details/Red_Library_Bells_Horns_Whistles), [R30-40-Western Meadow Lark Calls](https://archive.org/details/Red_Library_Animals_Birds) | CC0 1.0 | 2026-12-26 | campanacci del borgo di montagna (`animals_mountain`) | tratto tagliato dal file |
| `assets/audio/flat/street_tropical_loop.wav` | Red Library (USC, Craig Smith) | [R23-14-Waves Crashing at Beach](https://archive.org/details/Red_Library_Water_1) | CC0 1.0 | 2026-12-26 | mare della città tropicale (`street_tropical`) | tratto tagliato dal file |
| `assets/audio/flat/animals_tropical_loop.wav` | Red Library (USC, Craig Smith) | [R01-61-Exotic Birds and Monkeys](https://archive.org/details/Red_Library_Ambience_1) | CC0 1.0 | 2026-12-26 | uccelli della città tropicale (`animals_tropical`) | tratto tagliato dal file |
| `assets/audio/flat/murmur_small_loop.wav` | Red Library (USC, Craig Smith) | [R08-41-Small Gathering of Friends](https://archive.org/details/Red_Library_Crowds_Indoor_1) | CC0 1.0 | 2026-12-26 | brusio dei negozi di livello 1 e 2 (`murmur_small`) | tratto tagliato dal file |
| `assets/audio/flat/murmur_medium_loop.wav` | Red Library (USC, Craig Smith) | [R05-06-Congenial Crowd](https://archive.org/details/Red_Library_Crowds_Indoor_1) | CC0 1.0 | 2026-12-26 | brusio dei negozi di livello 3 e 4 (`murmur_medium`) | tratto tagliato dal file |
| `assets/audio/flat/murmur_large_loop.wav` | Red Library (USC, Craig Smith) | [R05-16-Large Crowd Rumble](https://archive.org/details/Red_Library_Crowds_Indoor_1) | CC0 1.0 | 2026-12-26 | brusio dei negozi di livello 5 e 6 (`murmur_large`) | tratto tagliato dal file |
| `assets/audio/flat/murmur_fair_loop.wav` | Red Library (USC, Craig Smith) | [R08-05-Large Group at Event](https://archive.org/details/Red_Library_Crowds_Outdoor) | CC0 1.0 | 2026-12-26 | brusio della Fiera (`murmur_fair`) | tratto tagliato dal file |
| `assets/audio/world/machine_belt_loop.wav` | Red Library (USC, Craig Smith) | [R12-51-Steady Motor Running](https://archive.org/details/Red_Library_Machines_1) | CC0 1.0 | 2026-12-26 | nastri (`machine_belt`) | tratto tagliato dal file |
| `assets/audio/world/machine_rollers_loop.wav` | Red Library (USC, Craig Smith) | [R20-11-Machine with Squeaking Metal Wheels](https://archive.org/details/Red_Library_Machines_2) | CC0 1.0 | 2026-12-26 | baia, Raccoglitore, Alimentatore e Nastro al veicolo (`machine_rollers`) | tratto tagliato dal file |
| `assets/audio/world/machine_desk_loop.wav` | Red Library (USC, Craig Smith) | [R17-42-Paper Rattling](https://archive.org/details/Red_Library_Foley_Props_2) | CC0 1.0 | 2026-12-26 | sbustatore (`machine_desk`) | tratto tagliato dal file |
| `assets/audio/world/machine_arm_loop.wav` | Red Library (USC, Craig Smith) | [R18-20-Small Electric Tool Buzzing](https://archive.org/details/Red_Library_Tools) | CC0 1.0 | 2026-12-26 | braccio meccanico (`machine_arm`) | tratto tagliato dal file |
| `assets/audio/world/machine_line_loop.wav` | Red Library (USC, Craig Smith) | [R17-37-Rhythmic Machine](https://archive.org/details/Red_Library_Machines_2) | CC0 1.0 | 2026-12-26 | linea automatica (`machine_line`) | tratto tagliato dal file |
| `assets/audio/world/machine_duplicator_loop.wav` | Red Library (USC, Craig Smith) | [R17-02-Old Office Machines](https://archive.org/details/Red_Library_Machines_2) | CC0 1.0 | 2026-12-26 | Duplicatore (`machine_duplicator`) | tratto tagliato dal file |
| `assets/audio/world/machine_hub_loop.wav` | Red Library (USC, Craig Smith) | [R19-49-Old Tape Recorder On and Off](https://archive.org/details/Red_Library_Machines_2) | CC0 1.0 | 2026-12-26 | Centralina (`machine_hub`) | tratto tagliato dal file |
| `assets/audio/world/machine_sorter_1.wav` … `_5.wav` | Red Library (USC, Craig Smith) | [R18-26-Open and Close Latches on Wooden Case](https://archive.org/details/Red_Library_Machines_2) | CC0 1.0 | 2026-12-26 | smistatori, divisore e unione (`machine_sorter`) | 5 colpi tagliati dal file |
| `assets/audio/world/machine_box_1.wav` … `_4.wav` | Red Library (USC, Craig Smith) | [R17-54-Turning Magazine Pages](https://archive.org/details/Red_Library_Foley_Props_2) | CC0 1.0 | 2026-12-26 | carte nella cassetta (`machine_box`) | 4 colpi tagliati dal file |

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
