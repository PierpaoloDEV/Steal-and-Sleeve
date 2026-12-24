// Le carte della piscina: un rettangolo solo, disegnato davanti e dietro. Bordo crema con gli angoli
// tondi, campo del colore dell'istanza e una stella (o una gemma) al centro.
shader_type spatial;
render_mode cull_disabled;

uniform vec3 paper : source_color = vec3(1.0, 0.98, 0.94);
uniform vec3 gold : source_color = vec3(0.98, 0.80, 0.36);

varying vec3 tint;

float star(vec2 p, float size) {
	float a = atan(p.x, p.y);
	float k = abs(fract(a / TAU * 5.0) - 0.5) * 2.0;
	return length(p) - size * mix(0.45, 1.0, k);
}

void vertex() {
	// I colori delle istanze sono in sRGB.
	tint = pow(COLOR.rgb, vec3(2.2));
}

void fragment() {
	vec2 p = (UV - 0.5) * vec2(0.72, 1.0);
	vec2 q = abs(p) - vec2(0.36, 0.5) + 0.06;
	float card = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 0.06;
	if (card > 0.0) {
		discard;
	}
	float pixel = max(fwidth(p.y), 0.002);
	vec3 color = mix(paper, tint, 1.0 - smoothstep(-0.04 - pixel, -0.04 + pixel, card));
	float line = abs(card + 0.1) - 0.008;
	color = mix(color, paper, (1.0 - smoothstep(0.0, pixel, line)) * 0.6);
	float mark = FRONT_FACING ? star(p, 0.21) : (abs(p.x) + abs(p.y) * 0.75 - 0.15);
	color = mix(color, FRONT_FACING ? gold : paper, 1.0 - smoothstep(-pixel, pixel, mark));
	ALBEDO = color;
	ROUGHNESS = 0.45;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
