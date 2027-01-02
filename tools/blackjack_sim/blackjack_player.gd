extends RefCounted
## Chi gioca le mani del simulatore del blackjack.


## Gioca `hands` mani e restituisce il vantaggio del banco e il suo errore, da 0 a 1.
static func play(hands: int, classic: bool, dice_seed: int) -> Array:
	var dice := RandomNumberGenerator.new()
	dice.seed = dice_seed
	var sum := 0.0
	var squares := 0.0
	for i in hands:
		var hand := BlackjackHand.deal(null, dice)
		while not hand.is_over():
			if wants_card(hand, classic):
				hand.hit()
			else:
				hand.stand()
		var back: float = BlackjackHand.PAYOUTS[hand.outcome()]
		sum += back
		squares += back * back
	var mean := sum / hands
	return [1.0 - mean, sqrt((squares / hands - mean * mean) / hands)]


static func wants_card(hand: BlackjackHand, classic: bool) -> bool:
	var mine := hand.player()
	var total := BlackjackHand.total(mine)
	if not classic:
		return total < 17
	var hard := 0
	for index in mine:
		hard += BlackjackHand.value(index)
	if total != hard:
		return total < 18
	var shown := BlackjackHand.value(hand.deck[2])
	return total < (12 if shown >= 2 and shown <= 6 else 17)
