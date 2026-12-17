shader_type canvas_item;
#include "res://card_fx.gdshaderinc"
uniform float holo;
uniform float err;
uniform float tilt;
uniform vec4 area = vec4(0.0, 0.0, 1.0, 1.0);

void fragment() {
	COLOR = card_fx(TEXTURE, UV, holo, err, tilt, TIME, area);
}
