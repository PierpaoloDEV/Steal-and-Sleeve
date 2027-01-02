class_name Roulette
extends RefCounted
## La roulette europea del casinò (SPEC §3.11), solo regole: 37 numeri, da 0 a 36, uno solo verde. Una
## puntata è una sigla: `RED`, `BLACK`, `EVEN`, `ODD`, `LOW` (1–18), `HIGH` (19–36), `DOZEN1`–`DOZEN3`,
## `COLUMN1`–`COLUMN3`, o un numero secco, da "0" a "36". Con lo zero perdono tutte, tranne lo zero.
## Ogni puntata paga 36 diviso i numeri che copre: il banco si tiene in media 1/37, il 2,7%.

const NUMBERS := 37
## I numeri nell'ordine in cui stanno sulla ruota.
const WHEEL: Array[int] = [0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23, 10, 5, 24, 16, 33,
		1, 20, 14, 31, 9, 22, 18, 29, 7, 28, 12, 35, 3, 26]
const REDS: Array[int] = [1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36]
const OUTSIDE: Array[String] = ["RED", "BLACK", "EVEN", "ODD", "LOW", "HIGH", "DOZEN1", "DOZEN2", "DOZEN3",
		"COLUMN1", "COLUMN2", "COLUMN3"]


static func is_bet(bet: String) -> bool:
	return bet in OUTSIDE or (bet.is_valid_int() and str(bet.to_int()) == bet and bet.to_int() >= 0 \
			and bet.to_int() < NUMBERS)


## Se con la pallina su `number` la puntata `bet` vince.
static func wins(bet: String, number: int) -> bool:
	if not bet in OUTSIDE:
		return bet == str(number)
	if number == 0:
		return false
	match bet:
		"RED":
			return number in REDS
		"BLACK":
			return not number in REDS
		"EVEN":
			return number % 2 == 0
		"ODD":
			return number % 2 == 1
		"LOW":
			return number <= 18
		"HIGH":
			return number > 18
	var which := bet.right(1).to_int() - 1
	if bet.begins_with("DOZEN"):
		@warning_ignore("integer_division")
		return (number - 1) / 12 == which
	return (number - 1) % 3 == which


## Quanti dei 37 numeri fanno vincere `bet`.
static func covered(bet: String) -> int:
	return range(NUMBERS).filter(func(n: int) -> bool: return wins(bet, n)).size()


## Per quanto si moltiplica la carta se `bet` vince: ×2, ×3 o ×36.
static func payout(bet: String) -> int:
	@warning_ignore("integer_division")
	return 36 / covered(bet)


## Il timbro dorato che avrebbe `card` vincendo `bet`: si moltiplica con quello che ha già, fino al tetto.
static func stamp_after(card: Card, bet: String) -> int:
	return mini(card.stamp * payout(bet), Balance.shared().stamp_cap)
