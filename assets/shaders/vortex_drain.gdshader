// Il gorgo dello Sciacquone sul pavimento (SPEC §3.8 B): acqua a spirale col buco in mezzo.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
uniform vec4 water : source_color = vec4(0.44, 0.74, 0.93, 1.0);
uniform vec4 foam : source_color = vec4(0.91, 0.98, 1.0, 1.0);
uniform vec4 hole : source_color = vec4(0.15, 0.25, 0.38, 1.0);

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	if (r > 1.0) {
		discard;
	}
	float a = atan(p.y, p.x);
	float w = smoothstep(0.1, 0.5, sin(a * 4.0 + 7.0 / (r + 0.15) + TIME * 9.0));
	ALBEDO = r < 0.16 ? hole.rgb : mix(water.rgb, foam.rgb, w * 0.7);
	ALPHA = smoothstep(1.0, 0.75, r) * 0.9;
}
