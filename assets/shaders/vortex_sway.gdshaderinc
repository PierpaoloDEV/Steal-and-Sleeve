// Come si piega la Tromba d'aria: uguale per il velo e per i nastri, così restano insieme.

vec3 sway(vec3 at, float time) {
	float bend = at.y * at.y * 0.035;
	return at + vec3(sin(time * 2.6 + at.y * 1.7) * bend, 0.0, cos(time * 2.1 + at.y * 1.4) * bend);
}

// Gira `at` attorno all'asse verticale.
vec3 spin(vec3 at, float angle) {
	float c = cos(angle);
	float s = sin(angle);
	return vec3(at.x * c - at.z * s, at.y, at.x * s + at.z * c);
}
