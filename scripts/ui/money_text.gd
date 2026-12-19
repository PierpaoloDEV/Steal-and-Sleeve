class_name MoneyText
extends RefCounted
## I soldi come si leggono a schermo: "4 €", "3,60 €", "1.000 €" (SPEC §8).
## Il Run li tiene in centesimi; il formato di ogni lingua arriverà col ticket delle lingue.


## `cents` centesimi in euro, senza decimali quando sono tondi.
static func text(cents: int) -> String:
	var minus := "-" if cents < 0 else ""
	var whole := absi(cents) / 100
	var rest := absi(cents) % 100
	var euros := _thousands(whole)
	if rest == 0:
		return "%s%s €" % [minus, euros]
	return "%s%s,%02d €" % [minus, euros, rest]


static func _thousands(value: int) -> String:
	var digits := str(value)
	var out := ""
	while digits.length() > 3:
		out = "." + digits.right(3) + out
		digits = digits.left(digits.length() - 3)
	return digits + out
