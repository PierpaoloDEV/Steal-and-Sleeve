class_name DayReport
extends RefCounted
## Il resoconto di una giornata (SPEC §5.5), fatto dal Run quando comincia la sera e tenuto
## finché lo scontrino non viene strappato: se esci prima, lo ritrovi al rientro.
## Sa quali righe stampare e in che ordine (`lines`); come si stampano lo decide lo scontrino.
## L'incasso del veicolo è quello dall'ultimo resoconto: si vende di sera, quindi entra nello
## scontrino della sera dopo; quello dei clienti e dell'asta illegale è della giornata appena
## finita. I gruppi che dipendono da sistemi non ancora fatti (Bustine d'oro, tendenze) restano vuoti finché nessuno li riempie, e i gruppi vuoti non si stampano.

## Che riga è: titoletto del gruppo, riga normale, riga doppia sopra il totale, TOTALE,
## riquadro a stelle degli eventi speciali, saluto in fondo.
enum Kind { HEAD, ROW, RULE, TOTAL, STAR, FOOTER }
## Come si legge il numero di una riga: un conteggio ("143"), soldi ("34,20 €"), soldi spesi
## ("-8 €"), una percentuale con la freccia ("▲ +28%"); TEXT è una scritta già pronta in
## `value_text`, come il nome del negozio.
enum Value { COUNT, MONEY, SPENT, TREND, TEXT }

## Nessun record battuto su questa riga.
const NO_RECORD := -1

## Il numero della giornata finita.
var day := 1
## BOTTINO: bustine buttate nello Scivolo oggi, e box.
var packs_home := 0
var boxes_home := 0
## Bustine portate nel Deposito dalla Banda (§3.8 C), a parte dalle tue.
var gang_packs := 0
## INCASSI, in centesimi: veicolo, clienti, asta illegale (§5.4); speso al bancone (§3.5).
var vehicle_income := 0
var customers_income := 0
var auction_income := 0
var spent_at_counter := 0
## NOTIZIE: i nomi dei negozi da cui sei stato cacciato oggi, nell'ordine delle cacciate.
var ejected_from: Array[String] = []
## Quanti ladri della Banda sono stati beccati oggi, tornati a mani vuote.
var thieves_caught := 0
## Eventi speciali dopo l'ultimo resoconto: la carta migliore di ogni Bustina d'oro
## ({"card": nome, "rarity": chiave di traduzione}) e i set completati nell'album, come id
## ("CON"), così il nome si legge nella lingua di quando lo scontrino si stampa.
var gold_packs: Array[Dictionary] = []
var sets_completed: Array[String] = []
## IN TENDENZA: le carte che cambiano di più per domani ({"card": nome, "percent": +28}).
var trends: Array[Dictionary] = []
## Il record di prima, se oggi è stato battuto; `NO_RECORD` se no.
var packs_record_before := NO_RECORD
var total_record_before := NO_RECORD


## Il TOTALE della giornata, in centesimi: gli incassi meno quello che hai speso al bancone.
func total() -> int:
	return vehicle_income + customers_income + auction_income - spent_at_counter


## Le righe dello scontrino, nell'ordine di stampa (§5.5). Ogni riga è un dizionario con
## `kind` (Kind), `text` (chiave di traduzione), `arg` (il nome della carta in tendenza),
## `value` e `value_kind` (Value), `value_text` (per TEXT), `detail` (seconda riga dei riquadri a stelle: `[nome,
## chiave della rarità]` per la Bustina d'oro, `[nome del set, ""]`) e `record_before`.
func lines() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	out.append(_head("REPORT_LOOT"))
	out.append(_row("REPORT_PACKS_HOME", packs_home, Value.COUNT, packs_record_before))
	if boxes_home > 0:
		out.append(_row("REPORT_BOXES", boxes_home, Value.COUNT))
	if gang_packs > 0:
		out.append(_row("REPORT_GANG_PACKS", gang_packs, Value.COUNT))
	out.append(_head("REPORT_INCOME"))
	if vehicle_income > 0:
		out.append(_row("REPORT_VEHICLE", vehicle_income, Value.MONEY))
	if customers_income > 0:
		out.append(_row("REPORT_CUSTOMERS", customers_income, Value.MONEY))
	if auction_income > 0:
		out.append(_row("REPORT_AUCTION", auction_income, Value.MONEY))
	if spent_at_counter > 0:
		out.append(_row("REPORT_SPENT_AT_COUNTER", spent_at_counter, Value.SPENT))
	out.append({"kind": Kind.RULE})
	var line := _row("REPORT_TOTAL", total(), Value.MONEY, total_record_before)
	line.kind = Kind.TOTAL
	out.append(line)
	if not ejected_from.is_empty() or thieves_caught > 0:
		out.append(_head("REPORT_NEWS"))
	for shop in ejected_from:
		var line_shop := _row("REPORT_EJECTED_FROM", 0, Value.TEXT)
		line_shop.value_text = shop
		out.append(line_shop)
	if thieves_caught > 0:
		out.append(_row("REPORT_THIEVES_CAUGHT", thieves_caught, Value.COUNT))
	for gold in gold_packs:
		out.append({"kind": Kind.STAR, "text": "REPORT_GOLD_PACK",
				"detail": [gold.get("card", ""), gold.get("rarity", "")]})
	for set_id in sets_completed:
		var card_set := CardSets.find(set_id)
		var set_name := card_set.display_name() if card_set != null else set_id
		out.append({"kind": Kind.STAR, "text": "REPORT_SET_COMPLETED", "detail": [set_name, ""]})
	if not trends.is_empty():
		out.append(_head("REPORT_TRENDING"))
		for trend in trends:
			line = _row("", int(trend.get("percent", 0)), Value.TREND)
			line.arg = trend.get("card", "")
			out.append(line)
	out.append({"kind": Kind.FOOTER, "text": "REPORT_THANKS"})
	return out


func _head(key: String) -> Dictionary:
	return {"kind": Kind.HEAD, "text": key}


func _row(key: String, value: int, value_kind: Value, record_before := NO_RECORD) -> Dictionary:
	return {"kind": Kind.ROW, "text": key, "arg": "", "value": value, "value_kind": value_kind,
			"record_before": record_before}


## Il resoconto come dati semplici per il salvataggio (§12.5): la sera si salva, e uno
## scontrino ancora da strappare deve ricomparire uguale, record compresi.
func to_dict() -> Dictionary:
	return {
		"day": day,
		"packs_home": packs_home,
		"boxes_home": boxes_home,
		"gang_packs": gang_packs,
		"thieves_caught": thieves_caught,
		"vehicle_income": vehicle_income,
		"customers_income": customers_income,
		"auction_income": auction_income,
		"spent_at_counter": spent_at_counter,
		"ejected_from": ejected_from.duplicate(),
		"gold_packs": gold_packs.map(func(g: Dictionary) -> Dictionary:
				return {"card": str(g.get("card", "")), "rarity": str(g.get("rarity", ""))}),
		"sets_completed": sets_completed.duplicate(),
		"trends": trends.map(func(t: Dictionary) -> Dictionary:
				return {"card": str(t.get("card", "")), "percent": int(t.get("percent", 0))}),
		"packs_record_before": packs_record_before,
		"total_record_before": total_record_before,
	}


## Il resoconto di `to_dict`, riletto dal salvataggio. I dati sbagliati segnano `saved`.
static func from_reader(saved: SaveReader) -> DayReport:
	var out := DayReport.new()
	out.day = saved.integer("day")
	out.packs_home = saved.integer("packs_home")
	out.boxes_home = saved.integer("boxes_home")
	# La Banda è arrivata dopo: i resoconti di prima non ne parlano.
	if saved.optional("gang_packs") != null:
		out.gang_packs = saved.integer("gang_packs")
		out.thieves_caught = saved.integer("thieves_caught")
	out.vehicle_income = saved.integer("vehicle_income")
	out.customers_income = saved.integer("customers_income")
	out.auction_income = saved.integer("auction_income")
	out.spent_at_counter = saved.integer("spent_at_counter")
	out.packs_record_before = saved.integer("packs_record_before")
	out.total_record_before = saved.integer("total_record_before")
	for item: Variant in saved.list("ejected_from"):
		if item is String:
			out.ejected_from.append(item)
		else:
			saved.fail()
	for item: Variant in saved.list("sets_completed"):
		if item is String:
			out.sets_completed.append(item)
		else:
			saved.fail()
	for item: Variant in saved.list("gold_packs"):
		var gold := saved.child(item)
		out.gold_packs.append({"card": gold.text("card"), "rarity": gold.text("rarity")})
	for item: Variant in saved.list("trends"):
		var trend := saved.child(item)
		out.trends.append({"card": trend.text("card"), "percent": trend.integer("percent")})
	return out
