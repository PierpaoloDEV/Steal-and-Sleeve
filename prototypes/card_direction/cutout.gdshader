shader_type canvas_item;
// PROTOTIPO (#221): la creatura ritagliata, con contorno scuro e colori piu pieni.
uniform vec4 line : source_color = vec4(0.1, 0.07, 0.13, 1.0);
uniform vec4 halo : source_color = vec4(1.0, 0.9, 0.5, 0.0);
uniform float px = 3.0;
uniform float saturation = 1.35;
float ring(sampler2D t, vec2 uv, vec2 s, float w) {
	float m = 0.0;
	for (int i = 0; i < 20; i++) {
		float a = float(i) * 0.314159;
		m = max(m, texture(t, uv + vec2(cos(a), sin(a)) * s * w).a);
	}
	return m;
}
void fragment() {
	vec4 t = texture(TEXTURE, UV);
	vec3 c = t.a > 0.001 ? t.rgb / mix(1.0, t.a, 0.0) : vec3(0.0);
	float l = dot(c, vec3(0.3, 0.59, 0.11));
	c = mix(vec3(l), c, saturation);
	c = mix(c, c * c * (3.0 - 2.0 * c), 0.55);
	float o = ring(TEXTURE, UV, TEXTURE_PIXEL_SIZE, px);
	float h = 0.0;
	for (int i = 1; i <= 5; i++) { h += ring(TEXTURE, UV, TEXTURE_PIXEL_SIZE, px + float(i) * 5.0) / 5.0; }
	vec4 outc = vec4(halo.rgb, h * halo.a);
	outc = mix(outc, vec4(line.rgb, 1.0), o);
	COLOR = mix(outc, vec4(c, 1.0), t.a);
}
