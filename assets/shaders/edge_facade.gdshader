// Le facciate delle schiere ai bordi della città (nodo `Edges`): case larghe `house` metri disegnate sul
// muro liscio della scatola, con zoccolo, cornici, portoni, garage e finestre con gli scuri, come il kit
// delle palazzine. Si vedono solo da lontano, per questo sono un disegno e non triangoli (guida §3).
// Le coordinate sono quelle della scatola: le case partono dal suo centro, come i tetti di
// blender/models/edges.py.
shader_type spatial;

uniform float house = 10.0;
// Metà altezza della scatola e altezza di un piano.
uniform float half_height = 4.5;
uniform float storey = 3.0;
uniform vec3 wall_a : source_color = vec3(0.93, 0.87, 0.76);
uniform vec3 wall_b : source_color = vec3(0.88, 0.70, 0.45);
uniform vec3 wall_c : source_color = vec3(0.86, 0.66, 0.60);
uniform vec3 wall_d : source_color = vec3(0.93, 0.92, 0.90);
uniform vec3 accent_a : source_color = vec3(0.25, 0.42, 0.32);
uniform vec3 accent_b : source_color = vec3(0.42, 0.28, 0.18);
uniform vec3 accent_c : source_color = vec3(0.72, 0.36, 0.25);
uniform vec3 trim : source_color = vec3(0.95, 0.92, 0.86);
uniform vec3 plinth : source_color = vec3(0.62, 0.60, 0.60);
uniform vec3 pane : source_color = vec3(0.34, 0.48, 0.58);
uniform vec3 top : source_color = vec3(0.70, 0.66, 0.62);

varying vec3 at;
varying vec3 facing;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

// 1 dentro il rettangolo con centro `c` e mezzi lati `h`, col bordo morbido di un pixel.
float inside(vec2 p, vec2 c, vec2 h, vec2 pixel) {
	vec2 d = (h - abs(p - c)) / max(pixel, vec2(0.0001)) + 0.5;
	return clamp(d.x, 0.0, 1.0) * clamp(d.y, 0.0, 1.0);
}

void vertex() {
	at = VERTEX;
	facing = NORMAL;
}

void fragment() {
	vec2 p = vec2(abs(facing.x) > 0.5 ? at.z : at.x, at.y + half_height);
	vec2 pixel = fwidth(p);
	float number = floor(p.x / house);
	float side = dot(facing, vec3(1.0, 0.0, 3.0));
	float pick = hash(vec2(number, side));
	vec3 wall = pick < 0.25 ? wall_a : pick < 0.5 ? wall_b : pick < 0.75 ? wall_c : wall_d;
	float pick_accent = hash(vec2(number + 0.5, side + 2.0));
	vec3 accent = pick_accent < 0.34 ? accent_a : pick_accent < 0.67 ? accent_b : accent_c;
	float x = p.x - (number + 0.5) * house;
	vec3 color = wall;

	// Lesene ai lati della casa, marcapiani e cornicione.
	color = mix(color, trim, 1.0 - inside(vec2(x, 0.0), vec2(0.0), vec2(house * 0.5 - 0.16, 1.0), vec2(pixel.x, 1.0)));
	float level = floor(p.y / storey);
	float y = p.y - level * storey;
	if (level > 0.5) {
		color = mix(color, trim, inside(vec2(0.0, y), vec2(0.0, 0.0), vec2(1.0, 0.11), vec2(1.0, pixel.y)));
	}
	color = mix(color, trim, inside(vec2(0.0, p.y), vec2(0.0, half_height * 2.0), vec2(1.0, 0.24), vec2(1.0, pixel.y)));

	// Tre campate per casa: sopra le finestre con gli scuri, a terra portone, garage e finestra.
	float bay = clamp(floor((x + house * 0.5) / (house / 3.0)), 0.0, 2.0);
	vec2 q = vec2(x - (bay - 1.0) * house / 3.0 * 0.94, y);
	float shift = floor(pick * 2.99);
	float kind = mod(bay + shift, 3.0);
	float glossy = 0.0;
	if (level > 0.5 || kind > 1.5) {
		vec2 c = vec2(0.0, 1.6);
		float open = step(0.3, hash(vec2(number * 3.0 + bay, level + side * 5.0)));
		color = mix(color, accent, inside(q, c, vec2(mix(0.66, 1.16, open), 0.8), pixel));
		float slats = 0.9 + 0.1 * step(0.5, fract(q.y * 5.0));
		color *= mix(1.0, slats, inside(q, c, vec2(1.16, 0.8), pixel) * step(0.62, abs(q.x)) * clamp(1.0 - pixel.y * 6.0, 0.0, 1.0));
		color = mix(color, trim, inside(q, c, vec2(0.64, 0.86), pixel));
		float glass = inside(q, c, vec2(0.5, 0.72), pixel) * (1.0 - inside(q, c, vec2(0.04, 0.8), pixel)) * (1.0 - inside(q, c + vec2(0.0, 0.16), vec2(0.6, 0.04), pixel));
		color = mix(color, mix(pane, pane * 1.35, clamp((q.y - 0.9) / 1.4, 0.0, 1.0)), glass);
		color = mix(color, trim * 0.94, inside(q, vec2(0.0, 0.68), vec2(0.8, 0.09), pixel));
		glossy = glass;
	} else if (kind < 0.5) {
		color = mix(color, trim, inside(q, vec2(0.0, 1.2), vec2(0.74, 1.36), pixel));
		color = mix(color, accent, inside(q, vec2(0.0, 1.05), vec2(0.56, 1.1), pixel));
		color = mix(color, pane, inside(q, vec2(0.0, 2.3), vec2(0.56, 0.13), pixel));
	} else {
		color = mix(color, accent, inside(q, vec2(0.0, 1.2), vec2(1.38, 1.36), pixel));
		float ribs = 1.0 - 0.13 * step(0.82, fract(q.y * 2.6)) * clamp(1.0 - pixel.y * 3.0, 0.0, 1.0);
		color = mix(color, trim * 0.92 * ribs, inside(q, vec2(0.0, 1.13), vec2(1.2, 1.18), pixel));
	}
	color = mix(color, plinth, inside(vec2(0.0, p.y), vec2(0.0, 0.0), vec2(1.0, 0.42), vec2(1.0, pixel.y)) * step(kind, 1.5 + level) * step(1.0, level + abs(q.x) * (kind < 0.5 ? 1.36 : kind < 1.5 ? 0.73 : 99.0)));
	if (abs(facing.y) > 0.5) {
		color = top;
	}
	ALBEDO = color;
	ROUGHNESS = mix(0.85, 0.25, glossy);
	SPECULAR = 0.3;
}
