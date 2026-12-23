// L'immagine di una Polaroid appesa (SPEC §2.3): si sviluppa dal grigio latteo alla foto, coi colori
// un po' slavati e gli angoli scuri della pellicola istantanea.
shader_type spatial;
render_mode cull_back;

uniform sampler2D photo : source_color, filter_linear_mipmap_anisotropic, hint_default_black;
// 0 appena uscita dalla macchina, 1 sviluppata.
uniform float developed : hint_range(0.0, 1.0) = 0.0;
uniform vec3 blank : source_color = vec3(0.33, 0.35, 0.33);

void fragment() {
	vec3 seen = texture(photo, UV).rgb;
	float grey = dot(seen, vec3(0.3, 0.59, 0.11));
	// prima escono le ombre, poi i colori
	vec3 film = mix(vec3(grey), seen, smoothstep(0.35, 1.0, developed));
	film = mix(film * vec3(1.03, 1.0, 0.94), film, 0.3);
	film *= 1.0 - 0.35 * smoothstep(0.45, 0.75, length(UV - 0.5));
	ALBEDO = mix(blank, film, smoothstep(0.0, 0.7, developed));
	ROUGHNESS = 0.45;
	SPECULAR = 0.3;
}
