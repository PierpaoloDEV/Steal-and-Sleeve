class_name BlackjackTable
extends CasinoTable
## Il tavolo del blackjack del casinò (SPEC §3.11). Si gioca tutto nel pannello (`BlackjackPanel`); qui si fanno
## le mosse nel Run e si salva a ognuna, prima che si veda la carta. Una mano lasciata a metà si riprende con E.
## L'aspetto è in `blackjack_table.tscn`, con l'origine a terra al centro; le regole del banco sono scritte lì.

const SCENE := preload("res://scenes/city/visual/blackjack_table.tscn")

var panel: BlackjackPanel


func setup(p_run: Run) -> void:
	name = "BlackjackTable"
	panel = BlackjackPanel.new()
	_build(p_run, SCENE, "BLACKJACK_PLAY", panel)
	panel.asked.connect(_on_asked)
	panel.shown.connect(_on_shown)
	_write_rules()


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and _scene != null:
		_write_rules()


func _process(_delta: float) -> void:
	if run == null:
		return
	var bet := run.blackjack.card if run.blackjack != null else null
	if bet != _shown_card:
		_lay(bet)
	play.enabled = not panel.visible
	play.prompt_key = "BLACKJACK_RESUME" if bet != null else "BLACKJACK_PLAY"


func _on_asked(move: BlackjackPanel.Move) -> void:
	var done := false
	match move:
		BlackjackPanel.Move.DEAL:
			done = run.deal_blackjack(panel.card())
		BlackjackPanel.Move.HIT:
			done = run.blackjack.hit()
		BlackjackPanel.Move.STAND:
			done = run.blackjack.stand()
	if not done:
		return
	# Prima si salva, poi si vede (§12.5).
	SaveSystem.save_now()
	if move == BlackjackPanel.Move.DEAL:
		panel.show_deal()
	else:
		panel.refresh()


func _on_shown() -> void:
	run.settle_blackjack()
	SaveSystem.save_now()


func _write_rules() -> void:
	(_scene.get_node("Rules") as Label3D).text = tr("BLACKJACK_RULES") \
			% NumberText.factor(BlackjackHand.PAYOUTS[BlackjackHand.Outcome.BLACKJACK])
