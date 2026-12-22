class_name Box
extends RefCounted
## Un box sigillato (SPEC §3.6): 12 bustine dello stesso set più una carta promo garantita. Come
## per le bustine il contenuto è deciso quando compare nella vetrinetta: viene tutto dal suo
## `box_seed`, quindi si salvano solo set, seed e segno "comprata". Resta un box, in mano, nel
## Deposito e sul veicolo, finché qualcuno non lo apre (`Run.open_box`).

const PACKS := 12
## Un box costa come 10 bustine (§7.1): 40 € al livello 1, 100 € al 2, 240 € al 3…
const PRICE_IN_PACKS := 10

var card_set: CardSetData
var box_seed := 0
## Pagato al bancone (§3.5): il segno "comprata" passa alle bustine e alla promo che ne escono.
var paid := false


func _init(p_set: CardSetData = null, p_seed := 0) -> void:
	card_set = p_set
	box_seed = p_seed


## Le 12 bustine che contiene, sempre le stesse.
func packs() -> Array[Pack]:
	var out: Array[Pack] = []
	for i in PACKS:
		var pack := Pack.new(card_set, hash([box_seed, i]))
		pack.paid = paid
		out.append(pack)
	return out


## La carta promo garantita: una Non comune del set, sempre olografica.
func promo() -> Card:
	var rarity := CardSetData.Rarity.UNCOMMON
	var card := Card.new(card_set, card_set.first_index(rarity) \
			+ posmod(hash([box_seed, "promo"]), card_set.rarity_count(rarity)))
	card.holo = true
	card.paid = paid
	return card


## Il prezzo pieno in negozio di un box di bustine da `pack_price` centesimi (§7.1).
static func price_for(pack_price: int) -> int:
	return pack_price * PRICE_IN_PACKS


func to_dict() -> Dictionary:
	return {"set": card_set.id, "seed": str(box_seed), "paid": paid}


## Il box di `to_dict`, riletto dal salvataggio.
static func from_reader(data: SaveReader) -> Box:
	var found := CardSets.find(data.text("set"))
	if found == null:
		data.fail()
		found = CardSets.base_set()
	var box := Box.new(found, data.big_integer("seed"))
	box.paid = data.boolean("paid")
	return box
