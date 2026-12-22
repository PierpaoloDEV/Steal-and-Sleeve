extends GdUnitTestSuite
## Le righe del resoconto serale (SPEC §5.5): ordine dei gruppi, gruppi vuoti saltati,
## TOTALE con lo speso al bancone, record battuti.


func _kinds(report: DayReport) -> Array:
	return report.lines().map(func(line: Dictionary) -> int: return line.kind)


func _texts(report: DayReport) -> Array:
	return report.lines().map(func(line: Dictionary) -> String: return line.get("text", ""))


func test_a_quiet_day_prints_only_loot_total_and_thanks() -> void:
	var report := DayReport.new()
	report.packs_home = 12
	assert_array(_texts(report)).contains_exactly([
		"REPORT_LOOT", "REPORT_PACKS_HOME", "REPORT_INCOME", "", "REPORT_TOTAL", "REPORT_THANKS",
	])
	var K := DayReport.Kind
	assert_array(_kinds(report)).contains_exactly([K.HEAD, K.ROW, K.HEAD, K.RULE, K.TOTAL, K.FOOTER])
	assert_int(report.lines()[1].value).is_equal(12)


func test_a_rich_day_prints_every_group_in_order() -> void:
	var report := DayReport.new()
	report.packs_home = 143
	report.boxes_home = 2
	report.vehicle_income = 342000
	report.customers_income = 61200
	report.auction_income = 185000
	report.spent_at_counter = 800
	report.ejected_from = ["Carte & Co.", "Il Mazzo"]
	report.gold_packs = [{"card": "Il Portinaio Supremo", "rarity": "RARITY_LEGENDARY"}]
	report.sets_completed = ["CON"]
	report.trends = [{"card": "Gatto del 3° piano", "percent": 28},
			{"card": "Zerbino maledetto", "percent": -24}]
	assert_array(_texts(report)).contains_exactly([
		"REPORT_LOOT", "REPORT_PACKS_HOME", "REPORT_BOXES",
		"REPORT_INCOME", "REPORT_VEHICLE", "REPORT_CUSTOMERS", "REPORT_AUCTION",
		"REPORT_SPENT_AT_COUNTER", "", "REPORT_TOTAL",
		"REPORT_NEWS", "REPORT_EJECTED_FROM", "REPORT_EJECTED_FROM",
		"REPORT_GOLD_PACK", "REPORT_SET_COMPLETED",
		"REPORT_TRENDING", "", "",
		"REPORT_THANKS",
	])
	var lines := report.lines()
	# Un negozio per riga, nell'ordine delle cacciate.
	assert_str(lines[11].value_text).is_equal("Carte & Co.")
	assert_str(lines[12].value_text).is_equal("Il Mazzo")
	assert_int(lines[11].value_kind).is_equal(DayReport.Value.TEXT)
	assert_array(lines[13].detail).contains_exactly(["Il Portinaio Supremo", "RARITY_LEGENDARY"])
	# Il set si salva come id e si legge col suo nome, nella lingua di adesso.
	assert_array(lines[14].detail).contains_exactly([CardSets.base_set().display_name(), ""])
	assert_str(lines[16].arg).is_equal("Gatto del 3° piano")
	assert_int(lines[17].value).is_equal(-24)


func test_the_total_takes_off_what_was_spent_at_the_counter() -> void:
	var report := DayReport.new()
	report.vehicle_income = 5000
	report.customers_income = 1200
	report.auction_income = 3000
	report.spent_at_counter = 800
	assert_int(report.total()).is_equal(8400)
	var spent: Dictionary = report.lines().filter(
			func(line: Dictionary) -> bool: return line.get("text") == "REPORT_SPENT_AT_COUNTER")[0]
	assert_int(spent.value_kind).is_equal(DayReport.Value.SPENT)
	assert_int(spent.value).is_equal(800)


func test_records_sit_on_the_packs_and_total_rows() -> void:
	var report := DayReport.new()
	report.packs_home = 143
	report.packs_record_before = 128
	report.total_record_before = 5100
	var lines := report.lines()
	assert_int(lines[1].record_before).is_equal(128)
	var total: Dictionary = lines.filter(
			func(line: Dictionary) -> bool: return line.kind == DayReport.Kind.TOTAL)[0]
	assert_int(total.record_before).is_equal(5100)


func test_without_records_no_row_has_one() -> void:
	for line in DayReport.new().lines():
		assert_int(line.get("record_before", DayReport.NO_RECORD)).is_equal(DayReport.NO_RECORD)


func test_the_gang_has_its_own_rows() -> void:
	var report := DayReport.new()
	report.packs_home = 12
	report.gang_packs = 36
	report.thieves_caught = 2
	assert_array(_texts(report)).contains_exactly([
		"REPORT_LOOT", "REPORT_PACKS_HOME", "REPORT_GANG_PACKS", "REPORT_INCOME", "", "REPORT_TOTAL",
		"REPORT_NEWS", "REPORT_THIEVES_CAUGHT", "REPORT_THANKS",
	])
