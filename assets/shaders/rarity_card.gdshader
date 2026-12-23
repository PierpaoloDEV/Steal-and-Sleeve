// Le carte piccole del retrobottega e degli espositori (SPEC §5.4, §6.7): il colore della rarità e le
// sue stelle bianche col bordo nero, da 1 a 6, perché la rarità non si legga solo dal colore (§10.2).
// Il colore dell'istanza porta il colore in rgb e quante stelle / 8 in a (`CardFace.rarity_tint`).
shader_type spatial;

// La faccia grande della carta: larghezza e altezza in metri.
uniform vec2 card = vec2(0.16, 0.22);
// Se la carta è sdraiata (nastri) o in piedi (espositori).
uniform bool lying = false;

varying vec2 at;
varying float front;
varying flat float stars;

void vertex() {
	// Il lato alto della carta sta in alto: per quella sdraiata è verso -Z.
	at = lying ? vec2(VERTEX.x, VERTEX.z) : vec2(VERTEX.x, -VERTEX.y);
	front = lying ? NORMAL.y : NORMAL.z;
	stars = floor(COLOR.a * 8.0 + 0.5);
}

// Quanto il punto è fuori da una stella a 5 punte di raggio 1: sotto 0 è dentro.
float star(vec2 p) {
	float a = atan(p.x, -p.y);
	float wedge = 6.2831853 / 5.0;
	float in_wedge = abs(mod(a + wedge * 0.5, wedge) - wedge * 0.5) / (wedge * 0.5);
	return length(p) - mix(1.0, 0.45, in_wedge);
}

void fragment() {
	vec3 paint = COLOR.rgb;
	if (front > 0.9) {
		float step_x = card.x / 3.0;
		float rows = ceil(stars / 3.0);
		float nearest = 10.0;
		for (int i = 0; i < 6; i++) {
			if (float(i) >= stars) {
				break;
			}
			float row = floor(float(i) / 3.0);
			float in_row = min(3.0, stars - row * 3.0);
			vec2 center = vec2(float(i) - row * 3.0 - (in_row - 1.0) * 0.5, (row - (rows - 1.0) * 0.5) * 1.1) * step_x;
			nearest = min(nearest, star((at - center) / (step_x * 0.42)));
		}
		paint = mix(paint, vec3(0.01), step(nearest, 0.22));
		paint = mix(paint, vec3(1.0), step(nearest, 0.0));
	}
	ALBEDO = paint;
	ROUGHNESS = 0.55;
}
