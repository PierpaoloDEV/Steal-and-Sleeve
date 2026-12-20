// Le parti delle creature delle carte (guida di stile §7): materiali condivisi colorati con la
// palette del set. Ogni creatura passa i suoi colori come parametri d'istanza
// (set_instance_shader_parameter), così i materiali restano uno per ruolo, condivisi da tutte.
// `slot` dice quale colore prende la superficie; la ruvidità è quella della famiglia (§3).
shader_type spatial;

// 0 corpo, 1 corpo chiaro (pancia), 2 corpo scuro (sopracciglia, interno delle orecchie),
// 3 accento (corna, piedi), 4 pedana, 5 piano della pedana, 6 sfondo del set (muri, cielo),
// 7 sfondo scuro (pavimenti, ombre dello sfondo).
uniform int slot = 0;
uniform float roughness_value : hint_range(0.0, 1.0) = 0.55;
uniform float clearcoat_value : hint_range(0.0, 1.0) = 0.0;

instance uniform vec3 body_color : source_color = vec3(0.77, 0.34, 0.25);
instance uniform vec3 accent_color : source_color = vec3(0.85, 0.64, 0.25);
instance uniform vec3 stage_color : source_color = vec3(0.85, 0.56, 0.42);
instance uniform vec3 backdrop_color : source_color = vec3(0.92, 0.71, 0.55);

void fragment() {
	vec3 color = body_color;
	if (slot == 1) {
		color = mix(body_color, vec3(1.0), 0.45);
	} else if (slot == 2) {
		color = body_color * 0.45;
	} else if (slot == 3) {
		color = accent_color;
	} else if (slot == 4) {
		color = stage_color;
	} else if (slot == 5) {
		color = mix(stage_color, vec3(1.0), 0.3);
	} else if (slot == 6) {
		color = backdrop_color;
	} else if (slot == 7) {
		color = mix(backdrop_color, stage_color, 0.5) * 0.8;
	}
	ALBEDO = color;
	ROUGHNESS = roughness_value;
	CLEARCOAT = clearcoat_value;
	CLEARCOAT_ROUGHNESS = 0.4;
}
