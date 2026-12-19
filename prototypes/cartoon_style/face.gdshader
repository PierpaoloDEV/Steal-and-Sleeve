// Faccia cartoon dipinta sulla pelle della testa: occhi con pupille, palpebre, sopracciglia, bocca.
// Coordinate in metri nello spazio della testa (origine al collo, fronte verso +Z).
shader_type spatial;

uniform vec3 skin : source_color = vec3(0.95, 0.76, 0.61);
uniform int expression = 0; // 0 tranquillo, 1 sospettoso, 2 arrabbiato
uniform float blink = 0.0;
uniform vec2 look = vec2(0.0); // spostamento delle pupille in metri
const float EYE_Y = 0.255;
const float EYE_X = 0.078;

varying vec3 lp;

void vertex() {
	lp = VERTEX;
}

float seg(vec2 p, vec2 a, vec2 b) {
	vec2 pa = p - a, ba = b - a;
	float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
	return length(pa - ba * h);
}

float fill(float d) {
	float aa = fwidth(d);
	return 1.0 - smoothstep(-aa, aa, d);
}

// palpebra: quota sopra la quale l'occhio è coperto (in metri, relativa al centro dell'occhio)
float lid_y(float x, float side) {
	float y = 0.05;
	if (expression == 1) {
		y = side > 0.0 ? 0.002 : 0.01;
	} else if (expression == 2) {
		y = 0.012 + 0.5 * x * side;
	}
	return mix(y, -0.04, blink);
}

void fragment() {
	vec3 col = skin;
	float rough = 0.55;
	if (lp.z > 0.05) {
		vec2 f = lp.xy;
		for (int i = 0; i < 2; i++) {
			float side = i == 0 ? -1.0 : 1.0;
			vec2 p = f - vec2(side * EYE_X, EYE_Y);
			vec2 r = vec2(0.035, 0.045);
			float eye = (length(p / r) - 1.0) * r.x;
			float ly = lid_y(p.x, side);
			// bianco dell'occhio, pupilla, riflesso
			vec2 pp = p - look - vec2(expression == 1 ? 0.012 : 0.0, -0.004);
			float pupil = fill(length(pp) - 0.019);
			float shine = fill(length(pp - vec2(0.006, 0.007)) - 0.005);
			vec3 e = mix(vec3(0.97), vec3(0.08, 0.07, 0.11), pupil);
			e = mix(e, vec3(1.0), shine);
			float covered = fill(eye) * (1.0 - fill(p.y - ly));
			col = mix(col, e, fill(eye));
			rough = mix(rough, 0.2, fill(eye));
			// palpebra color pelle, con il bordo scuro
			col = mix(col, skin * 0.88, covered);
			float edge = fill(eye + 0.002) * fill(abs(p.y - ly) - 0.0025);
			col = mix(col, vec3(0.18, 0.12, 0.12), max(edge, fill(abs(eye) - 0.0018) * (1.0 - covered)));
			// sopracciglio
			vec2 a = vec2(-0.024, 0.0), b = vec2(0.024, 0.0);
			float by = 0.062;
			if (expression == 1) {
				by = side > 0.0 ? 0.08 : 0.052;
			} else if (expression == 2) {
				a.y = -0.014 * side;
				b.y = 0.014 * side;
				by = 0.05;
			} else {
				a.y = -0.004;
				b.y = -0.004;
			}
			vec2 bp = p - vec2(0.0, by);
			float arch = expression == 0 ? 0.006 * (1.0 - pow(bp.x / 0.024, 2.0)) : 0.0;
			float brow = seg(bp - vec2(0.0, arch), a, b) - 0.0065;
			col = mix(col, vec3(0.25, 0.16, 0.12), fill(brow));
		}
		// bocca sotto il nasone
		vec2 m = f - vec2(0.0, 0.085);
		float mouth;
		if (expression == 0) {
			mouth = abs(length(m - vec2(0.0, 0.03)) - 0.038) - 0.004;
			mouth = max(mouth, m.y - 0.0);
			mouth = max(mouth, abs(m.x) - 0.03);
		} else if (expression == 1) {
			mouth = seg(m, vec2(-0.022, -0.004), vec2(0.018, 0.004)) - 0.004;
		} else {
			mouth = abs(length(m - vec2(0.0, -0.035)) - 0.034) - 0.005;
			mouth = max(mouth, -m.y - 0.004);
			mouth = max(mouth, abs(m.x) - 0.028);
		}
		col = mix(col, vec3(0.35, 0.12, 0.12), fill(mouth));
	}
	ALBEDO = col;
	ROUGHNESS = rough;
}
