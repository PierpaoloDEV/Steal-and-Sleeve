class_name UpgradeBoard
extends RefCounted
## La scheda Potenziamenti del tablet come dati (SPEC §9.0, "Il tablet"): quali righe ci sono,
## in che sezione e in che ordine, con le tacchette dei livelli. Il tablet la disegna e basta.
## - **Una lista sola, dal meno caro**, in sezioni: Mai viste prima, Te li puoi permettere,
##   Ci stai arrivando, Arriva col retrobottega N (solo i nomi), Al massimo.
## - **Si vede** solo ciò che il retrobottega ha sbloccato e il gruppo del prossimo, col
##   lucchetto; più avanti niente. Ciò che potenzia una cosa che non hai non si vede.
## - **Potenzia un negozio** è una riga sola col prezzo più basso ("da …"): il tablet la apre
##   con un pulsante per negozio. Ogni espansione che alza il livello massimo dei negozi le
##   mette l'etichetta NUOVO.

enum Section { NEW, AFFORD, SAVING, NEXT, MAXED }
## Le tacchette di un livello: comprato (giallo), comprabile (grigio), del prossimo
## retrobottega (spento).
enum Tick { BOUGHT, OPEN, NEXT }
## Fin quante tacchette si disegnano; oltre diventano "6 di 12".
const MAX_TICKS := 8


## Una riga della lista.
class Row:
	var data: UpgradeData
	var section: Section
	## Il livello comprato e il prezzo del prossimo (0 se non ce n'è un altro comprabile).
	var level := 0
	var price := 0
	## Il prossimo livello arriva con l'ultima espansione, ma la cosa era già in lista.
	var is_new_level := false
	var ticks: Array[Tick] = []
	## Per Al massimo: il retrobottega con cui riprende (-1 finito, 0 fermo più avanti).
	var continues_with := -1


## Le righe del Run `run` con il filtro `category` (-1 per Tutti), già in ordine di sezione e
## di prezzo.
static func rows(run: Run, category := -1) -> Array[Row]:
	var out: Array[Row] = []
	for data in Upgrades.all():
		if category >= 0 and data.category != category:
			continue
		var row := row_for(run, data)
		if row != null:
			out.append(row)
	out.sort_custom(func(a: Row, b: Row) -> bool:
		if a.section != b.section:
			return a.section < b.section
		if _sort_price(a) != _sort_price(b):
			return _sort_price(a) < _sort_price(b)
		return a.data.id < b.data.id)
	return out


## La riga di `data` nel Run `run`; null se non si vede ancora.
static func row_for(run: Run, data: UpgradeData) -> Row:
	var backroom := run.backroom_level
	var row := Row.new()
	row.data = data
	row.level = run.upgrade_level(data.id)
	# Un pezzo avuto in anticipo con la Notorietà (§9.8) si vede anche prima del suo gruppo.
	if data.first_backroom() > backroom and row.level == 0:
		if data.first_backroom() != backroom + 1 or not data.requires.is_empty():
			return null
		row.section = Section.NEXT
		row.price = run.pricier(data.price(0))
		return row
	if not run.owns_required(data):
		return null
	row.ticks = _ticks(data, row.level, backroom)
	if not run.upgrade_open(data.id):
		row.section = Section.MAXED
		if data.id == Upgrades.SHOP_LEVEL_ID:
			# Tutti i negozi sono al livello del retrobottega: riprende con la prossima espansione.
			row.continues_with = backroom + 1 if backroom < ShopData.top_level() else 0
		elif row.level < data.max_level():
			var needed := data.unlock_level(row.level)
			row.continues_with = needed if needed == backroom + 1 else 0
		return row
	row.price = run.upgrade_price(data.id)
	var fresh := run.news_level > 0 and data.unlock_level(row.level) == run.news_level
	if data.id == Upgrades.SHOP_LEVEL_ID:
		# Ogni espansione fino all'ultimo livello dei negozi ne alza il tetto (§9.0).
		fresh = run.news_level > 0 and run.news_level <= ShopData.top_level()
	if fresh and data.first_backroom() == run.news_level and row.level == 0:
		row.section = Section.NEW
	else:
		row.is_new_level = fresh
		row.section = Section.AFFORD if run.money >= row.price else Section.SAVING
	return row


## Quante voci ci sono per sezione, per i titoli ("Al massimo (12)").
static func count(rows_list: Array[Row], section: Section) -> int:
	return rows_list.filter(func(r: Row) -> bool: return r.section == section).size()


## Le tacchette: comprate, comprabili col retrobottega che hai, e quelle del prossimo.
static func _ticks(data: UpgradeData, level: int, backroom: int) -> Array[Tick]:
	var out: Array[Tick] = []
	for i in data.max_level():
		var needed := data.unlock_level(i)
		if i < level:
			out.append(Tick.BOUGHT)
		elif needed <= backroom:
			out.append(Tick.OPEN)
		elif needed == backroom + 1:
			out.append(Tick.NEXT)
	return out


static func _sort_price(row: Row) -> int:
	return row.price if row.section != Section.MAXED else 0
