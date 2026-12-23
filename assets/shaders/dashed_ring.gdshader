// Un cerchio a terra tratteggiato (SPEC §3.8): fin dove si sente la granata, per distinguerlo da quello
// pieno di fin dove arriva senza guardare il colore (§10.2).
shader_type spatial;
render_mode unshaded, depth_test_disabled, shadows_disabled;
uniform vec4 paint : source_color = vec4(1.0);
uniform float dashes = 28.0;

varying vec2 around;

void vertex() {
	around = VERTEX.xz;
}

void fragment() {
	if (fract(atan(around.y, around.x) / 6.2831853 * dashes) > 0.55) {
		discard;
	}
	ALBEDO = paint.rgb;
}
