// I raggi che girano dietro una carta molto rara al banco da lavoro (SPEC §6.2): da Ultra
// rara in su, del colore della rarità. `power` li accende.
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec4 col : source_color = vec4(1.0);
uniform float power = 0.0;

void fragment() {
	vec2 p = UV - 0.5;
	float a = atan(p.y, p.x);
	float d = length(p) * 2.0;
	float r = 0.55 + 0.45 * sin(a * 12.0 + TIME * 0.9);
	r = mix(r, 0.5 + 0.5 * sin(a * 7.0 - TIME * 0.6), 0.4);
	ALBEDO = col.rgb;
	ALPHA = clamp(smoothstep(1.0, 0.15, d) * (0.35 + r * 0.65) * power, 0.0, 1.0);
}
