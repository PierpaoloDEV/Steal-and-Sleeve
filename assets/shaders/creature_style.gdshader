// Il filtro degli stili dei set (SPEC §7.2) sulla foto della creatura, a tutto schermo nel
// set fotografico (`CreatureStudio`, nodo StyleFilter): Fumetto, Pixel, Neon e Schizzo sono un
// solo filtro, scelto da `style` (i valori di CardSetData.Style). Il Classico non lo usa; il
// Museo cambia solo i materiali (creature_marble.gdshader). Viene dal prototipo
// prototypes/set_styles. Le superfici più lontane di `far_depth` sono lo sfondo del set: il
// filtro le tratta più leggere, così la creatura resta in primo piano.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, depth_test_disabled, shadows_disabled, fog_disabled;
uniform int style = 0;
uniform float far_depth = 10.0;
uniform vec3 bg0 : source_color;
uniform vec3 bg1 : source_color;
uniform sampler2D scr : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D dep : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D nrm : hint_normal_roughness_texture, filter_nearest, repeat_disable;

void vertex() { POSITION = vec4(VERTEX.xy, 1.0, 1.0); }

vec3 srgb(vec3 c) { return pow(clamp(c, 0.0, 1.0), vec3(1.0 / 2.2)); }
vec3 lin(vec3 c) { return pow(max(c, vec3(0.0)), vec3(2.2)); }
float lum(vec3 c) { return dot(c, vec3(0.3, 0.59, 0.11)); }
vec3 sat(vec3 c, float k) { return clamp(mix(vec3(lum(c)), c, k), 0.0, 1.0); }
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float zd(vec2 uv, mat4 ip) {
	vec4 v = ip * vec4(uv * 2.0 - 1.0, texture(dep, uv).r, 1.0);
	return min(-v.z / v.w, 30.0);
}
vec3 nn(vec2 uv) { return normalize(texture(nrm, uv).xyz * 2.0 - 1.0); }
// bordo: salto di profondità (contorno) o piega tra facce (spigolo)
vec2 edge(vec2 uv, vec2 px, mat4 ip) {
	float d0 = zd(uv, ip); vec3 n0 = nn(uv); float ed = 0.0; float en = 0.0;
	vec2 dirs[4] = {vec2(1, 0), vec2(0, 1), vec2(0.7, 0.7), vec2(0.7, -0.7)};
	for (int i = 0; i < 4; i++) {
		vec2 o = dirs[i] * px; float a = zd(uv + o, ip); float b = zd(uv - o, ip);
		ed = max(ed, abs(a + b - 2.0 * d0));
		if (d0 < 29.0 && a < 29.0 && b < 29.0) en = max(en, 1.0 - min(dot(n0, nn(uv + o)), dot(n0, nn(uv - o))));
	}
	return vec2(ed, en);
}

void fragment() {
	vec2 uv = SCREEN_UV; vec2 vs = VIEWPORT_SIZE; vec2 px = 1.0 / vs; mat4 ip = INV_PROJECTION_MATRIX;
	vec2 q = uv * vs * (896.0 / vs.x); // pixel "standard", uguali per carta normale e Full art
	vec2 sp = px * vs.x / 896.0;
	vec3 c = srgb(texture(scr, uv).rgb);
	float z = zd(uv, ip); bool sky = z > 29.0;
	if (style == 1) {
		float l = lum(c); float m = max(max(c.r, c.g), c.b);
		vec3 base = sat(c / max(m, 0.01), 1.35) * (m > 0.62 ? 1.0 : (m > 0.38 ? 0.8 : 0.55));
		if (m < 0.2) base = c;
		vec2 g = mat2(vec2(0.707, 0.707), vec2(-0.707, 0.707)) * q / 13.0;
		float r = length(fract(g) - 0.5);
		if (sky || z > far_depth) {
			float k = 0.62 - 0.55 * smoothstep(0.1, 0.9, uv.y);
			base = mix(sky ? srgb(bg0) : base, srgb(bg1) * 0.8, smoothstep(k + 0.05, k, r) * 0.75);
		} else base = mix(base, base * 0.55, (1.0 - smoothstep(0.0, 0.07, r - 0.5 * smoothstep(0.75, 0.35, m))) * step(0.2, m));
		vec2 e = edge(uv, sp * 3.2, ip);
		float ink = max(smoothstep(0.10, 0.2, e.x), smoothstep(0.55, 0.8, e.y) * step(z, far_depth));
		c = mix(base, vec3(0.08, 0.05, 0.1), ink);
	} else if (style == 2) {
		float cell = 14.0; vec2 ci = floor(q / cell); vec2 cs = sp * cell; vec2 cu = (ci + 0.5) * cs;
		vec3 a = vec3(0.0);
		for (int i = 0; i < 4; i++) a += texture(scr, cu + cs * 0.22 * vec2(i % 2 == 0 ? -1.0 : 1.0, i < 2 ? -1.0 : 1.0)).rgb * 0.25;
		c = sat(srgb(a), 1.25);
		float b = (mod(ci.x + 2.0 * mod(ci.y, 2.0), 4.0) / 4.0 - 0.375) * 0.16;
		c = floor(clamp(c + b, 0.0, 1.0) * 5.0 + 0.5) / 5.0;
		float d0 = zd(cu, ip); float dm = min(min(zd(cu + vec2(cs.x, 0), ip), zd(cu - vec2(cs.x, 0), ip)), min(zd(cu + vec2(0, cs.y), ip), zd(cu - vec2(0, cs.y), ip)));
		if (d0 - dm > 0.6 && dm < far_depth) c = vec3(0.1, 0.07, 0.15);
	} else if (style == 3) {
		vec2 e = edge(uv, sp * 2.6, ip);
		vec3 m = texture(scr, uv).rgb;
		for (int i = 0; i < 4; i++) { vec3 t = texture(scr, uv + sp * 4.0 * vec2(i % 2 == 0 ? -1.0 : 1.0, i < 2 ? -1.0 : 1.0)).rgb; if (lum(t) > lum(m)) m = t; }
		vec3 h = sat(srgb(m / max(max(m.r, max(m.g, m.b)), 0.02)), 1.5);
		bool far = z > far_depth;
		float line = max(smoothstep(0.08, 0.18, e.x), smoothstep(0.12, 0.35, e.y) * 0.6);
		vec3 fill = sky ? mix(bg1 * 0.25, bg0 * 0.35, 1.0 - uv.y) : texture(scr, uv).rgb * (far ? 0.04 : 0.16);
		c = fill + lin(h) * line * (far ? 0.35 : 2.6);
	} else if (style == 5) {
		vec2 w1 = (vec2(noise(q / 42.0), noise(q / 42.0 + 50.0)) - 0.5) * 9.0 * sp;
		vec2 w2 = (vec2(noise(q / 30.0 + 90.0), noise(q / 30.0 + 20.0)) - 0.5) * 15.0 * sp;
		float g = noise(q * 0.9) * 0.5 + noise(q * 0.35) * 0.5;
		vec3 paper = vec3(0.985, 0.975, 0.94) - 0.035 * noise(q * 0.7);
		vec2 gr = abs(fract(q / 56.0) - 0.5);
		if (max(gr.x, gr.y) > 0.485) paper = mix(paper, vec3(0.62, 0.75, 0.9), 0.55);
		vec3 s = srgb(texture(scr, uv + w2).rgb); float zz = zd(uv + w2, ip);
		float l = lum(s); vec3 out_c = paper;
		float st = noise(vec2(dot(q, vec2(0.6, 0.8)) * 0.28, dot(q, vec2(-0.8, 0.6)) * 0.02)); // tratti di matita colorata
		if (zz < 29.0) out_c = mix(paper, paper * sat(s / max(max(s.r, max(s.g, s.b)), 0.15), 1.25), (zz > far_depth ? 0.3 : 0.85) * smoothstep(0.15, 0.6, st + 0.25 * g));
		float h1 = abs(fract(dot(q + w1 / sp, vec2(0.7, 0.7)) / 11.0) - 0.5); float h2 = abs(fract(dot(q, vec2(0.75, -0.66)) / 12.0) - 0.5);
		if (zz < far_depth) out_c *= 1.0 - 0.5 * (smoothstep(0.2, 0.08, h1) * smoothstep(0.62, 0.42, l) + smoothstep(0.2, 0.08, h2) * smoothstep(0.42, 0.25, l)) * (0.5 + g);
		vec2 e1 = edge(uv + w1, sp * 2.0, ip); vec2 e2 = edge(uv + w2, sp * 1.4, ip);
		float ln = max(max(smoothstep(0.1, 0.2, e1.x), 0.75 * smoothstep(0.1, 0.2, e2.x)), 0.5 * smoothstep(0.25, 0.6, e1.y));
		c = mix(out_c, vec3(0.2, 0.2, 0.23), ln * (zz > far_depth ? 0.45 : 1.0) * (0.55 + 0.6 * g));
	}
	ALBEDO = style == 3 ? c : lin(c);
}
