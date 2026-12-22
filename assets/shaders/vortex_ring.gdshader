// L'anello di luce del Buco nero (SPEC §3.8 B): caldo, a spirale, che si somma a quello che c'è
// dietro.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, shadows_disabled;
uniform vec4 ember : source_color = vec4(1.0, 0.7, 0.35, 1.0);
uniform vec4 light : source_color = vec4(1.0, 0.95, 0.8, 1.0);

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.y, p.x);
	float w = 0.5 + 0.5 * sin(a * 3.0 + 14.0 * r + TIME * 9.0);
	ALBEDO = mix(ember.rgb, light.rgb, w) * 1.6;
	ALPHA = smoothstep(1.0, 0.3, r) * smoothstep(0.24, 0.32, r) * (0.35 + 0.65 * w);
}
