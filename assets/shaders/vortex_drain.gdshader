// Il gorgo dello Sciacquone sul pavimento (SPEC §3.8 B): le onde sono nella mesh e girano con lei;
// qui acqua, schiuma sulle creste e il buco in mezzo. UV.x è il giro, 1 - UV.y la distanza dal centro.
shader_type spatial;
render_mode cull_disabled, shadows_disabled;
#include "res://assets/shaders/vortex_sway.gdshaderinc"
uniform vec4 water : source_color = vec4(0.16, 0.55, 0.86, 1.0);
uniform vec4 foam : source_color = vec4(0.91, 0.98, 1.0, 1.0);
uniform vec4 hole : source_color = vec4(0.05, 0.12, 0.25, 1.0);
uniform float speed = 7.0;

void vertex() {
	VERTEX = spin(VERTEX, TIME * speed);
	NORMAL = spin(NORMAL, TIME * speed);
}

void fragment() {
	float r = 1.0 - UV.y;
	float wave = sin(UV.x * TAU * 4.0 + 7.0 / (r + 0.35));
	float crest = smoothstep(0.72, 0.80, wave) * smoothstep(0.98, 0.85, r);
	float line = smoothstep(-0.12, -0.06, wave) * smoothstep(0.08, 0.02, wave);
	vec3 color = mix(water.rgb * 0.8, water.rgb * 1.25, smoothstep(-0.3, 0.3, wave));
	color = mix(color, foam.rgb, max(crest, line * 0.45));
	color = mix(hole.rgb, color, smoothstep(0.16, 0.30, r));
	ALBEDO = color;
	EMISSION = color * 0.35;
	ROUGHNESS = 0.18;
	ALPHA = smoothstep(1.0, 0.9, r) * 0.95;
}
