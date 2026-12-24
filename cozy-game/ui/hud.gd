# Lumi's portrait and her hearts in the top left corner.
class_name Hud
extends CanvasLayer

const FULL := preload("res://ui/heart.png")
const EMPTY := preload("res://ui/heart_empty.png")

var hearts: Array[TextureRect] = []
var stars := Label.new()

func _init(max_health := 3) -> void:
	var portrait := TextureRect.new()
	portrait.texture = load("res://ui/portrait.png")
	portrait.position = Vector2(12, 12)
	add_child(portrait)
	for i in max_health:
		add_heart()
	var shard := TextureRect.new()
	shard.texture = load("res://levels/level1/training/star.png")
	shard.position = Vector2(84, 48)
	add_child(shard)
	stars.position = Vector2(112, 49)
	stars.add_theme_font_size_override("font_size", 16)
	stars.add_theme_color_override("font_outline_color", Color("140c24"))
	stars.add_theme_constant_override("outline_size", 6)
	stars.text = "0"
	add_child(stars)

func add_heart() -> void:
	var heart := TextureRect.new()
	heart.texture = FULL
	heart.position = Vector2(84 + hearts.size() * 30, 20)
	add_child(heart)
	hearts.append(heart)

func set_stars(value: int) -> void:
	stars.text = str(value)

func set_health(value: int) -> void:
	for i in hearts.size():
		hearts[i].texture = FULL if i < value else EMPTY
