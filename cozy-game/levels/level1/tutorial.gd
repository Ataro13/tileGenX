# The training hints at the top of the screen: one short line about what to do next.
class_name Tutorial
extends CanvasLayer

var panel := PanelContainer.new()
var words := Label.new()
var flash := ""             # a short message that overrides the hint
var flash_time := 0.0

func _init() -> void:
	var box := StyleBoxFlat.new()
	box.bg_color = Color(0.1, 0.07, 0.2, 0.88)
	box.border_color = Color("e8b054")
	box.set_border_width_all(2)
	box.set_corner_radius_all(10)
	box.set_content_margin_all(8)
	panel.add_theme_stylebox_override("panel", box)
	words.add_theme_font_size_override("font_size", 16)
	words.add_theme_color_override("font_color", Color("fff4d6"))
	panel.add_child(words)
	add_child(panel)

func say(text: String, seconds := 2.0) -> void:
	flash = text
	flash_time = seconds

func show_hint(delta: float, hint: String) -> void:
	flash_time = maxf(0.0, flash_time - delta)
	var text := flash if flash_time > 0.0 else hint
	panel.visible = text != ""
	if words.text != text:
		words.text = text
		panel.size = Vector2.ZERO
	panel.position = Vector2(roundf(480.0 - panel.size.x / 2.0), 92)
