// PROTOTIPO USA E GETTA. Museo: marmo tinto (kind 0) e oro (kind 1), senza riflessi veri.
shader_type spatial;
uniform vec3 tint : source_color = vec3(1.0);
uniform float kind = 0.0;
varying vec3 p;
float hash(vec3 q) { return fract(sin(dot(q, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float noise(vec3 q) {
	vec3 i = floor(q); vec3 f = fract(q); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
void vertex() { p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	if (kind > 0.5) {
		vec3 r = reflect(-VIEW, NORMAL);
		float k = 0.5 + 0.5 * sin(r.y * 5.0 + r.x * 2.5);
		ALBEDO = mix(vec3(0.42, 0.2, 0.03), vec3(1.0, 0.72, 0.22), k);
		EMISSION = vec3(1.0, 0.8, 0.4) * pow(k, 6.0) * 0.35;
		ROUGHNESS = 0.3;
	} else {
		float n = noise(p * 2.0) + 0.5 * noise(p * 5.0) + 0.25 * noise(p * 11.0);
		float v = 1.0 - smoothstep(0.0, 0.09, abs(n - 0.87));
		ALBEDO = mix(tint, tint * 0.45, v * 0.65) * (0.9 + 0.15 * noise(p * 4.0));
		ROUGHNESS = 0.25; SPECULAR = 0.6;
	}
}
