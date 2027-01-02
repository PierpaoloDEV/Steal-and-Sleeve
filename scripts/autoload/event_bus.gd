extends Node
## Segnali dei fatti avvenuti (furto riuscito, flagrante, cacciata, tasche svuotate,
## vendita, carta nell'album…), ascoltati da Polaroid, Foglietto, sottotitoli, audio e HUD.
## Ogni ticket aggiunge qui i segnali dei fatti che introduce. Nessuno stato.

## Una bustina è passata dallo scaffale del negozio `shop` (indice nel Run) alle tasche, a mano o con
## l'Aspiratore.
@warning_ignore("unused_signal")
signal pack_stolen(shop: int, spot: int)
## Una bustina è stata sfilata dalla tasca del giocatore `seat` ai tavoli del negozio `shop` (§3.7).
@warning_ignore("unused_signal")
signal pocket_picked(shop: int, seat: int)
## A un passante è stata sfilata dalla tasca una bustina o una carta (§3.9).
@warning_ignore("unused_signal")
signal passerby_robbed
## Una bustina afferrata dal posto `spot` del negozio `shop` è stata pagata al bancone ed è
## in tasca come "comprata". Comprare non è un furto: niente sospetto né `pack_stolen`.
@warning_ignore("unused_signal")
signal pack_bought(shop: int, spot: int)
## Un box è stato preso dal posto `spot` della vetrinetta del negozio `shop` (§3.6): è in mano, non
## ancora pagato.
@warning_ignore("unused_signal")
signal box_taken(shop: int, spot: int)
## L'Aspiratore ha preso un box dal posto `spot` della vetrinetta del negozio `shop` (§3.8 A): è già
## nel sacco.
@warning_ignore("unused_signal")
signal box_vacuumed(shop: int, spot: int)
## Un box del negozio `shop` è stato pagato al bancone ed è in mano come "comprata".
@warning_ignore("unused_signal")
signal box_bought(shop: int)
## La chiave della vetrinetta del negozio `shop` è stata rubata dal suo nascondiglio.
@warning_ignore("unused_signal")
signal key_stolen(shop: int)
## Le vetrinette del negozio `shop` sono aperte; `picked` se col Grimaldello.
@warning_ignore("unused_signal")
signal cabinet_opened(shop: int, picked: bool)
## Il passaggio della stanza segreta del negozio `shop` si sta aprendo.
@warning_ignore("unused_signal")
signal secret_opened(shop: int)
## Letto il biglietto con la parola d'ordine del casinò (§3.11).
@warning_ignore("unused_signal")
signal password_read
## Il giocatore è entrato nel negozio `shop` (l'HUD mostra i richiami di quel negozio).
@warning_ignore("unused_signal")
signal shop_entered(shop: int)
## Il giocatore è uscito dal negozio `shop`.
@warning_ignore("unused_signal")
signal shop_left(shop: int)
## Colto in flagrante nel negozio `shop`: "EHI!", la bustina torna sullo scaffale e il
## negozio ha `strikes` richiami su 3. Le bustine in tasca restano tue.
@warning_ignore("unused_signal")
signal caught_red_handed(shop: int, strikes: int)
## Una telecamera del negozio `shop` ti ha ripreso mentre rubavi (§4.4): il commesso più vicino ti
## corre incontro.
@warning_ignore("unused_signal")
signal alarm_started(shop: int)
## L'allarme del negozio `shop` è finito; `caught` se ti hanno preso, false se sei uscito prima.
@warning_ignore("unused_signal")
signal alarm_ended(shop: int, caught: bool)
## Cacciato dal negozio `shop` al terzo richiamo: chiuso per te fino a fine giornata.
## `escorted` se è la scena accompagnata (la prima della giornata), false per quella lampo.
@warning_ignore("unused_signal")
signal ejected(shop: int, escorted: bool)
## "[E] Svuota tasche" allo Scivolo (§3.4): `count` cose, bustine e box, sono scese nel Deposito.
@warning_ignore("unused_signal")
signal pockets_emptied(count: int)
## "[E] Consegna il carico" a un corriere o drone (§9.5.1): `count` cose, bustine e box, sono già nel
## Deposito.
@warning_ignore("unused_signal")
signal load_collected(count: int)
## Girato il Cartello su APERTO, o cominciata la partita: è iniziata la giornata `day`.
@warning_ignore("unused_signal")
signal day_started(day: int)
## La campanella dei negozi: "Si chiude tra un minuto!" (§3.2).
@warning_ignore("unused_signal")
signal closing_bell
## Tempo scaduto: i negozi hanno chiuso e c'è poco tempo per rientrare (§3.2).
@warning_ignore("unused_signal")
signal shops_closed
## È cominciata la sera. `lost` sono le bustine perse in tasca per non essere rientrati in
## tempo: 0 se sei rientrato.
@warning_ignore("unused_signal")
signal evening_started(lost: int)
## Al banco da lavoro si sono strappate `count` bustine (§6.2): le carte sono nel vassoio.
@warning_ignore("unused_signal")
signal packs_opened(count: int)
## Il veicolo è partito e ha venduto tutto al grossista (§5.2): `income` centesimi, già in cassa.
@warning_ignore("unused_signal")
signal vehicle_sold(income: int)
## L'asta illegale è finita (§5.4): `income` centesimi, già in cassa. Traguardo e Polaroid lo
## ascolteranno.
@warning_ignore("unused_signal")
signal auction_sold(income: int)
## La carta numero `index` del set `set_id` è entrata nell'Album (§7.4), a mano o col
## Raccoglitore.
@warning_ignore("unused_signal")
signal card_put_in_album(set_id: String, index: int)
## Il set `set_id` è completo nell'Album (§7.4): avviso a schermo, timbro "COMPLETO" e riga
## nel resoconto serale. Il traguardo sulla Lavagnetta lo ascolterà.
@warning_ignore("unused_signal")
signal set_completed(set_id: String)
## Una Monetina lanciata è caduta in `point` (nel mondo): i commessi vicini si girano a
## guardare lì (§9.1).
@warning_ignore("unused_signal")
signal coin_landed(point: Vector3)
## Lo Scontrino falso ti ha salvato da un richiamo nel negozio `shop` (§9.1).
@warning_ignore("unused_signal")
signal receipt_saved(shop: int)
## Sei rientrato travestito nel negozio `shop`, da cui eri stato cacciato (§9.1).
@warning_ignore("unused_signal")
signal disguised(shop: int)
## Comprate con Tutto lo scaffale `count` bustine nel negozio `shop` (§3.5), già nel Deposito.
@warning_ignore("unused_signal")
signal whole_shelf_bought(shop: int, count: int)
## Comprato dal tablet il livello `level` (da 1) del potenziamento `id` (§9.0); per un
## consumabile (Monetina, Travestimento) `level` è quanti ne hai adesso.
@warning_ignore("unused_signal")
signal upgrade_bought(id: String, level: int)
## Il retrobottega è stato espanso al livello `level` (§6.1): si apre un nuovo gruppo (§9.0).
@warning_ignore("unused_signal")
signal backroom_expanded(level: int)
## Il negozio `shop` della strada è salito al livello `level` (§9.4): la città lo rifà più grande.
@warning_ignore("unused_signal")
signal shop_leveled(shop: int, level: int)
## Nel negozio `shop` si è aperto il vortice di una Granata risucchiatutto (§3.8 B): `packs`
## bustine e `boxes` box sono già nel Deposito.
@warning_ignore("unused_signal")
signal vortex_opened(shop: int, packs: int, boxes: int)
## Qualcuno nel negozio `shop` ha sentito la granata, o te l'ha vista lanciare: suona la sirena e
## la saracinesca scende.
@warning_ignore("unused_signal")
signal siren_started(shop: int)
## La sirena del negozio `shop` è finita; `escaped` se sei uscito in tempo e il negozio resta
## aperto.
@warning_ignore("unused_signal")
signal siren_ended(shop: int, escaped: bool)
## Chiuso per granata: non sei uscito in tempo e il negozio `shop` resta chiuso per te fino a
## domani.
@warning_ignore("unused_signal")
signal closed_by_grenade(shop: int)
## Stamattina la traversa `street` (`Run.CrossStreets`) si è aperta (§3.1): via la grata.
@warning_ignore("unused_signal")
signal cross_street_opened(street: int)
## Sei entrato per la prima volta nella traversa `street`, spezzando il nastro; `opening_day` se è il
## giorno stesso in cui si è aperta: è il traguardo "Turista" (§2.4).
@warning_ignore("unused_signal")
signal cross_street_visited(street: int, opening_day: bool)
## L'obiettivo finale della città è comprato (§2.1), al giorno `day`: comincia la festa.
@warning_ignore("unused_signal")
signal villa_bought(day: int)
## Sbloccato il traguardo `id` (§2.4, `Achievements`), ovunque tu sia.
@warning_ignore("unused_signal")
signal achievement_unlocked(id: String)
## Il tuffo nella piscina di carte, alla fine della festa (§2.1): la Polaroid lo ascolterà.
@warning_ignore("unused_signal")
signal villa_dived
## È partito un suono che serve a giocare (§10.2, §10.3), da `source`, che si sente fino a
## `heard_from` metri: `caption` è la chiave del suo sottotitolo. Se `source` è un altoparlante con un
## suono che si ripete, il sottotitolo resta finché suona. Chi aggiunge un suono emette questo.
@warning_ignore("unused_signal")
signal sound_heard(caption: String, source: Node3D, heard_from: float)
## Qualcuno ha parlato da `source`: `speaker` è la chiave di chi è, `words` cosa si legge (la battuta,
## già nella lingua del gioco, o il borbottio).
@warning_ignore("unused_signal")
signal voice_heard(speaker: String, words: String, source: Node3D, heard_from: float)
