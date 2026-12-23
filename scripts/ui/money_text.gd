class_name MoneyText
extends RefCounted
## I soldi come si leggono a schermo: "4 €", "3,60 €", "1.000 €" (SPEC §8), nel formato della
## lingua in uso (§11): "€1,000" in inglese, "€ 1.000" in portoghese.
## Il Run li tiene in centesimi.

## Dove va il simbolo, nelle lingue che non lo mettono dopo.
const BEFORE := {"en": "€%s", "pt_BR": "€ %s"}
const AFTER := "%s €"
## I milioni in breve, per le cifre grandi.
const MILLIONS := {"it": "%s M €", "en": "€%sM", "es": "%s M €", "fr": "%s M €", "de": "%s Mio. €",
		"pt_BR": "€ %s mi"}


## `cents` centesimi in euro, senza decimali quando sono tondi.
static func text(cents: int) -> String:
	var minus := "-" if cents < 0 else ""
	var number := NumberText.thousands(absi(cents) / 100)
	var rest := absi(cents) % 100
	if rest != 0:
		number += NumberText.decimal(",%02d" % rest)
	return minus + _with_symbol(number)


## Una differenza di soldi col suo segno, per la scritta che sale: "+350 €", "−2.400 €".
## Il meno è quello tipografico (−), più leggibile a mano del trattino.
static func delta(cents: int) -> String:
	return ("+" if cents >= 0 else "−") + text(absi(cents))


## I soldi in breve per le cifre grandi: "60 M €", "1,5 M €"; sotto il milione come sempre.
static func compact(cents: int) -> String:
	var euros := cents / 100
	if euros < 1_000_000:
		return text(cents)
	return MILLIONS[NumberText.language()] \
			% NumberText.decimal(("%.1f" % (euros / 1_000_000.0)).trim_suffix(".0"))


static func _with_symbol(number: String) -> String:
	return BEFORE.get(NumberText.language(), AFTER) % number
