extends SceneTree
## Il simulatore di bilanciamento (SPEC §8.1): gioca la prima città giorno per giorno sul `Run` vero,
## senza scene e alla massima velocità, e stampa quando arrivano le tappe. Da rilanciare dopo aver
## cambiato una leva in `data/`.
##
##     godot --headless --path . -s res://tools/balance_sim/balance_sim.gd -- [chi] [opzioni]
##
## - **chi:** `tipico` (se non si dice niente), `bravo`, `scarso`, `completo`, `corsa`, `compra` o `tutti`; fuori
##   da `tutti`, `roulette` è il tipico che ogni sera punta sul rosso le sue carte più care, `azzardo` su un numero.
## - **`partite=3`:** quante partite, ognuna con la sua fortuna; partono insieme, una per processo.
## - **`giorni=130`:** a che giorno smettere se la villa non arriva.
## - **`svelto`:** quando non c'è più niente da comprare i giorni che mancano alla villa si contano
##   all'incasso medio di una settimana, invece di giocarli.
## - **`tabella`:** una riga ogni 4 giornate della prima partita; **`diario`:** tutte, con cosa ha comprato.
##   "Aperte*" è quante bustine potrebbe aprire in un giorno.

## Caricato quando serve, non prima: gli autoload devono esserci già.
const PLAYER := "res://tools/balance_sim/sim_player.gd"

## Per ogni nome: il profilo, lo stile e se compra invece di rubare.
const WHO := {
	"tipico": ["tipico", "tipico", false],
	"bravo": ["bravo", "tipico", false],
	"scarso": ["scarso", "tipico", false],
	"completo": ["tipico", "completo", false],
	"corsa": ["tipico", "corsa", false],
	"compra": ["tipico", "tipico", true],
}
## Chi va al casinò (§3.11), e su cosa punta: gioca come il tipico.
const GAMBLERS := {"roulette": "RED", "azzardo": "17"}
## Le tappe stampate, nell'ordine.
const MILESTONES: Array[String] = ["retrobottega 2", "compra", "negozio 2", "unpacker", "retrobottega 3", "vacuum",
		"negozio 3", "retrobottega 4", "automazione", "grenade", "duplicatore", "negozio 4", "retrobottega 5",
		"braccio", "negozio 5", "retrobottega 6", "linea", "fair", "negozio 6", "villa"]


func _initialize() -> void:
	var who: Array[String] = []
	var games := 3
	var last_day := 0
	var table := false
	var diary := false
	var short := false
	var out_path := ""
	for word in OS.get_cmdline_user_args():
		if WHO.has(word) or GAMBLERS.has(word):
			who.append(word)
		elif word == "tutti":
			who.assign(WHO.keys())
		elif word.begins_with("partite="):
			games = maxi(1, word.get_slice("=", 1).to_int())
		elif word.begins_with("giorni="):
			last_day = word.get_slice("=", 1).to_int()
		elif word == "tabella":
			table = true
		elif word == "diario":
			diary = true
		elif word == "svelto":
			short = true
		elif word.begins_with("una="):
			# Un processo figlio: gioca una partita sola e scrive com'è andata.
			out_path = word.get_slice("=", 1)
		else:
			printerr("Non capisco \"%s\"" % word)
			quit(1)
			return
	if who.is_empty():
		who = ["tipico"]
	if not out_path.is_empty():
		_play_one(who[0], games, last_day, short, out_path)
	else:
		_play_all(who, games, last_day, short, table, diary)
	quit()


## Gioca la partita col seed `game_seed` e la scrive in `path`.
func _play_one(who: String, game_seed: int, last_day: int, short: bool, path: String) -> void:
	var setup: Array = WHO.get(who, WHO.tipico)
	var player: RefCounted = load(PLAYER).new(game_seed, setup[0], setup[1], setup[2])
	player.roulette_bet = GAMBLERS.get(who, "")
	var started := Time.get_ticks_msec()
	player.play(last_day if last_day > 0 else (300 if setup[2] else 130), short)
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify({"milestones": player.milestones, "days": player.days, "spent": player.spent,
			"seconds": (Time.get_ticks_msec() - started) / 1000.0}))
	file.close()


## Lancia tutte le partite, qualcuna alla volta, poi stampa le tappe a metà classifica di ogni giocatore.
func _play_all(who: Array[String], games: int, last_day: int, short: bool, table: bool,
		diary: bool) -> void:
	var dir := OS.get_cache_dir().path_join("steal_and_sleeve_sim_%d" % OS.get_process_id())
	DirAccess.make_dir_recursive_absolute(dir)
	var waiting: Array[Array] = []
	for game in range(1, games + 1):
		for name in who:
			waiting.append([name, game, dir.path_join("%s_%d.json" % [name, game])])
	var results := waiting.duplicate()
	var running: Array[int] = []
	@warning_ignore("integer_division")
	var most := maxi(1, OS.get_processor_count() * 3 / 4)
	while not waiting.is_empty() or not running.is_empty():
		running = running.filter(func(pid: int) -> bool: return OS.is_process_running(pid))
		while not waiting.is_empty() and running.size() < most:
			var job: Array = waiting.pop_front()
			var args := ["--headless", "--path", ProjectSettings.globalize_path("res://"), "-s",
					"res://tools/balance_sim/balance_sim.gd", "--", job[0], "partite=%d" % job[1], "una=" + job[2]]
			if last_day > 0:
				args.append("giorni=%d" % last_day)
			if short:
				args.append("svelto")
			running.append(OS.create_process(OS.get_executable_path(), args))
		OS.delay_msec(200)
	for name in who:
		var played: Array[Dictionary] = []
		for job in results:
			if job[0] == name:
				var text := FileAccess.get_file_as_string(job[2])
				if text.is_empty():
					printerr("La partita %d di \"%s\" non è finita" % [job[1], name])
				else:
					played.append(JSON.parse_string(text))
				DirAccess.remove_absolute(job[2])
		if not played.is_empty():
			_print_player(name, played, table, diary)
	DirAccess.remove_absolute(dir)


func _print_player(name: String, played: Array[Dictionary], table: bool, diary: bool) -> void:
	print("\n== %s, %d partite (%.0f s la più lunga)" % [name, played.size(),
			played.map(func(p: Dictionary) -> float: return p.seconds).max()])
	for what in MILESTONES:
		var reached: Array = played.filter(func(p: Dictionary) -> bool: return p.milestones.has(what)) \
				.map(func(p: Dictionary) -> Array: return [int(p.milestones[what].day), p.milestones[what].hours])
		if reached.is_empty():
			continue
		reached.sort()
		var middle: Array = reached[reached.size() / 2]
		print("%-16s giorno %3d  %5.1f ore   (giorni %d–%d%s)" % [what, middle[0], middle[1], reached[0][0],
				reached[-1][0], "" if reached.size() == played.size() else ", in %d partite" % reached.size()])
	if diary:
		print("millisecondi: ", played[0].spent)
	if table:
		_print_table(played[0].days, 4)
	if diary:
		_print_table(played[0].days, 1)


func _print_table(days: Array, step: int) -> void:
	print(" giorno retro minuti  scorta  prese  aperte*  deposito      incasso        cassa")
	for i in days.size():
		if i % step == 0 or i == days.size() - 1:
			var d: Dictionary = days[i]
			print("%6d %5d %6.1f %7d %6d %8d %9d %12.0f %12.0f  %s" % [d.day, d.backroom, d.minutes, d.stock, d.taken, d.opens,
					d.deposit, d.income / 100.0, d.money / 100.0, d.bought if step == 1 else ""])
