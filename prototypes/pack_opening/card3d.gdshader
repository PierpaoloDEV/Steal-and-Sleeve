shader_type spatial;
render_mode cull_disabled, unshaded;
#include "res://card_fx.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D back : source_color, filter_linear_mipmap_anisotropic;
uniform float holo;
uniform float tilt;
uniform vec4 area = vec4(0.0, 0.0, 1.0, 1.0);

void fragment() {
	vec4 b = card_fx(tex, UV, FRONT_FACING ? holo : 0.0, 0.0, tilt, TIME, area);
	if (b.a < 0.5) {
		discard;
	}
	ALBEDO = FRONT_FACING ? b.rgb : texture(back, vec2(1.0 - UV.x, UV.y)).rgb;
}
