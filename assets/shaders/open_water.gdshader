// Il mare e la laguna attorno agli obiettivi: tinta che schiarisce verso riva, macchie di fondale,
// riccioli di schiuma che si muovono piano. In metri nel mondo, senza texture (guida di stile §3).
shader_type spatial;

uniform vec3 deep : source_color = vec3(0.10, 0.42, 0.62);
uniform vec3 shallow : source_color = vec3(0.24, 0.68, 0.78);
uniform vec3 foam : source_color = vec3(0.95, 0.99, 1.0);
// La riva: l'acqua è `shallow` a questa x del mondo e `deep` dopo `reach` metri. Con `ring` > 0 la riva
// è un ovale con quei due raggi attorno a `center`.
uniform float shore = 122.0;
uniform float reach = 60.0;
uniform vec2 center = vec2(160.0, 0.0);
uniform vec2 ring = vec2(0.0);
uniform float crest : hint_range(0.0, 1.0) = 0.8;

varying vec3 at;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

// Ricci corti a mezzaluna, uno per cella, che salgono e scendono a turno.
float curls(vec2 p, float time) {
	vec2 cell = floor(p);
	vec2 f = p - cell - 0.5;
	float seed = hash(cell);
	f += (vec2(hash(cell + 3.1), hash(cell + 9.7)) - 0.5) * 0.45;
	f.x += sin(time * 0.5 + seed * TAU) * 0.08;
	float life = smoothstep(0.15, 0.75, sin(time * 0.6 + seed * TAU));
	float bend = abs(f.y - 0.05 * cos(f.x * 14.0));
	float pixel = fwidth(p.y);
	float width = 0.035 * (1.0 - smoothstep(0.1, 0.3, abs(f.x)));
	return (1.0 - smoothstep(width - pixel, width + pixel, bend)) * step(0.35, seed) * life * clamp(1.4 - pixel * 9.0, 0.0, 1.0);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float away = ring.x > 0.0 ? (length((at.xz - center) / ring) - 1.0) * ring.y : at.x - shore;
	float patches = noise(at.xz * 0.045 + TIME * 0.02) - 0.5;
	float depth = smoothstep(0.0, 1.0, away / reach + patches * 0.45);
	vec3 color = mix(shallow, deep, depth);
	color *= 1.0 + 0.07 * (noise(at.xz * vec2(0.35, 0.8) + vec2(TIME * 0.25, 0.0)) - 0.5);
	float white = curls(at.zx * vec2(0.16, 0.30), TIME) + curls(at.zx * vec2(0.09, 0.17) + 5.3, TIME * 0.8);
	if (ring.x > 0.0) {
		float wash = away - 1.2 - sin(TIME * 0.7 + noise(at.xz * 0.3) * 5.0) * 0.5;
		white += (1.0 - smoothstep(0.12, 0.28, abs(wash))) * 0.9;
	}
	ALBEDO = mix(color, foam, clamp(white * crest, 0.0, 1.0));
	ROUGHNESS = 0.22;
	SPECULAR = 0.35;
}
