class_name Pack
extends RefCounted
## Una bustina chiusa, in tasca o nel Deposito. Le sue carte arriveranno con la
## generazione delle carte (SPEC §7, §12.4).

## Pagata al bancone (SPEC §3.5): il segno invisibile "comprata", che passerà alle sue carte
## e servirà a contare l'incasso da merce comprata (traguardo "Ho cambiato vita", §2.4).
var paid := false


func to_dict() -> Dictionary:
	return {"paid": paid}


## La bustina di `to_dict`, riletta dal salvataggio.
static func from_reader(data: SaveReader) -> Pack:
	var pack := Pack.new()
	pack.paid = data.boolean("paid")
	return pack
