class_name City
extends Node3D
## La città in un'unica scena, senza caricamenti (SPEC §3.1, §12.4).
## La strada principale corre lungo +X, dritta, con le facciate a `STREET_HALF` metri dal
## centro: a sud (+Z) il tuo negozio al lotto 0, con locale e retrobottega; di fronte, a
## nord, la Ferramenta (chiusa per ora). Poi 8 lotti da 20 m, 4 per lato: i negozi posseduti
## vengono dal `Run`, ognuno un'istanza di `shop.tscn` al centro del suo lotto con la facciata sul
## marciapiede. Tutto il resto della strada sono palazzine attaccate (`Palazzine`): nei lotti
## ancora senza negozio, ai lati e sopra i negozi, accanto al tuo. Le due traverse
## (`CrossStreet`) hanno altri 6 lotti l'una e in fondo alla Galleria la piazza col tendone della Fiera,
## la domenica; finché sono chiuse c'è una grata, da cui la via si vede già. In fondo alla strada il cancello, ai piedi della collinetta con la villa.
## Tutto attorno edifici, siepi e la collina chiudono la città senza muri invisibili.
## I lotti seguono il Run anche mentre giochi: un negozio comprato dal tablet compare al lotto
## libero più vicino al posto delle palazzine, uno potenziato viene rifatto più grande (§3.1, §9.4).
## Commessi attivi solo nel negozio dove sei e in quelli accanto (`ACTIVE_SPAN`).
## Segue il ciclo della giornata del Run (§2, §3.2): campanella, chiusura, rientro nel tuo
## negozio o ritorno a casa a tempo scaduto, asta illegale, luce del giorno e della sera,
## conferma del Cartello e scontrino del resoconto prima della giornata dopo.
## In fondo, di sera, l'agente al cancello vende la villa (`VillaGate`): da lì la festa
## (`VillaFinale`), il Rogito, i titoli di coda e la scelta (§2.1). Dopo, il cancello resta aperto e
## vialetto e villa si visitano a piedi.
##
## Le distanze di §3.1 non stanno tutte insieme sulla pianta (con lotti da 20 m e 2 m di
## palazzine tra uno e l'altro le traverse a 50 e 95 m cadrebbero dentro i lotti): restano esatti i
## negozi di partenza (25 e 47 m); la Via delle fumetterie passa tra la seconda e la terza fila di
## lotti (62 m) e la Galleria subito prima del cancello (114 m), tutte e due larghe 10 m dall'incrocio in
## poi, così la terza e la quarta fila stanno a 77 e 99 m e il cancello a 122. I lotti delle traverse stanno dietro quelli della
## strada: in linea d'aria a 83–118 m (Via delle fumetterie) e 120–147 m (Galleria) dalla tua porta.

const SHOP_SCENE := preload("res://scenes/city/shop.tscn")

## Metà della strada da facciata a facciata: la Ferramenta è a ~15 m dalla tua porta.
const STREET_HALF := 7.5
## La tua porta, sul marciapiede: da qui si misurano le distanze di §3.1.
const YOUR_DOOR := Vector3(0, 0, STREET_HALF)
const LOT_WIDTH := 20.0
const LOT_DEPTH := 40.0
## Dove cadono i centri delle file di lotti lungo la strada, dalla tua porta.
const LOT_COLUMNS: Array[float] = [25.0, 47.0, 77.0, 99.0]
## In che ordine si riempiono gli 8 lotti (fila, lato): in alternanza tra i lati, prima
## avanzando lungo la strada, poi tornando indietro sull'altro lato. Lato +1 = sud, -1 = nord.
const LOT_ORDER: Array[Vector2i] = [
	Vector2i(0, 1), Vector2i(1, -1), Vector2i(2, 1), Vector2i(3, -1),
	Vector2i(0, -1), Vector2i(1, 1), Vector2i(2, -1), Vector2i(3, 1),
]
## Le due traverse (§3.1): dove incrociano la strada e quanto sono larghe.
const COMICS_STREET_X := 62.0
const GALLERY_X := 114.0
const CROSS_STREET_WIDTH := 10.0
## Il cancello della villa, in fondo alla strada, e la collinetta dietro.
const GATE_X := 122.0
const HILL_START := 123.5
const HILL_SLOPE := 15.5
const HILL_END := 187.0
const HILL_HEIGHT := 8.0
const VILLA_X := 152.0
const VILLA_SIZE := Vector3(16, 7, 12)
## Fin dove arriva la città: edifici in fondo ai lotti e oltre il tuo negozio.
const BACK_Z := STREET_HALF + LOT_DEPTH
const WEST_X := -12.0
## La piazzetta all'inizio della strada, oltre `WEST_X` (§3.1): chiusa dalle case sugli altri tre
## lati, col monumento della Statua in mezzo (§9.8). Le case a sud sono sottili: dietro c'è il retrobottega.
const WEST_SQUARE := Rect2(WEST_X - 30.0, -14.0, 30.0, 28.0)
const WEST_SQUARE_SOUTH_DEPTH := 1.5
## Il tuo negozio: il locale sulla strada e il retrobottega dietro (§3.1, §6).
const YOUR_SHOP_WIDTH := 12.0
## Quanto resta libero tra i muri del retrobottega e gli edifici che gli fanno posto: a ovest
## niente, dietro la stradina del veicolo le palazzine che la chiudono.
const HOME_WEST_GAP := 0.3
const HOME_SOUTH_GAP := Palazzine.DEPTH + 0.2
## La Ferramenta Industriale, di fronte (§6.3): per ora chiusa e al buio.
const HARDWARE_SIZE := Vector2(16, 12)
## I commessi ragionano nel negozio dove sei e in quelli accanto: quelli entro questa
## distanza lungo la strada (la stessa fila sull'altro lato e le file vicine, anche di là da un incrocio).
const ACTIVE_SPAN := 31.0
## Le palazzine: ogni lotto ne riempie il suo tratto di strada, metà dei 2 m che lo separano dai
## vicini compresa; sulla strada vanno dal muro a ovest al cancello.
const LOT_REACH := 11.0
## Quanto sono alti da fuori un negozio e il Megastore, che ha due piani: sopra ci vanno i piani
## delle palazzine, un filo sopra la facciata per non toccare il soffitto. Lo stesso per il tuo negozio
## e la Ferramenta, tetto compreso. Un test li controlla.
const MEGASTORE_LEVEL := 6
const SHOP_TOP := 3.02
const MEGASTORE_TOP := 6.62
const YOUR_SHOP_TOP := 3.7
const YOUR_SHOP_OUTER := 12.4
const HARDWARE_TOP := 5.2
## Le palazzine accanto al cancello arrivano fino in fondo ai lotti: di fianco guardano la collina.
const GATE_HOUSES_DEPTH := LOT_DEPTH
## L'aspetto (§12.6): il fondale fisso viene dal tema (`CityTheme`). Le misure qui sopra sono
## la pianta della città (minimappa, lotti, distanze di §3.1); un test controlla che il
## fondale le rispetti.
const FAIR_FRONT_SCENE := preload("res://scenes/city/visual/fair_front.tscn")

## Un salto nella prossima città è deciso: `next` è già alla sua prima mattina, e questa scena ha finito
## (§9.8). Chi tiene la scena salva `next` e la sostituisce.
signal city_left(next: Run)

## Le domande del foglietto di conferma.
enum Asking { OPEN_SHOP, DEPART, VILLA }

var run: Run
## I negozi del Run, nello stesso ordine: `shops[i]` è il negozio `i` del Run, al lotto i + 1.
var shops: Array[Shop] = []
## Il tendone della Fiera (§7.1), in piazza solo la domenica; null se non c'è.
var fair: Shop
## Le due nuove vie, nell'ordine di `Run.CrossStreets`.
var cross_streets: Array[CrossStreet] = []
## Le palazzine di ogni lotto: tutto il lotto se è senza negozio, i lati e sopra se ce l'ha.
var houses := {}
var _lots: Node3D
var villa: StaticBody3D
## Il cancello col termometro e l'agente immobiliare.
var gate: VillaGate
## La festa dell'obiettivo finale (§2.1), poi il Rogito e i titoli di coda.
var finale: VillaFinale
var deed_sheet: DeedSheet
var credits: CreditsRoll
## I quattro fogli del cambio città (§9.8), dal Rogito o dall'agente.
var change_sheet: CityChangeSheet
## Il tema della città (§3.1) e la Statua (§9.8).
var theme: CityTheme
var statue: CityStatue
var minimap: Minimap
var your_shop: YourShop
## Corriere e droni che ti seguono per strada (§9.5.1).
var couriers: StreetCouriers
## Chi passa per strada, a volte con qualcosa che sporge dalla tasca (§3.9).
var passersby: Passersby
## La Ferramenta Industriale (§6.3), di fronte al tuo negozio.
var hardware: HardwareStore
## La domanda "Apri il negozio e inizia la giornata?", aperta quando giri il Cartello, o la
## conferma della partenza del veicolo (§5.2).
var confirm: ConfirmNote
## Lo scontrino del resoconto serale (§5.5), stampato girando il Cartello.
var receipt: DayReceipt
## L'avviso "Set completato" (§7.4), che non ferma il gioco.
var set_notice: SetCompletedNotice
## Il post-it dei traguardi sbloccati (§2.4).
var achievement_notice: AchievementNotice
## La luce dei preset (`res://assets/environments/`), secondo l'ora e dove sei.
var lighting: CityLighting
## I rumori di fondo della strada e dei negozi (§10.3).
var ambience: PlaceAmbience
## Il tablet (§9.0): la sera Tab lo tira fuori ovunque tu sia; di giorno è appeso nel retrobottega
## (`WallTablet`) e si legge soltanto da lì.
var tablet: Tablet
## La schermata di Tutto lo scaffale (§3.5), aperta al bancone di un negozio.
var whole_shelf: WholeShelfPanel
## Il pannello delle regole dello Smistatore programmabile (§6.4), aperto con E nel retrobottega.
var sorter_panel: SorterPanel
var hub_panel: HubPanel
## Il Foglietto in mano, il primo giorno (§2.2).
var todo_note: TodoNote

var _player: Player
## La fase del Run e la campanella all'ultimo controllo: quando cambiano lo si dice
## sull'EventBus e la città si rimette in pari (luce, rientro a casa).
var _seen_phase := -1
var _seen_bell := false
var _seen_day := 0
var _bell: AudioStreamPlayer
var _fade: ColorRect
## A cosa risponde il foglietto aperto: girare il Cartello o far partire il veicolo.
var _asking := Asking.OPEN_SHOP
## Il veicolo di cui si chiede la partenza.
var _departing := 0
var _sale_words: Label3D


func _ready() -> void:
	if Game.run == null:
		Game.start(Run.new_game())
	setup(Game.run)


## Costruisce la città del Run: strada, tuo negozio, Ferramenta, lotti coi negozi posseduti,
## traverse, cancello e collinetta con la villa.
func setup(p_run: Run) -> void:
	run = p_run
	theme = CityTheme.of_city(run.city)
	_build_scenery()
	_build_cross_streets()
	_build_your_shop()
	_build_statue()
	_build_street_houses()
	_build_lots()
	_build_minimap()
	_build_ambience()
	_build_day_cycle()
	_build_tablet()
	_build_finale()
	_build_todo_note()
	_place_player()
	_build_couriers()
	_build_passersby()
	_start_first_day()
	_update_clerks()
	_watch_day()
	SaveSystem.about_to_save.connect(_remember_player)


## Ricaricando, il giocatore ritorna dove stava all'ultimo salvataggio (§12.5).
func _place_player() -> void:
	var player := _find_player()
	if player == null or not run.has_player_spot:
		return
	player.global_position = run.player_position
	player.rotation.y = run.player_yaw
	player.velocity = Vector3.ZERO


## Il Foglietto, in basso a sinistra sopra il resto dell'HUD.
func _build_todo_note() -> void:
	var hud := CanvasLayer.new()
	hud.name = "NoteHud"
	hud.layer = 11
	add_child(hud)
	todo_note = TodoNote.new()
	todo_note.name = "TodoNote"
	hud.add_child(todo_note)
	todo_note.setup(run)
	todo_note.finished.connect(SaveSystem.save_now)
	var tip := TipNote.new()
	tip.name = "TipNote"
	hud.add_child(tip)
	tip.setup(run)


## L'inizio della partita (§2.2): si comincia nel retrobottega davanti alla Bacheca, e il
## Foglietto si stacca e vola in mano. Il giocatore non si ferma: niente blocca.
func _start_first_day() -> void:
	var first := run.first_day_here()
	var player := _find_player()
	if first == null or first.note_taken or player == null:
		return
	var board := your_shop.pin_board
	# Ricaricando la mattina il giocatore resta dov'era: il Foglietto lo raggiunge lì.
	if not run.has_player_spot:
		var spot := board.front_spot()
		player.global_position = Vector3(spot.x, player.global_position.y, spot.z)
		player.velocity = Vector3.ZERO
		player.face(board.global_position)
	board.take_note(player.get_viewport().get_camera_3d(), todo_note.take)


## Prima di salvare: dove sei e dove guardi.
func _remember_player() -> void:
	var player := _find_player()
	if player != null:
		run.remember_player(player.global_position, player.rotation.y)


func _physics_process(_delta: float) -> void:
	_sync_cross_streets()
	_sync_lots()
	_sync_fair()
	_update_clerks()


func _process(_delta: float) -> void:
	# Prima dei negozi: finita la domenica il tendone non ha più dati da leggere.
	_sync_fair()
	_watch_day()
	_sync_sale_sign()
	_announce_collected()
	_announce_departures()
	_announce_achievements()
	_update_place()
	# Una scena che prende i comandi (banco, album, scontrino, cacciata) rimette via il tablet.
	var player := _find_player()
	if tablet.visible and (player == null or player.locked):
		tablet.close()
	# Letto dal gancio, torna lì appena ti allontani: di giorno non si porta in giro.
	var hook := your_shop.wall_tablet
	if hook.reading and not run.is_evening() and not hook.in_reach(player.global_position):
		tablet.close()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("tablet") and not tablet.visible:
		get_viewport().set_input_as_handled()
		open_tablet()


## Tira fuori il tablet, se il giocatore non è preso da un'altra scena: sulla scheda `tab`
## (-1 per quella di prima); `at_counter` se lo si apre al bancone della Ferramenta, `from_wall`
## se lo si prende dal gancio. Di giorno sta appeso: da ogni altro posto si dice solo dov'è.
func open_tablet(tab := -1, at_counter := false, from_wall := false) -> bool:
	var player := _find_player()
	if player == null or player.locked or confirm.visible or receipt.visible \
			or change_sheet.visible or finale.is_playing():
		return false
	if not run.is_evening() and not from_wall:
		set_notice.say(tr("TABLET_ON_THE_WALL"))
		return false
	your_shop.wall_tablet.reading = from_wall
	tablet.open(run, tab, at_counter)
	return true


## Quello che i Raccoglitori hanno messo nell'album (§7.4) si annuncia come se l'avessi messo a
## mano: ogni carta e ogni set completato, con l'avviso a schermo anche mentre rubi.
func _announce_collected() -> void:
	if run == null:
		return
	var news := run.take_collector_news()
	for card: Card in news.cards:
		EventBus.card_put_in_album.emit(card.card_set.id, card.index)
	for set_id: String in news.sets:
		EventBus.set_completed.emit(set_id)


## Le partenze della Centralina (§5.3) si annunciano come quelle a mano; la partenza buffa la
## fa vedere il garage, che si accorge da solo del veicolo che non c'è più.
func _announce_departures() -> void:
	if run == null:
		return
	for departure: Array in run.take_departures():
		if departure[1] > 0:
			EventBus.vehicle_sold.emit(departure[1])


## I traguardi appena sbloccati (§2.4), ovunque tu sia.
func _announce_achievements() -> void:
	if run == null:
		return
	for id in run.achievements.take_news():
		EventBus.achievement_unlocked.emit(id)


## Il ciclo della giornata visto dalla città (§2, §3.2): rientrando nel tuo negozio dopo la
## chiusura comincia la sera; ogni cambio di fase si annuncia sull'EventBus, cambia la luce
## e, se la sera ti trova fuori, ti riporta a casa.
func _watch_day() -> void:
	if run == null:
		return
	var player := _find_player()
	if run.phase == Run.Phase.CLOSING and player != null and your_shop.contains(player.global_position):
		run.arrive_home()
	if run.phase != _seen_phase or run.day != _seen_day:
		# Guardata di giorno, la Lavagnetta lascia il posto alla sera.
		your_shop.achievements_board.close()
		var first := _seen_phase == -1
		var was := _seen_phase
		_seen_phase = run.phase
		_seen_day = run.day
		_seen_bell = run.bell_rung
		_apply_light()
		if first:
			# Un'asta o un finale lasciati a metà si ritrovano al rientro (§5.4, §2.1).
			if run.phase == Run.Phase.EVENING:
				_open_evening()
			return
		match run.phase:
			Run.Phase.DAY:
				EventBus.day_started.emit(run.day)
				for street in run.cross_street_days.size():
					if run.cross_street_days[street] == run.day:
						EventBus.cross_street_opened.emit(street)
			Run.Phase.CLOSING:
				EventBus.shops_closed.emit()
			Run.Phase.EVENING:
				EventBus.evening_started.emit(run.packs_lost_today)
				if was != Run.Phase.EVENING and player != null \
						and not your_shop.contains(player.global_position):
					_bring_home(player)
				else:
					_open_evening()
	elif run.bell_rung and not _seen_bell:
		_seen_bell = true
		_ring_bell()
		EventBus.closing_bell.emit()


## Di sera vale il preset della strada di sera (lampioni accesi, negozi spenti); di giorno
## quello col sole. `CityLighting` ci arriva piano, senza scatti.
func _apply_light() -> void:
	lighting.evening = run.phase == Run.Phase.EVENING


## Dove sei decide la luce e i rumori di fondo: strada, un negozio o il tuo negozio.
func _update_place() -> void:
	if lighting == null:
		return
	var player := _find_player()
	if player == null:
		return
	var at := player.global_position
	var shop := shop_with_player()
	if your_shop.contains(at):
		lighting.place = CityLighting.Place.YOUR_SHOP
	elif shop != null or hardware.contains(at) or casino().contains(at):
		lighting.place = CityLighting.Place.SHOP
	else:
		lighting.place = CityLighting.Place.STREET
	ambience.listen(PlaceAmbience.sounds_for(theme.id, lighting.place != CityLighting.Place.STREET,
			shop.data.level if shop != null and run.shops_open() else 0, not run.is_evening()))
	Audio.music.listen(PlaceMusic.sounds_for(theme.id, _music_place(shop), run.is_evening(), your_shop.workbench.is_seated()))


## Per la musica conta anche la villa: durante il finale, e quando ci sali a piedi dopo averla comprata.
## La Galleria e la piazza della Fiera passano anche loro a est del cancello, ma più in là della collina.
func _music_place(shop: Shop) -> PlaceMusic.Place:
	# La città si guarda intorno già mentre si costruisce, prima che ci sia il finale.
	if (finale != null and finale.stage != VillaFinale.Stage.IDLE) \
			or (run.owns_villa() and _player.global_position.x > GATE_X and absf(_player.global_position.z) < BACK_Z):
		return PlaceMusic.Place.VILLA
	if shop != null:
		return PlaceMusic.Place.SHOP
	if lighting.place == CityLighting.Place.YOUR_SHOP:
		return PlaceMusic.Place.YOUR_SHOP
	return PlaceMusic.Place.STREET if lighting.place == CityLighting.Place.STREET else PlaceMusic.Place.INDOORS


## Uscendo dalla città la sua musica si spegne piano; il menu mette la sua.
func _exit_tree() -> void:
	Audio.music.listen({})


## Girato il Cartello (§2): prima di aprire si chiede conferma.
func _ask_to_open() -> void:
	var player := _find_player()
	if confirm.visible or receipt.visible or your_shop.auction_stage.is_playing() or player == null:
		return
	player.lock()
	_asking = Asking.OPEN_SHOP
	confirm.ask("OPEN_SHOP_CONFIRM")


## "Parti a vendere" (§5.2): prima la conferma con riepilogo e valore stimato.
func _ask_to_depart(index := 0) -> void:
	var player := _find_player()
	if confirm.visible or receipt.visible or player == null or not run.can_depart(index):
		return
	player.lock()
	_asking = Asking.DEPART
	_departing = index
	confirm.ask(your_shop.garage.confirm_text(index), "DEPART_YES", "CONFIRM_NO")


func _on_confirm_answered(yes: bool) -> void:
	var player := _find_player()
	if player != null:
		player.unlock()
	if not yes:
		return
	match _asking:
		Asking.OPEN_SHOP:
			_end_evening()
		Asking.DEPART:
			var earned := run.depart_vehicle(_departing)
			if earned > 0:
				EventBus.vehicle_sold.emit(earned)
		Asking.VILLA:
			_buy_villa()


## La sera ti ha trovato fuori (§3.2): lo schermo si fa nero e sei di nuovo nel tuo negozio.
func _bring_home(player: Player) -> void:
	player.lock()
	var tween := create_tween()
	tween.tween_property(_fade, "color:a", 1.0, 0.4)
	tween.tween_callback(func() -> void:
		_put_home(player))
	tween.tween_interval(0.3)
	tween.tween_callback(_open_evening)
	tween.tween_property(_fade, "color:a", 0.0, 0.5)
	tween.tween_callback(func() -> void:
		if not your_shop.auction_stage.is_playing():
			player.unlock())
	# Il salvataggio di inizio sera ti trovava ancora in strada: ora sei a casa.
	tween.tween_callback(SaveSystem.save_now)


func _put_home(player: Player) -> void:
	var spot := your_shop.home_spot()
	player.global_position = spot
	player.velocity = Vector3.ZERO
	player.face(spot + Vector3(0, Player.STAND_EYES, -1.0))


## La sera si apre con l'asta illegale, se stasera c'è (§5.4); se no sei subito libero di muoverti.
func _open_evening() -> void:
	if run.finale_pending:
		_resume_finale()
		return
	if run.auction == null:
		return
	# La sera può trovarti seduto al banco (le carte sono già nel vassoio) o con un foglio aperto:
	# ci si alza, si chiude e si guarda.
	your_shop.workbench.stand_up()
	your_shop.floor_shop.panel.close()
	hub_panel.close()
	sorter_panel.close()
	confirm.answer(false)
	var player := _find_player()
	if player != null:
		player.lock()
	your_shop.play_auction()


## Gli incappucciati hanno pagato: i soldi in cassa, si salva e la sera è tua.
func _on_auction_finished() -> void:
	var paid := run.close_auction()
	if paid > 0:
		EventBus.auction_sold.emit(paid)
	SaveSystem.save_now()
	var player := _find_player()
	if player != null:
		player.unlock()


## La sera è finita: prima della giornata dopo si legge lo scontrino del resoconto (§5.5), con gli
## incassi di stasera, e il giocatore resta fermo finché non lo strappa. Fino ad allora è ancora
## sera. Senza un resoconto da leggere la giornata comincia subito.
func _end_evening() -> void:
	if receipt.visible:
		return
	if run.report == null:
		_start_next_day()
		return
	var player := _find_player()
	if player != null:
		player.lock()
	run.update_report()
	receipt.show_report(run.report)


## Lo scontrino è strappato: comincia la giornata dopo, che si salva da sola (§12.5). Se si
## continua dopo il finale ci si sveglia nel proprio negozio, dal nero.
func _start_next_day() -> void:
	if run.finale_pending:
		run.continue_in_city()
		_fade.color.a = 1.0
		create_tween().tween_property(_fade, "color:a", 0.0, 0.8)
	else:
		run.open_shop()
	var player := _find_player()
	if player != null:
		player.unlock()
	_watch_day()


func _build_ambience() -> void:
	ambience = PlaceAmbience.new()
	ambience.name = "Ambience"
	add_child(ambience)


func _ring_bell() -> void:
	Audio.play(_bell)


# --- l'obiettivo finale (§2.1) ------------------------------------------------------------

## L'agente vende: prima la conferma col prezzo.
func _ask_to_buy_villa() -> void:
	var player := _find_player()
	if confirm.visible or player == null or player.locked or not run.can_buy_villa():
		return
	tablet.close()
	player.lock()
	_asking = Asking.VILLA
	confirm.ask(tr("VILLA_CONFIRM") % MoneyText.text(run.villa_price()), "VILLA_YES")


## Comprata: si salva subito, così chi esce durante la festa ritrova il Rogito (§12.5).
func _buy_villa() -> void:
	if not run.buy_villa():
		return
	EventBus.villa_bought.emit(run.day)
	SaveSystem.save_now()
	finale.play(_find_player())


## Uscito prima di scegliere: niente festa, si ritrovano il Rogito e i due post-it (§12.5).
func _resume_finale() -> void:
	var player := _find_player()
	if player == null:
		return
	finale.show_end(player)
	deed_sheet.show_deed(run.deeds.back(), DeedSheet.Mode.CHOICE)


func _on_finale_finished() -> void:
	deed_sheet.show_deed(run.deeds.back(),
			DeedSheet.Mode.CHOICE if run.credits_seen else DeedSheet.Mode.FIRST)


## I titoli di coda: da soli solo la prima volta, poi col tasto sul Rogito.
func _roll_credits() -> void:
	run.credits_seen = true
	SaveSystem.save_now()
	deed_sheet.close()
	finale.look_from_above(true)
	credits.show_polaroids(your_shop.pin_board.visible_photos(), your_shop.pin_board.studio)
	credits.roll()


func _on_credits_finished() -> void:
	finale.look_from_above(false)
	deed_sheet.show_deed(run.deeds.back(), DeedSheet.Mode.CHOICE, true)


## "Continua in questa città": nel tuo negozio si legge lo scontrino dell'ultima giornata, poi ti
## svegli la mattina dopo, un giorno normale.
func _continue_in_city() -> void:
	if not run.finale_pending:
		return
	deed_sheet.close()
	finale.clear()
	_put_home(_find_player())
	_end_evening()


## "Cambia città": i quattro fogli. Dal Rogito, che intanto si mette via, o dall'agente di sera.
func _open_change() -> void:
	var player := _find_player()
	if player == null or change_sheet.visible or (player.locked and not deed_sheet.visible):
		return
	if not run.can_change_city():
		return
	tablet.close()
	player.lock()
	deed_sheet.close()
	change_sheet.open(run)


## Chiusi i fogli senza partire: sei dov'eri (§9.8).
func _on_change_closed() -> void:
	if run.finale_pending:
		deed_sheet.show_deed(run.deeds.back(), DeedSheet.Mode.CHOICE, true)
	else:
		_find_player().unlock()


## "Parti": da qui non si torna. La posizione del giocatore non riguarda più la partita.
func _leave_city(change: CityChange) -> void:
	var next := run.next_city(change)
	if next == null:
		_on_change_closed()
		return
	SaveSystem.about_to_save.disconnect(_remember_player)
	city_left.emit(next)


## Un Rogito della Mensola dei trofei, da rileggere.
func _read_deed(deed: Deed) -> void:
	var player := _find_player()
	if player == null or player.locked or deed_sheet.visible:
		return
	tablet.close()
	player.lock()
	deed_sheet.show_deed(deed, DeedSheet.Mode.READ, true)


## L'insegna sulla villa: IN VENDITA finché non la compri, poi VENDUTO (§2.1).
func _sync_sale_sign() -> void:
	var key := "VILLA_SOLD" if run.owns_villa() else "VILLA_FOR_SALE"
	if _sale_words.text != key:
		_sale_words.text = key


func _build_finale() -> void:
	finale = VillaFinale.new()
	finale.name = "Finale"
	add_child(finale)
	finale.setup(run, gate, get_node("Scenery/Hill"))
	finale.finished.connect(_on_finale_finished)
	gate.buy_asked.connect(_ask_to_buy_villa)
	gate.change_asked.connect(_open_change)
	var hud := CanvasLayer.new()
	hud.name = "FinaleHud"
	hud.layer = 13
	add_child(hud)
	deed_sheet = DeedSheet.new()
	deed_sheet.name = "Deed"
	hud.add_child(deed_sheet)
	deed_sheet.credits_asked.connect(_roll_credits)
	deed_sheet.continue_chosen.connect(_continue_in_city)
	deed_sheet.change_city_asked.connect(_open_change)
	deed_sheet.closed.connect(func() -> void: _find_player().unlock())
	credits = CreditsRoll.new()
	credits.name = "Credits"
	hud.add_child(credits)
	credits.finished.connect(_on_credits_finished)
	change_sheet = CityChangeSheet.new()
	change_sheet.name = "CityChange"
	hud.add_child(change_sheet)
	change_sheet.closed.connect(_on_change_closed)
	change_sheet.left.connect(_leave_city)
	your_shop.trophy_shelf.read_asked.connect(_read_deed)


## La conferma del Cartello, il nero del rientro a casa e la campanella dei negozi.
func _build_day_cycle() -> void:
	# La luce viene dai preset (guida di stile §6) e cambia con l'ora e il posto.
	lighting = CityLighting.new()
	lighting.name = "Lighting"
	add_child(lighting)
	lighting.street_day = theme.day
	lighting.street_evening = theme.evening
	lighting.evening = run.phase == Run.Phase.EVENING
	_update_place()
	lighting.setup($Environment as WorldEnvironment, $Sun as DirectionalLight3D)
	var hud := CanvasLayer.new()
	hud.name = "DayHud"
	hud.layer = 10
	add_child(hud)
	_fade = ColorRect.new()
	_fade.name = "Fade"
	_fade.color = Color(0, 0, 0, 0)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hud.add_child(_fade)
	receipt = DayReceipt.new()
	receipt.name = "Receipt"
	hud.add_child(receipt)
	receipt.torn.connect(_start_next_day)
	set_notice = SetCompletedNotice.new()
	set_notice.name = "SetNotice"
	hud.add_child(set_notice)
	achievement_notice = AchievementNotice.new()
	achievement_notice.name = "AchievementNotice"
	hud.add_child(achievement_notice)
	confirm = ConfirmNote.new()
	confirm.name = "Confirm"
	hud.add_child(confirm)
	confirm.answered.connect(_on_confirm_answered)
	_bell = Audio.flat(self, "Bell", &"closing_bell")


## Il tablet sulla destra: mentre è aperto si cammina col mouse libero per cliccare (§9.0).
func _build_tablet() -> void:
	var hud := CanvasLayer.new()
	hud.name = "TabletHud"
	hud.layer = 12
	add_child(hud)
	tablet = Tablet.new()
	tablet.name = "Tablet"
	hud.add_child(tablet)
	tablet.opened.connect(_on_tablet_shown.bind(true))
	tablet.closed.connect(_on_tablet_shown.bind(false))
	tablet.closed.connect(func() -> void: your_shop.wall_tablet.reading = false)
	your_shop.wall_tablet.used.connect(func() -> void: open_tablet(-1, false, true))
	tablet.bought.connect(func(id: String, level: int) -> void:
		EventBus.upgrade_bought.emit(id, level)
		SaveSystem.save_now())
	tablet.expanded.connect(func(level: int) -> void:
		EventBus.backroom_expanded.emit(level)
		SaveSystem.save_now())
	tablet.shop_leveled.connect(func(shop: int, level: int) -> void:
		_sync_lots()
		EventBus.shop_leveled.emit(shop, level)
		SaveSystem.save_now())
	tablet.parts_changed.connect(SaveSystem.save_now)
	# Un pezzo preso dalla scheda I miei pezzi finisce in mano (§6.1).
	tablet.part_picked.connect(func(id: String) -> void: your_shop.builder.hold(id))
	tablet.is_building = func() -> bool: return your_shop.builder.building
	tablet.can_build_here = func() -> bool: return your_shop.builder.can_build_here()
	tablet.build_mode_asked.connect(func(on: bool) -> void: your_shop.builder.set_building(on))
	whole_shelf = WholeShelfPanel.new()
	whole_shelf.name = "WholeShelf"
	hud.add_child(whole_shelf)
	whole_shelf.closed.connect(func() -> void:
		var player := _find_player()
		if player != null:
			player.unlock())
	whole_shelf.bought.connect(func(shop: int, counts: Array[int]) -> void:
		var count := 0
		for c in counts:
			count += c
		EventBus.whole_shelf_bought.emit(shop, count)
		SaveSystem.save_now())
	sorter_panel = SorterPanel.new()
	sorter_panel.name = "SorterPanel"
	hud.add_child(sorter_panel)
	sorter_panel.closed.connect(func() -> void:
		var player := _find_player()
		if player != null:
			player.unlock()
		SaveSystem.save_now())
	your_shop.builder.sorter_asked.connect(open_sorter)
	hub_panel = HubPanel.new()
	hub_panel.name = "HubPanel"
	hud.add_child(hub_panel)
	hub_panel.closed.connect(func() -> void:
		var player := _find_player()
		if player != null:
			player.unlock()
		SaveSystem.save_now())
	hub_panel.departed.connect(func(income: int) -> void: EventBus.vehicle_sold.emit(income))
	your_shop.builder.hub_asked.connect(open_hub)


## Apre il pannello delle regole della Centralina di spedizione (§5.3): il giocatore si ferma
## finché non lo chiude, la logistica intanto continua. False se non si può.
func open_hub() -> bool:
	var player := _find_player()
	if player == null or player.locked or hub_panel.visible or not run.has_shipping_hub():
		return false
	tablet.close()
	player.lock()
	hub_panel.open(run)
	return true


## Apre il pannello delle regole dello Smistatore programmabile sulla cella `cell` (§6.4): il
## giocatore si ferma finché non lo chiude, la logistica intanto continua. False se non si può.
func open_sorter(cell: Vector2i) -> bool:
	var player := _find_player()
	var piece := run.programmable_sorter(cell)
	if player == null or player.locked or sorter_panel.visible or piece == null:
		return false
	tablet.close()
	player.lock()
	sorter_panel.open(run, piece)
	return true


## Apre al bancone del negozio `shop` la schermata di Tutto lo scaffale (§3.5): il giocatore
## si ferma finché non la chiude. False se non si può adesso.
func open_whole_shelf(shop: int) -> bool:
	var player := _find_player()
	if player == null or player.locked or whole_shelf.visible or not run.can_whole_shelf(shop):
		return false
	tablet.close()
	player.lock()
	whole_shelf.open(run, shop)
	return true


func _on_tablet_shown(shown: bool) -> void:
	var player := _find_player()
	if player != null:
		player.cursor_free = shown
	if not shown:
		# Di sera chiuderlo ha messo al loro posto le novità: che restino viste.
		SaveSystem.save_now()
	if DisplayServer.get_name() == "headless":
		return
	if shown:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif player != null and not player.locked:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


## Il centro della facciata del lotto `lot` sul marciapiede: da 1 a 8 sulla strada principale, poi 6 per
## traversa.
static func lot_front(lot: int) -> Vector3:
	if lot > lot_count():
		return CrossStreet.lot_front(lot_street(lot), _cross_lot(lot))
	var at := LOT_ORDER[lot - 1]
	return Vector3(LOT_COLUMNS[at.x], 0, at.y * STREET_HALF)


## Verso dove si entra nel lotto `lot`, dalla sua via.
static func lot_inward(lot: int) -> Vector3:
	if lot > lot_count():
		return CrossStreet.lot_inward(_cross_lot(lot))
	return Vector3(0, 0, LOT_ORDER[lot - 1].y)


## Il tratto di facciata che il lotto `lot` riempie di negozio e palazzine, in metri dal suo centro
## lungo la +X del lotto (`lot_basis`): arriva a quello dei vicini, agli imbocchi delle traverse e, in
## fondo alla Galleria, alle palazzine della piazza.
static func lot_span(lot: int) -> Vector2:
	var front := lot_front(lot)
	var along := lot_basis(lot).x
	var center := 0.0
	var ends := Vector2.ZERO
	if lot > lot_count():
		center = absf(front.z)
		ends = CrossStreet.lot_ends(lot_street(lot), _cross_lot(lot))
		along *= signf(front.z)
	else:
		center = front.x
		var column := LOT_ORDER[lot - 1].x
		ends = Vector2(center - LOT_REACH, center + LOT_REACH)
		# Tra la seconda e la terza fila c'è posto per la Via delle fumetterie: sull'altro lato si riempie.
		if column > 0:
			ends.x = (LOT_COLUMNS[column - 1] + center) / 2.0
		if column < LOT_COLUMNS.size() - 1:
			ends.y = (center + LOT_COLUMNS[column + 1]) / 2.0
		for street in CrossStreet.X.size():
			if CrossStreet.SIDE[street] == signf(front.z):
				var mouth := CrossStreet.X[street]
				if mouth > center:
					ends.y = minf(ends.y, mouth - CROSS_STREET_WIDTH / 2.0)
				else:
					ends.x = maxf(ends.x, mouth + CROSS_STREET_WIDTH / 2.0)
	ends -= Vector2.ONE * center
	return ends if along.x + along.z > 0.0 else Vector2(-ends.y, -ends.x)


## Com'è girato il lotto `lot`: +Z verso la via, +X lungo la facciata.
static func lot_basis(lot: int) -> Basis:
	return facing(lot_inward(lot))


## Quanto è alto da fuori un negozio di livello `level`.
static func shop_top(level: int) -> float:
	return MEGASTORE_TOP if level >= MEGASTORE_LEVEL else SHOP_TOP


## In quale traversa sta il lotto `lot` (`Run.CrossStreets`); -1 sulla strada principale.
static func lot_street(lot: int) -> int:
	@warning_ignore("integer_division")
	return -1 if lot <= lot_count() else (lot - lot_count() - 1) / CrossStreet.LOTS


## Il posto del lotto `lot` nella sua traversa, da 0.
static func _cross_lot(lot: int) -> int:
	return (lot - lot_count() - 1) % CrossStreet.LOTS


## Quanti lotti ha la città, traverse comprese.
static func all_lots() -> int:
	return lot_count() + CrossStreet.LOTS * Run.CrossStreets.size()


## In quale traversa sta `point`; -1 se è nel resto della città.
static func street_at(point: Vector3) -> int:
	for street in Run.CrossStreets.size():
		if CrossStreet.contains(street, point):
			return street
	return -1


## Se `point` è nella piazzetta all'inizio della strada.
static func on_west_square(point: Vector3) -> bool:
	return WEST_SQUARE.has_point(Vector2(point.x, point.z))


## Dove va un negozio grande `size` (facciata × profondità) nel lotto `lot`: al centro del
## lotto, con la facciata (il suo +Z) sul marciapiede e verso la strada.
static func lot_transform(lot: int, size: Vector2) -> Transform3D:
	var inward := lot_inward(lot)
	return Transform3D(facing(inward), lot_front(lot) + inward * (size.y / 2.0 + Shop.WALL_THICKNESS))


## Girato con le spalle (-Z) verso `inward`: la facciata guarda la via.
static func facing(inward: Vector3) -> Basis:
	return Basis(Vector3.UP, atan2(-inward.x, -inward.z))


## Quanti lotti ha la strada principale.
static func lot_count() -> int:
	return LOT_ORDER.size()


## Dove sta il cancello della villa, a terra in mezzo alla strada.
static func gate_position() -> Vector3:
	return Vector3(GATE_X, 0, 0)


## Il negozio dove ti trovi, o null se sei in strada.
func shop_with_player() -> Shop:
	var player := _find_player()
	if player == null:
		return null
	for shop in all_shops():
		if shop.contains(player.global_position):
			return shop
	return null


## I negozi della città, la Fiera compresa quando c'è.
func all_shops() -> Array[Shop]:
	var out := shops.duplicate()
	if fair != null:
		out.append(fair)
	return out


## Il casinò nascosto in fondo alla Via delle fumetterie (§3.11).
func casino() -> Casino:
	return cross_streets[Run.CrossStreets.COMICS].casino


## Se `point` è per strada: fuori dai negozi, dalla Ferramenta, dal casinò e dal tuo negozio.
func is_on_street(point: Vector3) -> bool:
	return not your_shop.contains(point) and not hardware.contains(point) and not casino().contains(point) \
			and not all_shops().any(func(shop: Shop) -> bool: return shop.contains(point))


## Commessi, controllori e telecamere accesi nel negozio dove sei e in quelli accanto, fermi al loro posto negli altri.
func _update_clerks() -> void:
	var player := _find_player()
	if player == null:
		return
	var at := player.global_position
	var street := street_at(at)
	for i in shops.size():
		var front := lot_front(i + 1)
		var away := absf(at.z - front.z) if street >= 0 else absf(at.x - front.x)
		_set_clerks(shops[i], (lot_street(i + 1) == street and away <= ACTIVE_SPAN) or shops[i].contains(at))
	if fair != null:
		_set_clerks(fair, street == Run.CrossStreets.GALLERY
				and CrossStreet.depth(street, at) >= CrossStreet.FAIR_FRONT_Z - ACTIVE_SPAN)


func _set_clerks(shop: Shop, active: bool) -> void:
	if active != shop.clerks_active():
		shop.set_clerks_active(active)


func _find_player() -> Player:
	if _player == null or not is_instance_valid(_player):
		_player = get_tree().get_first_node_in_group(Player.GROUP) as Player
	return _player


func _build_lots() -> void:
	_lots = Node3D.new()
	_lots.name = "Lots"
	add_child(_lots)
	if run.shops.size() > all_lots():
		push_warning("La città ha %d lotti, il Run ha %d negozi" % [all_lots(), run.shops.size()])
	for lot in range(1, all_lots() + 1):
		if lot - 1 < run.shops.size():
			_build_shop(lot - 1)
		else:
			_build_houses(lot)
	_sync_fair()


## Il negozio `i` del Run, al lotto i + 1: la scena `shop.tscn` grande quanto il suo livello.
## Se c'era già (era più piccolo) lo sostituisce.
func _build_shop(i: int) -> void:
	var shop: Shop = SHOP_SCENE.instantiate()
	shop.name = "Shop%d" % i
	if i < shops.size():
		var old := shops[i]
		remove_child(old)
		old.queue_free()
		shops[i] = shop
	else:
		shops.append(shop)
	add_child(shop)
	shop.transform = lot_transform(i + 1, run.shops[i].data.size)
	shop.setup(run, i)
	shop.whole_shelf_asked.connect(open_whole_shelf)
	var street := lot_street(i + 1)
	if street >= 0:
		var front: ShopFront = CrossStreet.FRONTS[street].instantiate()
		front.name = "Front"
		shop.add_child(front)
		front.setup(shop, _cross_lot(i + 1))
	else:
		var at := LOT_ORDER[i]
		var front: StreetFront = (load(shop.data.front_scene) as PackedScene).instantiate()
		front.name = "Front"
		shop.add_child(front)
		front.setup(shop, at.x, at.y < 0)
	Palazzine.spare_lamps(shop)
	_build_houses(i + 1)
	_show_lots()


## Le palazzine del lotto `lot`, al posto di quelle di prima: tutto il lotto se è senza negozio, se no
## quello che il negozio lascia libero ai lati, sempre meno salendo di livello, e i piani sopra.
func _build_houses(lot: int) -> void:
	if houses.has(lot):
		_lots.remove_child(houses[lot])
		(houses[lot] as Node).queue_free()
	var span := lot_span(lot)
	var fill := Palazzine.new(theme, lot)
	fill.name = "Houses%d" % lot
	fill.transform = Transform3D(lot_basis(lot), lot_front(lot))
	# Nella Galleria tutte alte uguali, senza gronde: ci si appoggia il tetto di vetro.
	var gallery := lot_street(lot) == Run.CrossStreets.GALLERY
	fill.balconies = not gallery
	if lot <= shops.size():
		var data := shops[lot - 1].data
		var storeys := 1 if data.level >= MEGASTORE_LEVEL else 2 if gallery else 1 + lot % 3
		fill.around_shop(span.x, span.y, data.size.x + 2.0 * Shop.WALL_THICKNESS, shop_top(data.level),
				storeys, gallery)
	else:
		fill.row(span.x, span.y, Vector2i(3, 3) if gallery else Vector2i(2, 3), gallery)
	houses[lot] = fill
	_lots.add_child(fill.finish())


## Le palazzine che non cambiano mai: attorno al tuo negozio e alla Ferramenta, in fondo a ovest e
## accanto al cancello.
func _build_street_houses() -> void:
	var parent := Node3D.new()
	parent.name = "StreetHouses"
	add_child(parent)
	var first_lot := LOT_COLUMNS[0] - LOT_REACH
	var last_lot := LOT_COLUMNS[-1] + LOT_REACH
	var north := _house_row(parent, "North", Vector3(0, 0, -STREET_HALF), Vector3.FORWARD)
	var store := HARDWARE_SIZE.x / 2.0
	# I due angoli con la piazzetta sono alti come il velo di facciate che li gira.
	var corner := WEST_X + Palazzine.SKIN_DEPTH
	north.row(corner, -store, Vector2i(3, 3), true)
	north.above(-store, store, HARDWARE_TOP)
	north.row(store, first_lot)
	north.row(last_lot, GATE_X, Vector2i(2, 2), false, GATE_HOUSES_DEPTH)
	north.finish()
	# Il lato sud guarda dall'altra parte: qui +X è l'ovest.
	var south := _house_row(parent, "South", Vector3(0, 0, STREET_HALF), Vector3.BACK)
	var home := YOUR_SHOP_OUTER / 2.0
	south.row(-GATE_X, -CrossStreet.X[Run.CrossStreets.GALLERY] - CROSS_STREET_WIDTH / 2.0, Vector2i(2, 2), false,
			GATE_HOUSES_DEPTH)
	south.row(-first_lot, -home)
	south.above(-home, home, YOUR_SHOP_TOP)
	south.row(home, -corner, Vector2i(3, 3), true)
	south.finish()
	_build_west_square_houses(parent)


## Le case attorno alla piazzetta: chiudono la città a ovest (§3.1).
func _build_west_square_houses(parent: Node3D) -> void:
	var middle := WEST_SQUARE.get_center()
	var half := WEST_SQUARE.size / 2.0
	var west := _house_row(parent, "West", Vector3(WEST_SQUARE.position.x, 0, middle.y), Vector3.LEFT)
	west.row(-half.y, half.y)
	west.finish()
	var north := _house_row(parent, "SquareNorth", Vector3(middle.x, 0, WEST_SQUARE.position.y), Vector3.FORWARD)
	north.row(-half.x, half.x)
	north.finish()
	var south := _house_row(parent, "SquareSouth", Vector3(middle.x, 0, WEST_SQUARE.end.y), Vector3.BACK)
	south.row(-half.x, half.x, Vector2i(2, 3), true, WEST_SQUARE_SOUTH_DEPTH)
	south.finish()
	# Le spalle della strada: il fianco delle case d'angolo.
	var shoulder := (half.y - STREET_HALF) / 2.0
	for side: float in [-1.0, 1.0]:
		_house_row(parent, "SquareNorthEast" if side < 0.0 else "SquareSouthEast",
				Vector3(WEST_X, 0, side * (STREET_HALF + shoulder)), Vector3.RIGHT).cover(-shoulder, shoulder).finish()


func _house_row(parent: Node3D, row_name: String, at: Vector3, inward: Vector3) -> Palazzine:
	var out := Palazzine.new(theme, row_name.hash())
	out.name = row_name
	out.transform = Transform3D(facing(inward), at)
	parent.add_child(out)
	return out


## La domenica mattina il tendone è in piazza, il lunedì mattina non c'è più (§7.1). Senza
## tendone la piazza è chiusa da una transenna, col manifesto della prossima Fiera.
func _sync_fair() -> void:
	if (run.fair != null) == (fair != null):
		return
	if fair != null:
		remove_child(fair)
		fair.queue_free()
		fair = null
	else:
		fair = SHOP_SCENE.instantiate()
		fair.name = "Fair"
		add_child(fair)
		fair.transform = CrossStreet.fair_transform(run.fair.data.size)
		fair.setup(run, Run.FAIR)
		fair.whole_shelf_asked.connect(open_whole_shelf)
		var front: Node3D = FAIR_FRONT_SCENE.instantiate()
		front.name = "Front"
		front.position.z = run.fair.data.size.y / 2.0 + Shop.WALL_THICKNESS
		fair.add_child(front)
		var crowd := FairCrowd.new()
		crowd.name = "Crowd"
		fair.add_child(crowd)
		crowd.setup(fair)
		_show_lots()
	cross_streets[Run.CrossStreets.GALLERY].close_square(fair == null)
	if minimap != null:
		minimap.setup(self)


func _build_cross_streets() -> void:
	for which: Run.CrossStreets in Run.CrossStreets.values():
		var street := CrossStreet.new()
		street.name = "CrossStreet%d" % which
		add_child(street)
		street.setup(run, which, theme)
		cross_streets.append(street)


## La mattina dopo l'espansione la traversa si apre da sola (§3.1); passandoci la prima volta si
## spezza il nastro, e lo si dice sull'EventBus.
func _sync_cross_streets() -> void:
	var player := _find_player()
	for street in cross_streets:
		if street.sync() and minimap != null:
			minimap.setup(self)
		if player != null and street.pass_through(player.global_position):
			EventBus.cross_street_visited.emit(street.which, run.cross_street_days[street.which] == run.day)
	_show_lots()


## Le traverse si disegnano solo da dove si possono vedere: dal resto della città le coprono gli edifici.
func _show_lots() -> void:
	var player := _find_player()
	for street in cross_streets:
		var seen := player != null and street.is_seen_from(player.global_position)
		street.see(seen)
		var first := lot_count() + street.which * CrossStreet.LOTS + 1
		for lot in range(first, first + CrossStreet.LOTS):
			if lot <= shops.size():
				shops[lot - 1].visible = seen
			if houses.has(lot):
				(houses[lot] as Node3D).visible = seen
		if fair != null and street.which == Run.CrossStreets.GALLERY:
			fair.visible = seen


## Rimette in pari i lotti col Run: i negozi nuovi al posto delle palazzine del loro lotto, quelli
## saliti di livello rifatti più grandi, con le palazzine ai lati più strette (succede di sera, a negozi chiusi e senza nessuno dentro).
func _sync_lots() -> void:
	if run == null or _lots == null:
		return
	var changed := false
	for i in mini(run.shops.size(), all_lots()):
		if i >= shops.size() or shops[i].data != run.shops[i].data:
			_build_shop(i)
			changed = true
	# La minimappa ridisegna i lotti.
	if changed and minimap != null:
		minimap.setup(self)


## Il fondale fisso del tema della città (`city_scenery.tscn` nella prima, nelle coordinate della città): terreno e strada, la
## Ferramenta Industriale di fronte al tuo negozio (§6.3, per ora chiusa e al buio), gli edifici
## e la siepe che chiudono la città senza muri invisibili, il cancello e la collinetta alta 8 m con la villa
## in vendita (§2.1), che si vede sopra i tetti già dalla tua porta.
func _build_scenery() -> void:
	var scenery: Node3D = (load(theme.scenery) as PackedScene).instantiate()
	scenery.name = "Scenery"
	if run.city > 1:
		# La pianta è la stessa: al posto di cancello e villa vanno quelli del tema (§3.1).
		_swap(scenery.get_node("Edges/Gate"), theme.gate)
		_swap(scenery.get_node("Hill"), theme.goal)
	add_child(scenery)
	Casino.dig(scenery.get_node("Hill"))
	villa = scenery.get_node("Hill/Villa")
	_sale_words = scenery.get_node("Hill/SaleSign/Words")
	gate = VillaGate.new()
	gate.name = "VillaGate"
	add_child(gate)
	gate.setup(run, scenery.get_node("Edges/Gate"))
	hardware = HardwareStore.new()
	hardware.name = "Hardware"
	add_child(hardware)
	hardware.setup(run, scenery.get_node("HardwareStore"))
	Palazzine.spare_lamps(hardware)
	Palazzine.spare_lamps(scenery.get_node("HardwareStore"))
	# Al bancone della Ferramenta il tablet si apre sulla sua scheda, coi prezzi da bancone.
	hardware.counter_used.connect(func() -> void: open_tablet(Tablet.Tab.HARDWARE, true))


## Mette la scena `path` al posto del nodo `old`, con lo stesso nome.
static func _swap(old: Node3D, path: String) -> void:
	var fresh: Node3D = (load(path) as PackedScene).instantiate()
	var parent := old.get_parent()
	fresh.name = old.name
	fresh.transform = old.transform
	parent.remove_child(old)
	old.free()
	parent.add_child(fresh)


## La Statua comprata con la Notorietà (§9.8), già della sua altezza.
func _build_statue() -> void:
	statue = CityStatue.new()
	statue.name = "Statue"
	add_child(statue)
	statue.setup(run.prestige, your_shop.statue_spot(), get_node("Scenery/StatueSidewalk"),
			get_node("Scenery/StatueMonument"))
	# Il monumento prende il posto del piedistallo vuoto della piazzetta.
	if statue.place == Prestige.StatuePlace.MONUMENT:
		get_node("Scenery/WestSquare/Waiting").free()


## Gli edifici a ovest e dietro il tuo negozio si spostano quanto serve al retrobottega (§6.1):
## dal Grande magazzino in poi la stanza va oltre il bordo di partenza della città.
func _make_room_for_backroom() -> void:
	var reach := your_shop.backroom_reach()
	# Il tuo negozio guarda la strada: la sua destra è l'ovest, il suo fondo il sud.
	var corner := your_shop.to_global(Vector3(reach.x, 0, -reach.y))
	var edges := get_node("Scenery/Edges")
	var west := edges.get_node("HomeWest") as Node3D
	var south := edges.get_node("HomeSouth") as Node3D
	west.position.x = minf(WEST_X, corner.x - HOME_WEST_GAP) - _half_size(west).x
	south.position.z = maxf(BACK_Z, corner.z + HOME_SOUTH_GAP) + _half_size(south).z


static func _half_size(building: Node3D) -> Vector3:
	return ((building.get_node("Mesh") as MeshInstance3D).mesh as BoxMesh).size / 2.0


## Il tuo negozio (§3.1, `YourShop`): il locale con la porta sulla strada, sempre aperta, e dietro il
## retrobottega, collegato da un passaggio; dentro lo Scivolo e il Cartello. Arredi e magazzino arrivano
## coi loro ticket. Sta sul lato sud con la porta su `YOUR_DOOR`, girato verso la strada.
func _build_your_shop() -> void:
	var home := YourShop.new()
	home.name = "YourShop"
	home.transform = Transform3D(Basis(Vector3.UP, PI), YOUR_DOOR)
	add_child(home)
	home.setup(run)
	home.open_requested.connect(_ask_to_open)
	home.depart_requested.connect(_ask_to_depart)
	home.auction_stage.finished.connect(_on_auction_finished)
	your_shop = home
	home.backroom_changed.connect(_make_room_for_backroom)
	_make_room_for_backroom()
	Palazzine.spare_lamps(home)


## Corriere e droni, per strada con te.
func _build_couriers() -> void:
	couriers = StreetCouriers.new()
	couriers.name = "Couriers"
	add_child(couriers)
	couriers.setup(self)


## I passanti sui marciapiedi della strada principale.
func _build_passersby() -> void:
	passersby = Passersby.new()
	passersby.name = "Passersby"
	add_child(passersby)
	passersby.setup(self)


## La minimappa disegnata a mano, in alto a destra nell'HUD.
func _build_minimap() -> void:
	var hud := CanvasLayer.new()
	hud.name = "MapHud"
	add_child(hud)
	minimap = Minimap.new()
	minimap.name = "Minimap"
	hud.add_child(minimap)
	minimap.setup(self)
	minimap.anchor_left = 1.0
	minimap.anchor_right = 1.0
	minimap.offset_left = -Minimap.CARD.x - 24.0
	minimap.offset_right = -24.0
	minimap.offset_top = 24.0
	minimap.offset_bottom = 24.0 + Minimap.CARD.y
