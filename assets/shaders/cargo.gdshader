// Il carico dei veicoli (SPEC §5.2): il codice schiaccia `Bed/Cargo` in altezza quanto è pieno il veicolo, e
// qui quella misura si rilegge al contrario. Gli scatoloni restano interi e compaiono uno alla volta.
// Le UV le scrive `cargo` in blender/vehicle_kit.py: u il colore, v il turno in cui lo scatolone compare
// (0 il primo, verso 1 l'ultimo); UV2.x la quota del vertice dal fondo del carico, in metri.
shader_type spatial;

const int COLORS = 8;

uniform vec4 colors[COLORS] : source_color;

varying flat vec3 tint;

void vertex() {
	// Il rapporto con la larghezza, così un veicolo rimpicciolito tutto (l'UFO che parte) non conta.
	float fill = length(MODEL_MATRIX[1].xyz) / length(MODEL_MATRIX[0].xyz);
	float middle = UV2.x - VERTEX.y;
	if (UV.y < fill - 0.0001) {
		VERTEX.y = UV2.x / fill - middle;
		NORMAL.y *= fill;
	} else {
		VERTEX = vec3(0.0, -middle, 0.0);
	}
	tint = colors[int(UV.x * float(COLORS))].rgb;
}

void fragment() {
	ALBEDO = tint;
	ROUGHNESS = 0.6;
}
