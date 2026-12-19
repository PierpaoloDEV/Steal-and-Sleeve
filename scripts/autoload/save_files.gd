class_name SaveFiles
extends RefCounted
## I file delle 3 partite (SPEC §12.5): `save_1.json` … `save_3.json` nella cartella data, più
## per ognuna le copie nascoste delle ultime 3 mattine, usate solo se il file buono è rovinato.
## Ogni file ha un numero di versione; si scrive prima su un file temporaneo e poi lo si mette
## al posto di quello buono, così un crash a metà scrittura non lo rovina.

## La versione del formato. Quando il formato cambia sale di uno, e `_upgrade` porta i file
## vecchi a quella nuova.
const VERSION := 4
const SLOT_COUNT := 3
const MORNING_COPIES := 3

var _dir := "user://"


func _init(dir := "user://") -> void:
	_dir = dir if dir.ends_with("/") else dir + "/"
	DirAccess.make_dir_recursive_absolute(_dir)


## Il file buono della partita `slot` (da 1 a `SLOT_COUNT`).
func path(slot: int) -> String:
	return "%ssave_%d.json" % [_dir, slot]


## La copia della mattina `copy` (1 la più recente) della partita `slot`.
func morning_path(slot: int, copy: int) -> String:
	return "%ssave_%d_morning_%d.json" % [_dir, slot, copy]


## Salva il Run nella partita `slot`. Con `morning` (girato il cartello) ne tiene anche una
## copia tra quelle delle ultime mattine. False se non si è riusciti a scrivere.
func write(slot: int, run: Run, morning := false) -> bool:
	var text := JSON.stringify({
		"version": VERSION,
		"saved_at": int(Time.get_unix_time_from_system()),
		"run": run.to_dict(),
	}, "\t")
	if not _replace(path(slot), text):
		return false
	if morning:
		DirAccess.remove_absolute(morning_path(slot, MORNING_COPIES))
		for copy in range(MORNING_COPIES - 1, 0, -1):
			if FileAccess.file_exists(morning_path(slot, copy)):
				DirAccess.rename_absolute(morning_path(slot, copy), morning_path(slot, copy + 1))
		_replace(morning_path(slot, 1), text)
	return true


## Se la partita `slot` ha qualcosa salvato (anche solo le copie delle mattine).
func exists(slot: int) -> bool:
	if FileAccess.file_exists(path(slot)):
		return true
	for copy in range(1, MORNING_COPIES + 1):
		if FileAccess.file_exists(morning_path(slot, copy)):
			return true
	return false


## Rilegge la partita `slot`: `{"run": Run, "recovered": bool}`. Se il file buono è rovinato
## (o manca) prende la copia della mattina più recente che si legge, e `recovered` è vero.
## Vuoto se non c'è niente da caricare.
func read(slot: int) -> Dictionary:
	var run := parse(_text(path(slot)))
	if run != null:
		return {"run": run, "recovered": false}
	for copy in range(1, MORNING_COPIES + 1):
		run = parse(_text(morning_path(slot, copy)))
		if run != null:
			return {"run": run, "recovered": true}
	return {}


## Quando è stata salvata l'ultima volta la partita `slot` (secondi Unix); 0 se non si sa.
## Il menu la usa per "Continua", che riprende la partita giocata per ultima.
func saved_at(slot: int) -> int:
	var json := JSON.new()
	if json.parse(_text(path(slot))) != OK or not json.data is Dictionary:
		return 0
	var when: Variant = json.data.get("saved_at")
	return int(when) if when is float or when is int else 0


## Cancella la partita `slot` con tutte le sue copie.
func erase(slot: int) -> void:
	DirAccess.remove_absolute(path(slot))
	for copy in range(1, MORNING_COPIES + 1):
		DirAccess.remove_absolute(morning_path(slot, copy))


## Il Run scritto in `text`, o null se il testo non è un salvataggio valido.
static func parse(text: String) -> Run:
	if text.is_empty():
		return null
	# `JSON.parse` e non `parse_string`: un file rovinato è previsto, non va nel log come errore.
	var json := JSON.new()
	if json.parse(text) != OK:
		return null
	var doc: Variant = json.data
	if not doc is Dictionary:
		return null
	var version: Variant = doc.get("version")
	if not (version is float or version is int) or version < 1 or version > VERSION \
			or version != floorf(version):
		return null
	return Run.from_dict(_upgrade(doc, int(version)).get("run"))


## Porta un salvataggio della versione `from` a quella attuale.
## - 1 → 2: il Run ha la città in cui sei; i salvataggi di prima erano tutti nella prima.
## - 2 → 3: le bustine hanno set e seed, i negozi il seed della scorta e il Run il mercato
##   (§7). Le bustine di prima diventano del set base, ognuna con un seed diverso.
## - 3 → 4: il Run ha i record, lo speso al bancone e le cacciate del giorno e lo scontrino
##   della sera (§5.5). I record partono da zero; uno scontrino di prima non c'era.
static func _upgrade(doc: Dictionary, from: int) -> Dictionary:
	if not doc.get("run") is Dictionary:
		return doc
	var run: Dictionary = doc.run
	if from < 2:
		run["city"] = 1
	if from < 3:
		var packs: Array = []
		for key in ["pockets", "deposit"]:
			if run.get(key) is Array:
				packs.append_array(run[key])
		packs.append(run.get("held"))
		for i in packs.size():
			if packs[i] is Dictionary:
				packs[i]["set"] = CardSets.BASE_ID
				packs[i]["seed"] = str(i)
		if run.get("shops") is Array:
			for i in run.shops.size():
				if run.shops[i] is Dictionary:
					run.shops[i]["stock_seed"] = str(i)
		run["market"] = {"sold_today": {}}
	if from < 4:
		run["spent_at_counter_today"] = 0
		run["ejected_today"] = []
		run["best_packs_home"] = 0
		run["best_day_total"] = 0
		run["report"] = null
	return doc


## Scrive `text` in un file temporaneo e poi lo mette al posto di `target`.
static func _replace(target: String, text: String) -> bool:
	var temp := target + ".tmp"
	var file := FileAccess.open(temp, FileAccess.WRITE)
	if file == null:
		return false
	var written := file.store_string(text)
	file.close()
	if not written:
		return false
	return DirAccess.rename_absolute(temp, target) == OK


static func _text(file_path: String) -> String:
	if not FileAccess.file_exists(file_path):
		return ""
	return FileAccess.get_file_as_string(file_path)
