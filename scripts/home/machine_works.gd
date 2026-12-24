class_name MachineWorks
extends RefCounted
## Che cosa sta facendo un macchinario in questo tick (SPEC §6.7), detto a chi lo disegna: se ha merce, a
## che punto è del lavoro e da che lato la manda. Legge la disposizione e non cambia niente.

## La disposizione che guarda.
var layout: BackroomLayout
## I nastri che portano a ogni macchinario, rifatti quando cambia la disposizione.
var _feeders := {}
var _version := -1


func _init(p_layout: BackroomLayout) -> void:
	layout = p_layout


## Se `piece` ha qualcosa da fare: ha merce dentro, o gliene sta arrivando. Chi la prende e la fa sparire
## subito (Raccoglitore, Nastro al veicolo, Alimentatore) si muove mentre arriva.
func is_busy(piece: BackroomLayout.Piece) -> bool:
	if not piece.goods.is_empty():
		return true
	if _version != layout.version:
		_find_feeders()
	for belt: BackroomLayout.Piece in _feeders.get(piece, []):
		if not belt.goods.is_empty() and belt.goods[0].progress >= BackroomSim.SPACING:
			return true
	return false


## Quanto ha lavorato `piece` sulla sua bustina o sulla sua carta, da 0 a 1; -1 se non lavora su niente.
static func progress(piece: BackroomLayout.Piece) -> float:
	if piece.goods.is_empty():
		return -1.0
	match piece.id:
		BackroomSim.ARM_ID, BackroomSim.LINE_ID:
			if piece.goods.back().is_pack():
				return float(piece.work) / BackroomSim.FINE_WORK_PER_PACK
		BackroomSim.DUPLICATOR_ID:
			if piece.goods.size() == 1 and not BackroomSim.copied(piece.goods[0]):
				return float(piece.work) / BackroomSim.WORK_PER_PACK
	return -1.0


## Il lato da cui `piece` manda la merce, come in `MachineView.SIDES`: quello che ha dentro o, se è vuoto e
## va a turno, la prossima. Per l'unione è il lato da cui ha preso. -1 se non si sa ancora.
func side(piece: BackroomLayout.Piece) -> int:
	match piece.id:
		BackroomSim.MERGER_ID:
			return piece.next_output if piece.next_output > 0 else 2
		BackroomSim.SPLITTER_ID:
			return _in_turn(piece, layout.handoffs_of(piece))
		BackroomSim.PROGRAMMABLE_SORTER_ID:
			if piece.goods.is_empty() or piece.goods[0].tray < 0:
				return -1
			return SorterRules.EXIT_SIDES[piece.goods[0].tray]
		BackroomSim.RARITY_SORTER_ID:
			if piece.goods.is_empty():
				return -1
			var aside := BackroomSim.sorts_aside(piece, piece.goods[0])
			return _in_turn(piece, layout.handoffs_of(piece).filter(func(pair: Array) -> bool:
				return (BackroomLayout.side_of(piece, pair[0], pair[1]) != 0) == aside))
	return -1


## Il lato della prossima delle uscite `outputs` che ha qualcuno attaccato, a turno come fa la simulazione.
func _in_turn(piece: BackroomLayout.Piece, outputs: Array) -> int:
	for i in outputs.size():
		var pair: Array = outputs[(piece.next_output + i) % outputs.size()]
		if layout.piece_at(pair[1]) != null:
			return BackroomLayout.side_of(piece, pair[0], pair[1])
	return -1


func _find_feeders() -> void:
	_version = layout.version
	_feeders.clear()
	for belt in layout.pieces:
		if not belt.data().belt:
			continue
		var fed := layout.piece_at(belt.origin + belt.facing())
		if fed != null and not fed.data().belt:
			(_feeders.get_or_add(fed, []) as Array).append(belt)
