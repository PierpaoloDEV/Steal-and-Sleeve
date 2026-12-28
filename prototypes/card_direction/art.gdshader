shader_type canvas_item;
// PROTOTIPO (#221): lo sfondo dell'illustrazione, sfocato, virato e con i raggi delle Leggendarie.
uniform float blur = 2.0;
uniform vec4 tint : source_color = vec4(1.0);
uniform float tint_amount = 0.0;
uniform float rays = 0.0;
uniform float vignette = 0.5;
uniform vec2 center = vec2(0.5, 0.55);
uniform float aspect = 1.0;
void fragment() {
	vec3 c = vec3(0.0);
	for (int i = 0; i < 8; i++) {
		float a = float(i) * 0.785398;
		c += textureLod(TEXTURE, UV + vec2(cos(a), sin(a)) * 0.0016 * exp2(blur), blur).rgb;
	}
	c /= 8.0;
	float l = dot(c, vec3(0.3, 0.59, 0.11));
	c = mix(vec3(l), c, 1.35);
	vec3 duo = mix(tint.rgb * 0.16, mix(tint.rgb, vec3(1.0, 0.98, 0.9), 0.45), smoothstep(0.12, 0.85, l));
	c = mix(c, duo, tint_amount);
	vec2 d = (UV - center) * vec2(1.0, aspect);
	float r = length(d);
	float ang = atan(d.y, d.x);
	float ray = smoothstep(-0.12, 0.12, sin(ang * 11.0 + 0.6)) * 0.75 + 0.25 * smoothstep(0.0, 0.3, sin(ang * 23.0));
	c += rays * mix(tint.rgb, vec3(1.0, 0.95, 0.75), 0.5) * (ray * smoothstep(0.75, 0.1, r) * 0.6 + smoothstep(0.42, 0.0, r) * 0.7);
	c *= 1.0 - vignette * smoothstep(0.3, 0.85, r);
	COLOR = vec4(c, 1.0);
}
