// L'imbuto di vento della Tromba d'aria (SPEC §3.8 B): strisce chiare che salgono girando.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec4 wind : source_color = vec4(0.88, 0.81, 1.0, 1.0);

void fragment() {
	float band = fract(UV.x * 3.0 + UV.y * 5.0 + TIME * 1.6);
	float a = smoothstep(0.35, 0.5, band) * smoothstep(0.85, 0.7, band);
	ALBEDO = mix(wind.rgb, vec3(1.0), a * 0.6);
	// La metà alta delle UV di un cilindro è il fianco: le basi non si disegnano.
	ALPHA = (a * 0.5 + 0.07) * step(UV.y, 0.5);
}
