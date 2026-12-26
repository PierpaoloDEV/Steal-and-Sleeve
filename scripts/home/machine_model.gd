class_name MachineModel
extends Node3D
## Il modello di un macchinario del retrobottega (SPEC §12.6): la radice di una scena di
## `scenes/home/visual/machines/`. L'origine è a terra al centro dell'ingombro e il davanti, da dove esce la
## merce, è -Z. Il codice ci trova:
## - `Goods` (`Marker3D`): dove si vede la merce che il macchinario ha dentro;
## - `Worker` (`Marker3D`): dove sta lo sbustatore, solo nella scrivania;
## - `Basket` (`Marker3D`): il fondo del cestino delle carte pronte, solo nella scrivania;
## - i `MachineMotion`, che muovono le parti mobili.
## Quello che mostra lo decide la simulazione (`follow`): da qui non si decide niente.

## Per il braccio meccanico: i nodi da accendere a ogni tier (Mk1, Mk2, Mk3), separati da spazi.
@export var tiers := PackedStringArray()
## Per lo smistatore per rarità: le stelle della soglia, accese quante ne ha la rarità.
@export var stars: Array[NodePath] = []

## Quanto salgono i suoi scivoli dal nastro alla fessura, in metri per metro: la merce ci scende sopra.
@export var chute_slope := 0.66

var _motions: Array[MachineMotion] = []
var _clock := -1.0
var _tick := -1
## Il lavoro all'ultimo tick e a quello prima, da 0 a 1: in mezzo si interpola.
var _work_from := 0.0
var _work_to := 0.0
var _tier := -1


## A riposo finché nessuno lo segue, e il braccio è un Mk1: è così nelle Polaroid e nell'anteprima.
func _ready() -> void:
	if _tier < 0:
		show_tier(0)
	for motion in _all_motions():
		motion.advance(0.0, false, -1.0, -1)


## Mostra il macchinario com'è al tick `tick` della simulazione, più `fraction` del prossimo: `busy` se ha
## merce, `work` quanto ha lavorato (0–1, o -1 se non lavora su niente), `side` da che lato la manda.
func follow(tick: int, fraction: float, busy: bool, work: float, side: int) -> void:
	if tick != _tick:
		# Se nel frattempo non si guardava, si riparte da adesso.
		_work_from = _work_to if tick == _tick + 1 else work
		_work_to = work
		# Finita una bustina il lavoro riparte da capo: la parte finisce il giro e ricomincia.
		if _work_from > _work_to and _work_to >= 0.0:
			_work_from -= 1.0
		elif _work_from < 0.0:
			_work_from = _work_to
		_tick = tick
	var clock := (tick + fraction) * TickClock.TICK_SECONDS
	var delta := clampf(clock - _clock, 0.0, TickClock.TICK_SECONDS * 3.0) if _clock >= 0.0 else 0.0
	_clock = clock
	var done := work if work < 0.0 else fposmod(lerpf(_work_from, _work_to, fraction), 1.0)
	for motion in _all_motions():
		motion.advance(delta, busy, done, side)


## Il braccio meccanico al tier `tier` (0 = Mk1): accende i suoi bracci e lo scrive sulla targhetta.
func show_tier(tier: int) -> void:
	if tiers.is_empty() or tier == _tier:
		return
	_tier = tier
	var shown := tiers[clampi(tier, 0, tiers.size() - 1)].split(" ")
	for names in tiers:
		for part in names.split(" "):
			(get_node(part) as Node3D).visible = part in shown
	for label: Label3D in find_children("Tier*", "Label3D", false):
		label.text = tr("MACHINE_TIER") % (tier + 1)


## Lo smistatore per rarità con la soglia `rarity`: tante stelle accese quante sulle sue carte (§10.2).
func show_threshold(rarity: int) -> void:
	for i in stars.size():
		(get_node(stars[i]) as Node3D).visible = i <= rarity


func _all_motions() -> Array[MachineMotion]:
	if _motions.is_empty():
		_motions.assign(get_children().filter(func(node: Node) -> bool: return node is MachineMotion))
	return _motions
