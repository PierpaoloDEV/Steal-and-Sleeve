extends SceneTree
## Il vantaggio del banco al blackjack del casinò (SPEC §3.11): gioca tante mani vere (`BlackjackHand`) in due
## modi e stampa quanto si tiene il banco in media. Il mazzo non è quello classico, quindi i numeri noti non
## valgono. Da rilanciare dopo aver cambiato regole o pagamenti.
##
##     godot --headless --path . -s res://tools/blackjack_sim/blackjack_sim.gd -- [mani=200000]


func _initialize() -> void:
	var hands := 200_000
	for word in OS.get_cmdline_user_args():
		if word.begins_with("mani="):
			hands = maxi(1, word.get_slice("=", 1).to_int())
	# Il primo segue la strategia classica, il secondo pesca fino a 17 come il banco.
	for classic: bool in [true, false]:
		var found: Array = load("res://tools/blackjack_sim/blackjack_player.gd").play(hands, classic, 1)
		print("%s: banco %.2f%% ± %.2f%%" % ["strategia classica" if classic else "pesca fino a 17",
				found[0] * 100.0, found[1] * 100.0])
	quit()
