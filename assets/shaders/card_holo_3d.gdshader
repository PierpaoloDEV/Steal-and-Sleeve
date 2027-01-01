// La carta grande nel mondo (in mano, negli espositori), olografica o no. `tex` è la texture
// di CardArt; il retro è scuro.
shader_type spatial;
render_mode cull_disabled, unshaded;
#include "res://assets/shaders/card_holo.gdshaderinc"

uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic;
uniform float holo = 0.0;
uniform float tilt = 0.0;
uniform vec4 area = vec4(0.203, 0.028, 0.758, 0.754);
uniform float fade = 0.0;
uniform vec3 badge = vec3(55.0, 436.0, 61.0);

void fragment() {
	vec4 b = card_holo(texture(tex, UV), UV, holo, tilt, TIME, area, fade, badge);
	if (b.a < 0.5) {
		discard;
	}
	ALBEDO = FRONT_FACING ? b.rgb : vec3(0.15, 0.1, 0.2);
}
