class_name CardArtCache
extends RefCounted
## La memoria delle immagini delle carte di `CardArt` (SPEC §12.4), senza nodi né disegno:
## quali carte grandi tenere (al massimo 64, butta quella usata meno di recente), in quale
## strato della pila delle piccole sta ogni carta, e cosa preparare per prima.
## Le chiavi sono quelle di `Card.art_key()`: copie e olografiche usano la stessa immagine.

## Carte grandi in memoria (512×716, ~2 MB l'una con le mipmap: ~128 MB).
const BIG_LIMIT := 64
## Strati della pila delle piccole (128×178, ~120 KB l'uno: ~160 MB). Bastano per tutte le
## 1.320 carte di una città; oltre, uno strato si riusa per la carta vista meno di recente.
const SMALL_LIMIT := 1320
## I primi strati sono le facce semplificate, una per rarità e stile (§12.4): lo strato di
## rarità `r` e stile `s` è `s * 6 + r` (`placeholder_layer`).
const PLACEHOLDER_LAYERS := 36


## Lo strato della faccia semplificata di una carta di rarità `rarity` e stile `style`.
static func placeholder_layer(rarity: CardSetData.Rarity, style: CardSetData.Style) -> int:
	return style * CardSetData.Rarity.size() + rarity

## Chiave → texture grande.
var _big := {}
## Chiave → la carta di ogni texture grande.
var _big_cards := {}
## Chiavi delle grandi, dalla usata meno di recente.
var _big_order: Array[String] = []
## Chiave → strato della pila delle piccole.
var _small := {}
var _small_order: Array[String] = []
var _next_layer := PLACEHOLDER_LAYERS
## Le carte da preparare, chiave → `Job`, nell'ordine in cui vanno fatte.
var _jobs := {}


## La texture grande della carta con chiave `key`, o null se non è pronta.
func big(key: String) -> Texture2D:
	if not _big.has(key):
		return null
	_touch(_big_order, key)
	return _big[key]


## Lo strato della carta piccola con chiave `key`, o -1 se non è pronta.
func small_layer(key: String) -> int:
	if not _small.has(key):
		return -1
	_touch(_small_order, key)
	return _small[key]


## Chiede di preparare `card`: anche grande se `big`. `urgent` la mette davanti a tutte (le
## 5 carte della bustina in mano). Non fa niente se è già pronta.
func request(card: Card, big: bool, urgent := false) -> void:
	var key := card.art_key()
	var need_big := big and not _big.has(key)
	var need_small := not _small.has(key)
	if not need_big and not need_small:
		return
	var job: Job = _jobs.get(key)
	if job == null:
		job = Job.new()
		job.card = card
		job.key = key
	job.big = job.big or need_big
	if urgent or need_big:
		# le grandi si vedono da vicino: passano davanti alle piccole
		_put_first(job)
	else:
		_jobs[key] = job


## Quante carte aspettano di essere preparate.
func pending() -> int:
	return _jobs.size()


## Rimette in coda le grandi già pronte: è cambiata la lingua e il titolo è scritto sulla
## carta. Intanto si vede quella di prima. Sulle piccole il titolo non si legge: restano.
func redo_big() -> void:
	for key: String in _big_order:
		redo(key)


## Rimette davanti a tutte la grande `key`: chiamata dalla meno alla più recente, per prima
## si rifà quella che si sta guardando.
func redo(key: String) -> void:
	var job: Job = _jobs.get(key, Job.new())
	job.card = _big_cards[key]
	job.key = key
	job.big = true
	_put_first(job)


## La prossima carta da preparare, tolta dalla coda; null se non c'è niente da fare.
func next_job() -> Job:
	for key: String in _jobs:
		var job: Job = _jobs[key]
		_jobs.erase(key)
		return job
	return null


## Tiene la texture grande della carta `key`. Se sono più di `BIG_LIMIT` butta quella usata
## meno di recente e ne restituisce la chiave ("" se nessuna).
func store_big(key: String, texture: Texture2D, card: Card = null) -> String:
	_big[key] = texture
	_big_cards[key] = card
	_touch(_big_order, key)
	if _big_order.size() <= BIG_LIMIT:
		return ""
	var oldest: String = _big_order.pop_front()
	_big.erase(oldest)
	_big_cards.erase(oldest)
	return oldest


## Lo strato in cui scrivere la piccola della carta `key`: il suo se c'è già, uno nuovo,
## oppure, se la pila è piena, quello della carta vista meno di recente.
func take_layer(key: String) -> int:
	if _small.has(key):
		_touch(_small_order, key)
		return _small[key]
	var layer := _next_layer
	if _next_layer < PLACEHOLDER_LAYERS + SMALL_LIMIT:
		_next_layer += 1
	else:
		var oldest: String = _small_order.pop_front()
		layer = _small[oldest]
		_small.erase(oldest)
	_small[key] = layer
	_small_order.append(key)
	return layer


## Quanti strati servono alla pila delle piccole, facce semplificate comprese.
func layers_used() -> int:
	return _next_layer


func _put_first(job: Job) -> void:
	_jobs.erase(job.key)
	var rest := _jobs.duplicate()
	_jobs.clear()
	_jobs[job.key] = job
	_jobs.merge(rest)


static func _touch(order: Array[String], key: String) -> void:
	order.erase(key)
	order.append(key)


## Una carta da preparare.
class Job:
	extends RefCounted
	var card: Card
	var key := ""
	## Serve anche grande.
	var big := false
