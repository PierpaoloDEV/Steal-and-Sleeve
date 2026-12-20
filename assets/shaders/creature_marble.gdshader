// Il Museo (SPEC §7.2): la creatura diventa una statua di marmo leggermente tinto con i suoi
// colori (tutta bianca, i mostri si somiglierebbero troppo), con accessori e corna d'oro.
// Niente riflessi veri: il marmo ha venature dal rumore, l'oro un riflesso finto che segue la
// vista. I colori arrivano come per creature.gdshader, dai parametri d'istanza.
// Viene dal prototipo prototypes/set_styles (stone.gdshader).
shader_type spatial;

// 0 marmo, 1 oro.
uniform int kind = 0;
// Quanto il marmo prende il colore del corpo.
uniform float tint_amount : hint_range(0.0, 1.0) = 0.3;

instance uniform vec3 body_color : source_color = vec3(0.77, 0.34, 0.25);

varying vec3 world_position;

float hash(vec3 q) { return fract(sin(dot(q, vec3(127.1, 311.7, 74.7))) * 43758.5453); }

float noise(vec3 q) {
	vec3 i = floor(q);
	vec3 f = fract(q);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	if (kind == 1) {
		vec3 r = reflect(-VIEW, NORMAL);
		float k = 0.5 + 0.5 * sin(r.y * 5.0 + r.x * 2.5);
		ALBEDO = mix(vec3(0.42, 0.2, 0.03), vec3(1.0, 0.72, 0.22), k);
		EMISSION = vec3(1.0, 0.8, 0.4) * pow(k, 6.0) * 0.35;
		METALLIC = 0.6;
		ROUGHNESS = 0.3;
	} else {
		vec3 tint = mix(vec3(0.95, 0.94, 0.9), body_color, tint_amount);
		vec3 p = world_position;
		float n = noise(p * 2.0) + 0.5 * noise(p * 5.0) + 0.25 * noise(p * 11.0);
		float vein = 1.0 - smoothstep(0.0, 0.09, abs(n - 0.87));
		ALBEDO = mix(tint, tint * 0.45, vein * 0.65) * (0.9 + 0.15 * noise(p * 4.0));
		ROUGHNESS = 0.25;
		SPECULAR = 0.6;
	}
}
