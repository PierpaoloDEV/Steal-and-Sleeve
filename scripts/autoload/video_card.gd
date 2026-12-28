class_name VideoCard
extends RefCounted
## Sceglie la qualità grafica di partenza dalla scheda video (SPEC §10.2): serve solo finché nel file
## delle impostazioni non ce n'è una.
## Le soglie partono dall'unica scheda debole misurata, la GTX 1050 (#230: circa 25 fps in Alta, 35 in
## Media, 80 in Bassa a 1080p): per stare sui 60 fps la Media vuole circa il doppio di quella scheda e
## l'Alta circa il triplo. Le altre schede sono messe in fila a stima, non misurate.

const LOW := 0
const MEDIUM := 1
const HIGH := 2


## La qualità per la scheda di questo PC. Senza scheda (nei test, headless) resta l'Alta.
static func quality_here() -> int:
	var name := RenderingServer.get_video_adapter_name()
	if name.is_empty():
		return HIGH
	return quality_for(name, RenderingServer.get_video_adapter_type())


## La qualità per la scheda che si chiama `name`. Quelle integrate vanno in Bassa; una scheda dedicata
## che non si riconosce va in Media.
static func quality_for(name: String, type: RenderingDevice.DeviceType) -> int:
	if type == RenderingDevice.DEVICE_TYPE_INTEGRATED_GPU or type == RenderingDevice.DEVICE_TYPE_CPU:
		return LOW
	var model := _numbers(name, "\\bRTX\\s*(\\d{2})(\\d{2})\\b")
	if not model.is_empty():
		return _rtx(model[0], model[1])
	model = _numbers(name, "\\bGTX\\s*(\\d{1,2})(\\d{2})(?!\\d)")
	if not model.is_empty():
		return _gtx(model[0], model[1])
	model = _numbers(name, "\\bRX\\s*(\\d)(\\d)\\d{2}(?!\\d)")
	if not model.is_empty():
		return _radeon(model[0], model[1])
	model = _numbers(name, "\\bArc\\b.*\\b[AB](\\d)\\d{2}")
	if not model.is_empty():
		return MEDIUM if model[0] >= 5 else LOW
	# GeForce GT e MX, e le Radeon a tre cifre (RX 400 e 500).
	if _matches(name, "\\b(GT\\s*\\d|MX\\s*\\d|RX\\s*\\d{3}(?!\\d))"):
		return LOW
	return MEDIUM


static func _rtx(generation: int, tier: int) -> int:
	if generation == 20:
		return HIGH if tier >= 70 else (MEDIUM if tier >= 60 else LOW)
	return HIGH if tier >= 60 else MEDIUM


static func _gtx(generation: int, tier: int) -> int:
	if generation == 16:
		return MEDIUM if tier >= 60 else LOW
	if generation == 10:
		return MEDIUM if tier >= 70 else LOW
	return MEDIUM if generation == 9 and tier >= 80 else LOW


static func _radeon(generation: int, tier: int) -> int:
	if generation >= 9:
		return HIGH
	if generation >= 6:
		return HIGH if tier >= 6 else LOW
	return MEDIUM if generation == 5 and tier >= 6 else LOW


## I numeri catturati da `pattern` in `text`; vuoto se non c'è.
static func _numbers(text: String, pattern: String) -> Array[int]:
	var out: Array[int] = []
	var found := RegEx.create_from_string("(?i)" + pattern).search(text)
	if found != null:
		for i in range(1, found.get_group_count() + 1):
			out.append(int(found.get_string(i)))
	return out


static func _matches(text: String, pattern: String) -> bool:
	return RegEx.create_from_string("(?i)" + pattern).search(text) != null
