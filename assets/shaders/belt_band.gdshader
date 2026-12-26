shader_type spatial;
// La gomma dei nastri trasportatori (SPEC §6.1, §6.7): zigrinata, con le frecce gialle del verso che
// scorrono insieme alla merce. Le UV dicono dove si è: u di traverso, v lungo il percorso della cella, 0
// dove la merce entra e 1 dove esce. Nelle curve u dice solo da che parte si gira (CURVE da sinistra, il
// doppio da destra) e il resto viene dalla posizione. `travel` sono i secondi della simulazione, uguali per
// tutti i nastri: li aggiorna `MachineView.run_belts`.

uniform vec3 rubber : source_color = vec3(0.2, 0.19, 0.23);
uniform vec3 mark : source_color = vec3(0.95, 0.75, 0.25);
// Quante frecce alla volta: 1 il nastro normale, 2 il veloce, 3 l'express (§10.2, mai solo colore).
uniform int chevrons : hint_range(1, 3) = 1;
// Celle al secondo, come `MachineData.speed`: intera, così `travel` può ripartire da zero senza scatti.
uniform int speed = 1;
uniform float travel = 0.0;

const float WIDTH = 0.58;
const float GROUPS = 2.0;
const float CELL = 1.5;
const float CURVE = 10.0;

varying vec2 spot;

void vertex() {
	spot = VERTEX.xz;
}

void fragment() {
	float x = abs(UV.x - 0.5) * WIDTH;
	float path = UV.y;
	if (UV.x > CURVE * 0.5) {
		// attorno all'angolo davanti, a sinistra o a destra: da un quarto di giro a zero
		vec2 arm = vec2(UV.x > CURVE * 1.5 ? -spot.x : spot.x, spot.y) + CELL * 0.5;
		x = abs(length(arm) - CELL * 0.5);
		path = 1.0 - atan(arm.y, arm.x) / (PI * 0.5);
	}
	float v = path - travel * float(speed);
	float along = (fract(v * GROUPS) - 0.5) * CELL / GROUPS;
	float soft = max(fwidth(path) * CELL, 0.004);
	float ink = 0.0;
	for (int i = 0; i < chevrons; i++) {
		float at = (float(i) - float(chevrons - 1) * 0.5) * 0.17;
		float off = abs(along + x * 0.6 - at - 0.06);
		ink = max(ink, 1.0 - smoothstep(0.034, 0.034 + soft, off));
	}
	ink *= 1.0 - smoothstep(0.24, 0.24 + soft, x);
	float rib = smoothstep(0.0, 0.25, abs(fract(v * 12.0) - 0.5) - 0.1);
	ALBEDO = mix(rubber * mix(0.72, 1.1, rib), mark, ink);
	ROUGHNESS = mix(0.75, 0.5, ink);
}
