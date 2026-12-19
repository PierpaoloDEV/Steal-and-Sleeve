// La carta grande nell'interfaccia (TextureRect con la texture di CardArt), olografica o no.
shader_type canvas_item;
#include "res://assets/shaders/card_holo.gdshaderinc"

uniform float holo = 0.0;
// Inclinazione della carta, da -1 a 1: sposta i riflessi.
uniform float tilt = 0.0;
uniform vec4 area = vec4(0.0625, 0.134, 0.875, 0.626);
uniform float fade = 0.0;

void fragment() {
	COLOR = card_holo(texture(TEXTURE, UV), UV, holo, tilt, TIME, area, fade);
}
