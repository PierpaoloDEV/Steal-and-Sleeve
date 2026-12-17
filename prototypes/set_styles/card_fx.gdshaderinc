// Olografica: somma luce sulle zone scure, colora quelle chiare (sul bianco sommare luce non si vedrebbe).
vec4 card_fx(sampler2D tex, vec2 uv, float holo, float err, float tilt, float time, vec4 area) {
	vec4 b = texture(tex, uv);
	if (holo > 0.5 && uv.x > area.x && uv.y > area.y && uv.x < area.z && uv.y < area.w) {
		float p = uv.x * 1.4 + uv.y * 0.9 + tilt * 2.0 + time * 0.12;
		vec3 rb = 0.5 + 0.5 * cos(6.2831 * (p + vec3(0.0, 0.33, 0.67)));
		float band = pow(0.5 + 0.5 * sin(6.2831 * (uv.x * 0.8 - uv.y * 0.6 + tilt * 1.5 + time * 0.15)), 4.0);
		vec2 cell = floor(uv * vec2(34.0, 48.0));
		float h = fract(sin(dot(cell, vec2(12.99, 78.23))) * 43758.5);
		float sp = step(0.93, h) * pow(0.5 + 0.5 * sin(time * 2.0 + h * 90.0 + tilt * 20.0), 6.0);
		float keep = area.w > 0.99 ? 1.0 - smoothstep(0.56, 0.68, uv.y) : 1.0; // Full art: niente riflessi su stelle e numeri
		float lum = dot(b.rgb, vec3(0.3, 0.6, 0.1));
		vec3 light = 1.0 - (1.0 - b.rgb) * (1.0 - rb * 0.55);
		vec3 tint = b.rgb * mix(vec3(1.0), rb, 0.5);
		b.rgb = mix(b.rgb, mix(light, tint, smoothstep(0.55, 0.9, lum)) + sp * 0.7, (0.35 + 0.5 * band) * keep);
	}
	vec2 d = abs((uv - 0.5) * vec2(512.0, 716.0)) - vec2(256.0, 358.0) + 30.0;
	b.a *= 1.0 - smoothstep(29.0, 30.5, length(max(d, vec2(0.0))));
	return b;
}
