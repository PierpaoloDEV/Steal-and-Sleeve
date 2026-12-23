// L'imbuto di vento della Tromba d'aria (SPEC §3.8 B): un velo con strisce chiare dal bordo netto che
// salgono girando. UV.x è il giro, UV.y scende dalla cima (0) a terra (1).
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
#include "res://assets/shaders/vortex_sway.gdshaderinc"
uniform vec4 wind : source_color = vec4(0.80, 0.74, 1.0, 1.0);

void vertex() {
	VERTEX = sway(VERTEX, TIME);
}

void fragment() {
	float up = 1.0 - UV.y;
	float band = fract(UV.x * 3.0 - up * 3.5 + TIME * 1.6);
	float stripe = smoothstep(0.30, 0.36, band) * smoothstep(0.80, 0.74, band);
	float thin = smoothstep(0.88, 0.91, band) * smoothstep(0.98, 0.95, band);
	ALBEDO = mix(wind.rgb, vec3(1.0), stripe * 0.65 + thin);
	// Verso la cima si scioglie: il bordo dell'imbuto non si vede tagliato.
	ALPHA = (0.10 + 0.30 * stripe + 0.35 * thin) * smoothstep(1.0, 0.82, up);
}
