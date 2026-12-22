// La bustina di un set (SPEC §7.2): sulle due facce grandi la confezione del suo set (la
// texture `face`, fotografata da CardArt da pack_face.tscn), sui bordi il colore principale.
// Le coordinate vengono dalla scatola, non dagli UV: va bene la BoxMesh di
// assets/meshes/pack.tres, intera o tagliata in pezzi (la striscia che si strappa al banco:
// UV2.y dice dove sta il pezzo dentro la bustina intera; le bustine intere non hanno UV2, cioè 0).
// Niente `instance uniform`: con 20 negozi le bustine sono decine di migliaia, e la scheda video ha
// posto per 4096 oggetti con valori propri.
shader_type spatial;

uniform sampler2D face : source_color, filter_linear_mipmap, repeat_disable;
uniform float has_face = 0.0;
uniform vec3 edge_color : source_color = vec3(0.77, 0.34, 0.25);
// La bustina intera (assets/meshes/pack.tres).
uniform vec3 size = vec3(0.15, 0.22, 0.025);

varying vec3 local_position;
varying vec3 local_normal;

void vertex() {
	local_position = VERTEX + vec3(0.0, UV2.y, 0.0);
	local_normal = NORMAL;
}

void fragment() {
	vec3 color = edge_color;
	if (abs(local_normal.z) > 0.5 && has_face > 0.5) {
		vec2 uv = vec2(local_position.x / size.x + 0.5, 0.5 - local_position.y / size.y);
		if (local_normal.z < 0.0) {
			uv.x = 1.0 - uv.x;
		}
		color = texture(face, uv).rgb;
	}
	ALBEDO = color;
	ROUGHNESS = 0.4;
	SPECULAR = 0.55;
}
