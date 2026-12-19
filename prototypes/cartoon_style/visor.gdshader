// Visiera scura e lucida con gli occhi luminosi disegnati (SDF), niente texture.
shader_type spatial;

uniform int expression = 0; // 0 tranquillo, 1 sospettoso, 2 arrabbiato
uniform vec3 eye_color : source_color = vec3(0.45, 0.95, 1.0);
uniform float energy = 5.0;
uniform float blink = 0.0;
uniform vec2 look = vec2(0.0); // spostamento delle pupille in metri
const vec2 SIZE = vec2(0.40, 0.15); // metri coperti dalle UV

float eye(vec2 p, float side) {
	vec2 r = vec2(0.03, 0.04);
	float d = (length(p / r) - 1.0) * r.x;
	float lid = -1.0;
	if (expression == 1) {
		lid = p.y - (side > 0.0 ? -0.002 : 0.012); // un occhio più chiuso
	} else if (expression == 2) {
		lid = p.y - (0.008 + 0.55 * p.x * side); // sopracciglia a V
	}
	float shut = p.y - mix(0.05, -0.045, blink);
	return max(d, max(lid, shut));
}

void fragment() {
	vec2 uv = vec2(UV.x, 1.0 - UV.y);
	vec2 p = (uv - 0.5) * SIZE - look;
	p.y -= 0.005;
	float d = min(eye(p - vec2(-0.075, 0.0), -1.0), eye(p - vec2(0.075, 0.0), 1.0));
	float aa = fwidth(d);
	float m = 1.0 - smoothstep(-aa, aa, d);
	float halo = exp(-max(d, 0.0) * 120.0) * 0.25;
	ALBEDO = vec3(0.012, 0.015, 0.03);
	ROUGHNESS = 0.1;
	METALLIC = 0.2;
	SPECULAR = 0.8;
	EMISSION = eye_color * energy * (m + halo);
}
