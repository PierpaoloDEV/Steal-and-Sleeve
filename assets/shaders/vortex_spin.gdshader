// I pezzi pieni dei vortici (SPEC §3.8 B): nastri, polvere, schiuma, sassi. Girano attorno all'asse e
// hanno due toni netti, chiaro sopra e scuro sotto, senza prendere la luce della stanza.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://assets/shaders/vortex_sway.gdshaderinc"
uniform vec4 light : source_color = vec4(1.0);
uniform vec4 shade : source_color = vec4(0.7, 0.7, 0.8, 1.0);
uniform float speed = 6.0;
// 1 per i nastri della Tromba d'aria, che si piegano con lei.
uniform float swaying = 0.0;
uniform float glow = 1.0;

varying float up;

void vertex() {
	VERTEX = spin(VERTEX, TIME * speed);
	VERTEX = mix(VERTEX, sway(VERTEX, TIME), swaying);
	up = spin(NORMAL, TIME * speed).y;
}

void fragment() {
	// I nastri si leggono dalla larghezza (UV.x): cuore chiaro, orlo scuro.
	float lit = swaying > 0.5 ? step(0.22, UV.x) : smoothstep(-0.05, 0.05, up);
	ALBEDO = mix(shade.rgb, light.rgb, lit) * glow;
}
