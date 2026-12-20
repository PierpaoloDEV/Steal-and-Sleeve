// Una carta piccola presa da uno strato della pila `CardArt.small_cards` (SPEC §12.4), per
// le griglie dell'Album: con `grey` a 1 diventa grigia e sbiadita (doppioni e copie, §7.4).
shader_type canvas_item;

uniform sampler2DArray cards : source_color, filter_linear_mipmap;
uniform float layer = 0.0;
uniform float grey = 0.0;

void fragment() {
	vec4 color = texture(cards, vec3(UV, layer));
	float light = dot(color.rgb, vec3(0.3, 0.59, 0.11));
	color.rgb = mix(color.rgb, mix(vec3(light), vec3(0.85), 0.45), grey);
	COLOR = color * COLOR;
}
