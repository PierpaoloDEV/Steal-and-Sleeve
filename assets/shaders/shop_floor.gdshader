// I pavimenti dei negozi (guida di stile §3 e §5): doghe, piastrelle o moquette disegnate in metri
// nello spazio del pavimento, senza texture. `shift` allinea il disegno tra i pezzi di uno stesso piano.
shader_type spatial;

uniform int pattern : hint_enum("Doghe", "Piastrelle", "Moquette") = 0;
uniform vec3 color_a : source_color = vec3(0.85, 0.63, 0.42);
uniform vec3 color_b : source_color = vec3(0.80, 0.57, 0.36);
uniform vec3 line_color : source_color = vec3(0.45, 0.30, 0.20);
// Larghezza e lunghezza di una doga; di una piastrella; passo del disegno della moquette.
uniform vec2 module = vec2(0.32, 2.4);
uniform float line_width : hint_range(0.0, 0.1) = 0.012;
uniform float roughness : hint_range(0.0, 1.0) = 0.5;
// Mezza stanza: la moquette ha una cornice a questa distanza dai muri. 0 = niente cornice.
uniform vec2 half_room = vec2(0.0);
instance uniform vec2 shift = vec2(0.0);

varying vec2 at;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

// Quanto si è dentro una riga larga `width` a distanza `d` dal suo centro, sfumata di un pixel; da
// lontano la riga svanisce invece di sfarfallare.
float line(float d, float width, float pixel) {
	return (1.0 - smoothstep(width - pixel, width + pixel, d)) * min(1.0, width * 2.0 / max(pixel, 0.0001));
}

void vertex() {
	at = VERTEX.xz + shift;
}

void fragment() {
	vec2 pixel = fwidth(at);
	vec3 color;
	float seam;
	float rough = roughness;
	if (pattern == 0) {
		float row = floor(at.x / module.x);
		float along = at.y / module.y + hash(vec2(row, 3.0));
		vec2 f = vec2(fract(at.x / module.x) * module.x, fract(along) * module.y);
		vec2 d = min(f, module - f);
		color = mix(color_a, color_b, hash(vec2(row, floor(along))));
		seam = max(line(d.x, line_width, pixel.x), line(d.y, line_width, pixel.y));
	} else if (pattern == 1) {
		vec2 cell = floor(at / module);
		vec2 f = fract(at / module) * module;
		vec2 d = min(f, module - f);
		float odd = mod(cell.x + cell.y, 2.0);
		// Lontanissimo gli scacchi diventano il loro colore medio.
		float far = smoothstep(0.3, 0.9, max(pixel.x / module.x, pixel.y / module.y));
		color = mix(mix(color_a, color_b, odd), (color_a + color_b) * 0.5, far);
		seam = max(line(d.x, line_width, pixel.x), line(d.y, line_width, pixel.y));
	} else {
		// Rombi grandi con un puntino in mezzo, e una cornice doppia lungo i muri.
		vec2 f = abs(fract(at / module) - 0.5);
		float diamond = abs(f.x + f.y - 0.5) * module.x * 0.7;
		float dot_ = (f.x + f.y) * module.x * 0.7;
		float soft = max(pixel.x, pixel.y);
		color = mix(color_a, color_b, step(f.x + f.y, 0.5));
		seam = max(line(diamond, line_width, soft), line(dot_, line_width * 3.0, soft)) * 0.8;
		if (half_room.x > 0.0) {
			vec2 edge = half_room - abs(at);
			float border = min(edge.x, edge.y);
			if (border < 0.75) {
				color = color_a * 0.72;
				seam = 0.0;
			}
			seam = max(seam, max(line(abs(border - 0.75), 0.03, soft), line(abs(border - 0.62), 0.012, soft)));
		}
	}
	ALBEDO = mix(color, line_color, seam);
	ROUGHNESS = mix(rough, 0.9, seam);
	SPECULAR = 0.4;
}
