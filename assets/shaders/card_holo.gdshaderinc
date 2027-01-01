// L'olografica (SPEC §7.2): riflessi arcobaleno e brillantini che si muovono inclinando la
// carta, solo sull'illustrazione, così il colore della rarità resta leggibile. Sulle zone
// scure il riflesso aggiunge luce, su quelle chiare le colora (sul bianco sommare luce non si
// vedrebbe). `area` è la zona dell'illustrazione in UV (posizione, dimensione: la dà
// CardFace.art_area); `fade`, solo per le Full art, sfuma i riflessi verso il fondo della
// zona e verso la colonna a sinistra con tipo, stelle, Attacco e Difesa. `badge` è il cerchio
// (centro e raggio, in pixel della carta) della stella dell'Attacco, che sporge sull'illustrazione
// e deve tenere il suo colore.
vec4 card_holo(vec4 base, vec2 uv, float holo, float tilt, float time, vec4 area, float fade, vec3 badge) {
	vec2 inside = (uv - area.xy) / area.zw;
	if (holo < 0.5 || any(lessThan(inside, vec2(0.0))) || any(greaterThan(inside, vec2(1.0)))) {
		return base;
	}
	float p = uv.x * 1.4 + uv.y * 0.9 + tilt * 2.0 + time * 0.12;
	vec3 rainbow = 0.5 + 0.5 * cos(6.2831 * (p + vec3(0.0, 0.33, 0.67)));
	float band = pow(0.5 + 0.5 * sin(6.2831 * (uv.x * 0.8 - uv.y * 0.6 + tilt * 1.5 + time * 0.15)), 4.0);
	vec2 cell = floor(uv * vec2(34.0, 48.0));
	float h = fract(sin(dot(cell, vec2(12.99, 78.23))) * 43758.5);
	float sparkle = step(0.93, h) * pow(0.5 + 0.5 * sin(time * 2.0 + h * 90.0 + tilt * 20.0), 6.0);
	float keep = fade > 0.0 ? (1.0 - smoothstep(1.0 - fade, 1.0, inside.y)) * smoothstep(0.2, 0.3, inside.x) : 1.0;
	keep *= smoothstep(badge.z, badge.z + 6.0, distance(uv * vec2(512.0, 716.0), badge.xy));
	float lum = dot(base.rgb, vec3(0.3, 0.6, 0.1));
	vec3 light = 1.0 - (1.0 - base.rgb) * (1.0 - rainbow * 0.55);
	vec3 tint = base.rgb * mix(vec3(1.0), rainbow, 0.5);
	base.rgb = mix(base.rgb, mix(light, tint, smoothstep(0.55, 0.9, lum)) + sparkle * 0.7, (0.35 + 0.5 * band) * keep);
	return base;
}
