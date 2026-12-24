# Lumi's portrait and her hearts in the top left corner.
class_name Hud
extends CanvasLayer

const FULL := preload("res://ui/heart.png")
const EMPTY := preload("res://ui/heart_empty.png")

var hearts: Array[TextureRect] = []
var stars := Label.new()
var light_box := Control.new()
var light_fill := ColorRect.new()
const LIGHT_WIDTH := 120.0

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
	# the light's strength: empties when it is cast and fills up again
	light_box.position = Vector2(84, 74)
	var frame := ColorRect.new()
	frame.color = Color("140c24")
	frame.size = Vector2(LIGHT_WIDTH + 6, 14)
	light_box.add_child(frame)
	var back := ColorRect.new()
	back.color = Color("3a2c58")
	back.position = Vector2(3, 3)
	back.size = Vector2(LIGHT_WIDTH, 8)
	light_box.add_child(back)
	light_fill.color = Color("ffd23c")
	light_fill.position = Vector2(3, 3)
	light_fill.size = Vector2(LIGHT_WIDTH, 8)
	light_box.add_child(light_fill)
	light_box.visible = false
	add_child(light_box)

# share: 0 just cast .. 1 ready
func set_light(share: float, unlocked: bool) -> void:
	light_box.visible = unlocked
	light_fill.size.x = roundf(LIGHT_WIDTH * clampf(share, 0.0, 1.0))
	light_fill.color = Color("ffd23c") if share >= 1.0 else Color("b8902c")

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
