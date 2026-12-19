// Lo specchio antitaccheggio (SPEC §4.1): mostra la vista della sua camera ribaltata e
// bombata come uno specchio convesso, con un velo chiaro verso il bordo.
shader_type spatial;
render_mode unshaded;
uniform sampler2D view : source_color, filter_linear;
void fragment() {
	vec2 c = UV * 2.0 - 1.0;
	float r = length(c);
	if (r > 1.0) {
		discard;
	}
	// Bombato: il centro ingrandito, i bordi schiacciati.
	vec2 d = c * (0.8 + 0.2 * r * r);
	vec2 uv = vec2(0.5 - d.x * 0.5, 0.5 + d.y * 0.5);
	vec3 color = texture(view, uv).rgb;
	ALBEDO = mix(color, vec3(0.86, 0.9, 0.95), 0.1 + 0.3 * smoothstep(0.75, 1.0, r));
}
