// Piastrelle a scacchi da 50 cm con le fughe.
shader_type spatial;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 t = wp.xz / 0.5;
	vec2 f = fract(t);
	float chk = mod(floor(t.x) + floor(t.y), 2.0);
	vec3 a = pow(vec3(0.93, 0.88, 0.78), vec3(2.2));
	vec3 b = pow(vec3(0.55, 0.72, 0.68), vec3(2.2));
	vec3 c = mix(a, b, chk);
	float g = min(min(f.x, 1.0 - f.x), min(f.y, 1.0 - f.y));
	float grout = 1.0 - smoothstep(0.012, 0.03, g);
	ALBEDO = mix(c, c * 0.55, grout);
	ROUGHNESS = mix(0.3, 0.9, grout);
}
