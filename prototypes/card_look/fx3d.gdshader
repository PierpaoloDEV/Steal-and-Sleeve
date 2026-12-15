shader_type spatial;
render_mode cull_disabled, unshaded;
#include "res://card_fx.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic;
uniform float holo;
uniform float err;
uniform float tilt;
uniform vec4 area = vec4(0.0, 0.0, 1.0, 1.0);

void fragment() {
	vec4 b = card_fx(tex, UV, holo, err, tilt, TIME, area);
	if (b.a < 0.5) {
		discard;
	}
	ALBEDO = FRONT_FACING ? b.rgb : vec3(0.15, 0.1, 0.2);
}
