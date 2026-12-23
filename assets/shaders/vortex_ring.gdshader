// Il disco di luce del Buco nero (SPEC §3.8 B): caldo, a spirale, che si somma a quello che c'è
// dietro. UV.x è il giro, 1 - UV.y va da 0 vicino alla sfera a 1 sul bordo.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, shadows_disabled;
uniform vec4 ember : source_color = vec4(1.0, 0.42, 0.16, 1.0);
uniform vec4 light : source_color = vec4(1.0, 0.92, 0.7, 1.0);

void fragment() {
	float r = 1.0 - UV.y;
	float wave = 0.5 + 0.5 * sin(UV.x * TAU * 3.0 + 9.0 * r + TIME * 9.0);
	float band = smoothstep(0.35, 0.55, wave);
	float hot = smoothstep(0.35, 0.0, r);
	ALBEDO = mix(ember.rgb, light.rgb, max(band * 0.6, hot)) * 1.5;
	ALPHA = smoothstep(1.0, 0.25, r) * (0.25 + 0.6 * band + 0.4 * hot);
}
