class_name NumberText
extends RefCounted
## I numeri scritti come si usa nella lingua in uso (SPEC §11): "1.000,5" in italiano,
## "1,000.5" in inglese, "1 000,5" in francese. I soldi li scrive `MoneyText`.

## Per ogni lingua: separatore delle migliaia e dei decimali. Lo spazio del francese non va a capo.
const SEPARATORS := {
	"it": [".", ","], "en": [",", "."], "es": [".", ","], "fr": ["\u00a0", ","], "de": [".", ","],
	"pt_BR": [".", ","],
}
## Le lingue che staccano il segno di percentuale dal numero (con uno spazio che non va a capo).
const SPACED_PERCENT: PackedStringArray = ["fr", "de"]


## La lingua in uso, sempre una di quelle del gioco.
static func language() -> String:
	return Settings.pick_language(TranslationServer.get_locale())


## Un numero intero con le migliaia separate: "1.000", "-12.500".
static func thousands(value: int) -> String:
	if value < 0:
		return "-" + thousands(-value)
	var separator: String = SEPARATORS[language()][0]
	var digits := str(value)
	var out := ""
	while digits.length() > 3:
		out = separator + digits.right(3) + out
		digits = digits.left(digits.length() - 3)
	return digits + out


## Un numero scritto col punto ("2.50") o con la virgola ("2,50"), col separatore della lingua.
static func decimal(number: String) -> String:
	var separator: String = SEPARATORS[language()][1]
	return number.replace(",", ".").replace(".", separator)


## `number`, già scritto, col segno di percentuale: "12,3%", in francese e tedesco "12,3 %".
static func percent(number: String) -> String:
	return number + ("\u00a0%" if language() in SPACED_PERCENT else "%")


## Un moltiplicatore, al massimo due decimali: "×2,5", "×0,85".
static func factor(value: float) -> String:
	return "×" + decimal(String.num(value, 2).trim_suffix(".0"))
