# Lumi's portrait and her hearts in the top left corner.
class_name Hud
extends CanvasLayer

const FULL := preload("res://ui/heart.png")
const EMPTY := preload("res://ui/heart_empty.png")

var hearts: Array[TextureRect] = []

func _init(max_health := 3) -> void:
	var portrait := TextureRect.new()
	portrait.texture = load("res://ui/portrait.png")
	portrait.position = Vector2(12, 12)
	add_child(portrait)
	for i in max_health:
		var heart := TextureRect.new()
		heart.texture = FULL
		heart.position = Vector2(84 + i * 30, 20)
		add_child(heart)
		hearts.append(heart)

func set_health(value: int) -> void:
	for i in hearts.size():
		hearts[i].texture = FULL if i < value else EMPTY
