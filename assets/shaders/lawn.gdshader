// L'erba dei prati grandi: due verdi a chiazze morbide e le strisce del tosaerba, in metri nel mondo,
// senza texture. Serve a non far sembrare un prato una tavola di plastica (guida di stile §3).
shader_type spatial;

uniform vec3 color_a : source_color = vec3(0.45, 0.64, 0.30);
uniform vec3 color_b : source_color = vec3(0.38, 0.57, 0.27);
uniform vec3 color_c : source_color = vec3(0.55, 0.70, 0.34);
// Larghezza delle strisce del tosaerba; 0 = niente strisce.
uniform float mow = 2.2;
uniform float patch_size = 5.0;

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

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float soft = noise(at.xz / patch_size) * 0.65 + noise(at.xz / patch_size * 3.1 + 7.0) * 0.35;
	vec3 color = mix(color_b, color_a, smoothstep(0.3, 0.7, soft));
	color = mix(color, color_c, smoothstep(0.68, 0.86, soft) * 0.6);
	if (mow > 0.0) {
		float wave = sin((at.x + at.z) * PI / mow);
		float pixel = fwidth(at.x + at.z) * PI / mow;
		color *= 1.0 + 0.05 * clamp(wave / max(pixel, 0.12), -1.0, 1.0) * clamp(1.5 - pixel, 0.0, 1.0);
	}
	ALBEDO = color;
	ROUGHNESS = 0.95;
	SPECULAR = 0.15;
}
