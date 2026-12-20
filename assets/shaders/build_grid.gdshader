// La griglia del retrobottega per terra (SPEC §6.1): compare con un pezzo in mano, intorno alla
// cella mirata, e sfuma allontanandosi. Le righe cadono sui bordi delle celle da 1,5 m, contate
// nello spazio della stanza (origine al centro del muro di mezzo).
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

// Il lato di una cella, in metri.
uniform float cell = 1.5;
// Dove sta il centro del piano nello spazio della stanza (x, z).
uniform vec2 offset = vec2(0.0);
// Il punto mirato nello spazio della stanza (x, z), e fin dove arriva la griglia intorno.
uniform vec2 center = vec2(0.0);
uniform float radius = 4.5;
uniform vec4 line_color : source_color = vec4(0.92, 0.97, 1.0, 0.8);

varying vec2 room;

void vertex() {
	room = VERTEX.xz + offset;
}

void fragment() {
	vec2 g = room / cell;
	vec2 f = abs(fract(g) - 0.5);
	vec2 w = fwidth(g) * 1.6;
	float line = max(smoothstep(0.5 - w.x, 0.5, f.x), smoothstep(0.5 - w.y, 0.5, f.y));
	float fade = 1.0 - smoothstep(radius * 0.55, radius, distance(room, center));
	ALBEDO = line_color.rgb;
	ALPHA = line * line_color.a * fade;
}
