class_name CarriedBox
extends RefCounted
## Un box che hai con te (SPEC §3.6), in mano, nel Carrello o nel Borsone: da quale negozio e da
## quale posto della vetrinetta viene, perché se non è pagato e ti prendono torna lì.

var box: Box
var shop := -1
var spot := -1


func _init(p_box: Box = null, p_shop := -1, p_spot := -1) -> void:
	box = p_box
	shop = p_shop
	spot = p_spot


func to_dict() -> Dictionary:
	return {"box": box.to_dict(), "shop": shop, "spot": spot}


static func from_reader(saved: SaveReader) -> CarriedBox:
	return CarriedBox.new(Box.from_reader(saved.child(saved.optional("box"))),
			saved.integer("shop"), saved.integer("spot"))
