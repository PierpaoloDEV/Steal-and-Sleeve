// PROTOTIPO: griglia del retrobottega disegnata sul pavimento.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

uniform float cell = 1.5;
uniform float alpha = 0.0;
uniform vec3 center = vec3(0.0);
uniform float radius = 10000.0;

varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 g = wp.xz / cell;
	vec2 f = abs(fract(g) - 0.5);
	vec2 w = fwidth(g) * 1.6;
	float line = max(smoothstep(0.5 - w.x, 0.5, f.x), smoothstep(0.5 - w.y, 0.5, f.y));
	float fade = 1.0 - smoothstep(radius * 0.55, radius, distance(wp.xz, center.xz));
	ALBEDO = vec3(0.92, 0.97, 1.0);
	ALPHA = line * alpha * fade;
}
