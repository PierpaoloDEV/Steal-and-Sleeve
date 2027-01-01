// La carta grande nell'interfaccia (TextureRect con la texture di CardArt), olografica o no.
shader_type canvas_item;
#include "res://assets/shaders/card_holo.gdshaderinc"

uniform float holo = 0.0;
// Inclinazione della carta, da -1 a 1: sposta i riflessi.
uniform float tilt = 0.0;
uniform vec4 area = vec4(0.203, 0.028, 0.758, 0.754);
uniform float fade = 0.0;
uniform vec3 badge = vec3(55.0, 436.0, 61.0);

void fragment() {
	COLOR = card_holo(texture(TEXTURE, UV), UV, holo, tilt, TIME, area, fade, badge);
}
