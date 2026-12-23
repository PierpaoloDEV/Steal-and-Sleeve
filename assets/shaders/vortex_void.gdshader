// La sfera del Buco nero (SPEC §3.8 B): nera piena, con un filo viola di luce sul bordo, così si
// stacca anche da uno sfondo scuro.
shader_type spatial;
render_mode unshaded, shadows_disabled;
uniform vec4 rim : source_color = vec4(0.62, 0.35, 1.0, 1.0);

void fragment() {
	float edge = 1.0 - abs(dot(NORMAL, VIEW));
	ALBEDO = rim.rgb * smoothstep(0.62, 0.80, edge) * 1.8;
}
