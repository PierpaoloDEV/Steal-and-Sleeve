class_name CityStatue
extends Node3D
## La **Statua** d'oro del giocatore (SPEC §9.8): mezzo metro ad acquisto, senza limite. Fino a 1,5 m è
## una statuetta nel locale, accanto alla Mensola dei trofei; poi sta sul marciapiede davanti alla tua
## porta; dall'8° acquisto è un monumento sulla rotatoria tra il tuo negozio e la Ferramenta.
## Quante volte è stata comprata non cambia mentre sei in città: si costruisce una volta sola.

const STATUE_SCENE := preload("res://scenes/city/visual/statue.tscn")
const PLINTH_SCENE := preload("res://scenes/city/visual/statue_plinth.tscn")
const MONUMENT_SCENE := preload("res://scenes/city/visual/statue_monument.tscn")
## Oltre questa altezza il piedistallo si allarga con la Statua, che sennò sporgerebbe.
const PEDESTAL_FITS := 6.0
## Ma non all'infinito: attorno deve restare la strada per passare.
const PEDESTAL_WIDEST := 2.5

var place := Prestige.StatuePlace.NONE
## La statua, senza basamento; null se non è mai stata comprata.
var figure: Node3D


## Mette la Statua di `prestige` al suo posto: `indoors`, `sidewalk` o `street`.
func setup(prestige: Prestige, indoors: Marker3D, sidewalk: Marker3D, street: Marker3D) -> void:
	place = prestige.statue_place()
	if place == Prestige.StatuePlace.NONE:
		return
	figure = STATUE_SCENE.instantiate()
	figure.name = "Figure"
	var height := prestige.statue_height()
	match place:
		Prestige.StatuePlace.SHOP:
			_stand(indoors, null)
			add_child(figure)
		Prestige.StatuePlace.SIDEWALK:
			var plinth := _stand(sidewalk, PLINTH_SCENE)
			plinth.get_node("StatueSpot").add_child(figure)
		Prestige.StatuePlace.MONUMENT:
			var monument := _stand(street, MONUMENT_SCENE)
			_widen(monument.get_node("Pedestal"), clampf(height / PEDESTAL_FITS, 1.0, PEDESTAL_WIDEST))
			for words: String in ["Words", "WordsBack"]:
				(monument.get_node("Pedestal/" + words) as Label3D).text = tr("STATUE_PLAQUE")
			var spot := monument.get_node("Pedestal/StatueSpot") as Marker3D
			figure.position = spot.position
			monument.add_child(figure)
	figure.scale = Vector3.ONE * height


## Va al segnaposto `at` e ci mette il basamento `scene`, se c'è.
func _stand(at: Marker3D, scene: PackedScene) -> Node3D:
	global_transform = at.global_transform
	if scene == null:
		return self
	var base: Node3D = scene.instantiate()
	base.name = "Base"
	add_child(base)
	return base


## Allarga il piedistallo senza alzarlo. La forma fisica non si scala: se ne fa una più larga.
static func _widen(pedestal: Node3D, by: float) -> void:
	if by <= 1.0:
		return
	var wide := Vector3(by, 1.0, by)
	(pedestal.get_node("Mesh") as Node3D).scale = wide
	for words: String in ["Words", "WordsBack"]:
		(pedestal.get_node(words) as Node3D).position.x *= by
	var shape := pedestal.get_node("Body/Shape") as CollisionShape3D
	var box := (shape.shape as BoxShape3D).duplicate() as BoxShape3D
	box.size *= wide
	shape.shape = box
