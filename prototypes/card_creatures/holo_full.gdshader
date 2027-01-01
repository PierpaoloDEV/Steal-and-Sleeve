shader_type canvas_item;
// PROTOTIPO (#228): olografica su una Full art con la colonna a sinistra. I riflessi sfumano
// anche verso la colonna, così tipo, stelle, Attacco e Difesa tengono il loro colore.
#include "res://assets/shaders/card_holo.gdshaderinc"

uniform float tilt = 0.0;

void fragment() {
	vec4 base = texture(TEXTURE, UV);
	vec4 holo = card_holo(base, UV, 1.0, tilt, TIME, vec4(0.0, 0.0, 1.0, 0.78), 0.12, vec3(0.0));
	COLOR = mix(base, holo, smoothstep(0.2, 0.3, UV.x));
}
