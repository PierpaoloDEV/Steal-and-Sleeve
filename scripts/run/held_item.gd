class_name HeldItem
extends RefCounted
## Una bustina in mano da comprare (SPEC §3.5 A): da quale negozio e da quale posto viene, dove
## si paga e dove torna se la rimetti giù.

var pack: Pack
var shop := -1
var spot := -1


func to_dict() -> Dictionary:
	return {"pack": pack.to_dict(), "shop": shop, "spot": spot}


static func from_reader(saved: SaveReader) -> HeldItem:
	var item := HeldItem.new()
	item.pack = Pack.from_reader(saved.child(saved.optional("pack")))
	item.shop = saved.integer("shop")
	item.spot = saved.integer("spot")
	return item
