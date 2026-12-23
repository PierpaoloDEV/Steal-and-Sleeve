// I capelli dei personaggi: il colore è un parametro d'istanza, come il tono della pelle, così il
// materiale `hair` resta uno solo per tutti. L'indice è quello di `hair` in skin.gdshader.
shader_type spatial;

instance uniform vec3 hair : source_color, instance_index(1) = vec3(0.25, 0.16, 0.12);

void fragment() {
	ALBEDO = hair;
	ROUGHNESS = 0.7;
}
