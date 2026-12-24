# The speech box of the owl: his face, his name and the words appearing one by one.
class_name Dialog
extends CanvasLayer

var panel := Panel.new()
var words := Label.new()
var lines: Array = []
var line := 0
var shown := 0.0

func _init() -> void:
	layer = 3
	var box := StyleBoxFlat.new()
	box.bg_color = Color(0.1, 0.07, 0.2, 0.95)
	box.border_color = Color("e8b054")
	box.set_border_width_all(3)
	box.set_corner_radius_all(12)
	panel.add_theme_stylebox_override("panel", box)
	panel.position = Vector2(200, 92)
	panel.size = Vector2(640, 104)
	var face := TextureRect.new()
	face.texture = load("res://ui/owl_portrait.png")
	face.position = Vector2(12, 20)
	panel.add_child(face)
	_label(Vector2(92, 8), 15, Color("ffd054"), "Мудрый Совун")
	_label(Vector2(350, 82), 11, Color("a89cc8"), "Пробел / клик — дальше · Esc — пропустить")
	words.position = Vector2(92, 30)
	words.size = Vector2(532, 52)
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.add_theme_font_size_override("font_size", 16)
	words.add_theme_color_override("font_color", Color("fff4d6"))
	panel.add_child(words)
	add_child(panel)
	visible = false

func _label(at: Vector2, font: int, colour: Color, text: String) -> void:
	var label := Label.new()
	label.position = at
	label.add_theme_font_size_override("font_size", font)
	label.add_theme_color_override("font_color", colour)
	label.text = text
	panel.add_child(label)

func start(new_lines: Array) -> void:
	lines = new_lines
	line = 0
	visible = true
	_show()

func _show() -> void:
	shown = 0.0
	words.text = lines[line]
	words.visible_characters = 0

func typing() -> bool:
	return visible and words.visible_characters < words.text.length()

# false when there is nothing more to say
func advance() -> bool:
	if typing():
		shown = words.text.length()
		words.visible_characters = words.text.length()
		return true
	if line + 1 < lines.size():
		line += 1
		_show()
		return true
	visible = false
	return false

func step(delta: float) -> void:
	if visible:
		shown = minf(words.text.length(), shown + delta * 40.0)
		words.visible_characters = int(shown)
