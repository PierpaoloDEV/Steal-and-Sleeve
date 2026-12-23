// La pelle dei personaggi con la faccia dipinta sopra (guida di stile §2.1): occhi con pupille
// e riflesso, palpebre, sopracciglia e bocca, disegnati con forme a distanza, senza texture.
// La geometria la danno le UV del modello (blender/README.md, "Pelle e faccia"):
//   UV  = (x, altezza) del vertice a riposo rispetto al collo, in metri del personaggio di
//         riferimento: la faccia resta ferma sulla testa anche quando lo scheletro si muove;
//   UV2 = (profondità verso il davanti, 1 sul naso).
// Ogni personaggio ha i suoi valori come parametri d'istanza (set_instance_shader_parameter),
// così il materiale resta uno solo, condiviso.
shader_type spatial;

// Tono della pelle (guida di stile §2.1: almeno 6, scelti dal seed).
instance uniform vec3 skin : source_color, instance_index(0) = vec3(0.949, 0.761, 0.608);
// Le sopracciglia, del colore dei capelli: stesso nome e stesso posto (`instance_index`) che in
// hair.gdshader, perché sulla stessa mesh i due materiali leggono gli stessi parametri.
instance uniform vec3 hair : source_color, instance_index(1) = vec3(0.537, 0.437, 0.382);
// 0 tranquillo, 1 sospettoso, 2 arrabbiato; i valori in mezzo passano da una all'altra.
instance uniform float expression : instance_index(2) = 0.0;
// 0 occhi aperti, 1 chiusi.
instance uniform float blink : instance_index(3) = 0.0;
// Spostamento delle pupille in metri (x a sinistra del personaggio, y in su).
instance uniform vec2 look : instance_index(4) = vec2(0.0);
// Quanto brillano gli occhi (gli incappucciati).
instance uniform float glow : instance_index(5) = 0.0;

const float EYE_Y = 0.255;
const float EYE_X = 0.078;
const vec3 GLOW_TINT = vec3(1.0, 0.72, 0.3);
const vec3 NOSE_TINT = vec3(1.0, 0.72, 0.7);

varying vec2 face;
varying vec2 extra;

void vertex() {
	face = UV;
	extra = UV2;
}

float seg(vec2 p, vec2 a, vec2 b) {
	vec2 pa = p - a, ba = b - a;
	float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
	return length(pa - ba * h);
}

float fill(float d) {
	// Il limite in alto: sul bordo tra faccia e nuca la derivata non vale e lascerebbe dei puntini.
	float aa = clamp(fwidth(d), 1e-5, 0.03);
	return 1.0 - smoothstep(-aa, aa, d);
}

// Quanto conta ognuna delle tre espressioni.
vec3 weights() {
	float e = clamp(expression, 0.0, 2.0);
	return vec3(clamp(1.0 - e, 0.0, 1.0), 1.0 - abs(e - 1.0), clamp(e - 1.0, 0.0, 1.0));
}

// Palpebra: quota sopra la quale l'occhio è coperto, relativa al centro dell'occhio.
float lid_y(float x, float side, vec3 w) {
	float calm = 0.05;
	float wary = side > 0.0 ? 0.002 : 0.01;
	float angry = 0.012 + 0.5 * x * side;
	return mix(dot(w, vec3(calm, wary, angry)), -0.04, blink);
}

void fragment() {
	vec3 col = skin;
	float rough = 0.55;
	vec3 light = vec3(0.0);
	if (extra.y > 0.5) {
		col = skin * NOSE_TINT;
		rough = 0.5;
	} else if (extra.x > 0.05) {
		vec3 w = weights();
		vec2 f = face;
		for (int i = 0; i < 2; i++) {
			float side = i == 0 ? -1.0 : 1.0;
			vec2 p = f - vec2(side * EYE_X, EYE_Y);
			vec2 r = vec2(0.035, 0.045);
			float eye = (length(p / r) - 1.0) * r.x;
			float ly = lid_y(p.x, side, w);
			// Bianco dell'occhio, pupilla, riflesso.
			vec2 pp = p - look - vec2(0.012 * w.y, -0.004);
			float pupil = fill(length(pp) - 0.019);
			float shine = fill(length(pp - vec2(0.006, 0.007)) - 0.005);
			vec3 e = mix(vec3(0.97), vec3(0.08, 0.07, 0.11), pupil);
			e = mix(e, vec3(1.0), shine);
			float covered = fill(eye) * (1.0 - fill(p.y - ly));
			col = mix(col, e, fill(eye));
			rough = mix(rough, 0.2, fill(eye));
			light += e * GLOW_TINT * glow * fill(eye) * (1.0 - covered);
			// Palpebra del colore della pelle, col bordo scuro.
			col = mix(col, skin * 0.88, covered);
			float edge = fill(eye + 0.002) * fill(abs(p.y - ly) - 0.0025);
			col = mix(col, vec3(0.18, 0.12, 0.12), max(edge, fill(abs(eye) - 0.0018) * (1.0 - covered)));
			// Sopracciglio: dritto e arcuato, uno alzato, a V.
			float tilt = -0.014 * side * w.z;
			vec2 a = vec2(-0.024, tilt - 0.004 * w.x);
			vec2 b = vec2(0.024, -tilt - 0.004 * w.x);
			float by = dot(w, vec3(0.062, side > 0.0 ? 0.08 : 0.052, 0.05));
			vec2 bp = p - vec2(0.0, by);
			float arch = w.x * 0.006 * (1.0 - pow(clamp(bp.x / 0.024, -1.0, 1.0), 2.0));
			float brow_d = seg(bp - vec2(0.0, arch), a, b) - 0.0065;
			col = mix(col, hair, fill(brow_d));
		}
		// Bocca sotto il nasone: sorriso, storta, broncio.
		vec2 m = f - vec2(0.0, 0.085);
		float smile = abs(length(m - vec2(0.0, 0.03)) - 0.038) - 0.004;
		smile = max(max(smile, m.y), abs(m.x) - 0.03);
		float crooked = seg(m, vec2(-0.022, -0.004), vec2(0.018, 0.004)) - 0.004;
		float pout = abs(length(m - vec2(0.0, -0.035)) - 0.034) - 0.005;
		pout = max(max(pout, -m.y - 0.004), abs(m.x) - 0.028);
		float mouth = dot(w, vec3(smile, crooked, pout));
		col = mix(col, vec3(0.35, 0.12, 0.12), fill(mouth));
	}
	ALBEDO = col;
	EMISSION = light;
	ROUGHNESS = rough;
}
