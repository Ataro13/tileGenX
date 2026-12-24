# The Tree of Talents, opened with "I". The game waits while it is open.
class_name TalentMenu
extends CanvasLayer

signal learned(id: String)

# where each talent sits on the tree
const PLACES := {"tail": Vector2(480, 400), "roll": Vector2(300, 285), "light": Vector2(660, 285),
	"power": Vector2(480, 235), "heart": Vector2(220, 140), "glow": Vector2(740, 140)}

var talents: Talents
var root := Control.new()
var lines := Control.new()
var buttons := {}
var names := {}
var info := Label.new()
var stars := Label.new()

func _init(owned: Talents) -> void:
	talents = owned
	layer = 5
	visible = false
	var back := TextureRect.new()
	back.texture = load("res://ui/talents.png")
	root.add_child(back)
	lines.draw.connect(_draw_lines)
	root.add_child(lines)
	_label(Vector2(0, 30), 960, 26, "Древо талантов")
	_label(Vector2(0, 66), 960, 16, "").name = "stars"
	stars = root.get_node("stars")
	for id in PLACES:
		var button := Button.new()
		button.icon = load("res://ui/talent_%s.png" % id)
		button.position = PLACES[id] - Vector2(32, 32)
		button.size = Vector2(64, 64)
		button.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		button.pressed.connect(_choose.bind(id))
		button.focus_entered.connect(_describe.bind(id))
		button.mouse_entered.connect(button.grab_focus)
		root.add_child(button)
		buttons[id] = button
		names[id] = _label(PLACES[id] + Vector2(-110, 34), 220, 14, "")
	info = _label(Vector2(130, 456), 700, 16, "")
	_label(Vector2(0, 508), 960, 13, "Стрелки или мышь — выбрать · Enter или клик — открыть · I или Esc — закрыть")
	add_child(root)

func _label(at: Vector2, width: float, font: int, text: String) -> Label:
	var label := Label.new()
	label.position = at
	label.size = Vector2(width, 20)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.add_theme_font_size_override("font_size", font)
	label.add_theme_color_override("font_color", Color("fff4d6"))
	label.add_theme_color_override("font_outline_color", Color("140c24"))
	label.add_theme_constant_override("outline_size", 6)
	label.text = text
	root.add_child(label)
	return label

func _style(fill: Color, border: Color, width := 3) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = fill
	box.border_color = border
	box.set_border_width_all(width)
	box.set_corner_radius_all(14)
	return box

func toggle() -> void:
	visible = not visible
	if visible:
		refresh()
		if buttons.roll.is_inside_tree():
			buttons.roll.grab_focus()

func refresh() -> void:
	stars.text = "Осколки звёзд: %d" % talents.stars
	for id in buttons:
		var talent: Dictionary = Talents.LIST[id]
		var mine := talents.has(id)
		var ready := talents.refusal(id) == ""
		var button: Button = buttons[id]
		var fill := Color("5a3c16") if mine else (Color("17324a") if ready else Color("1c1630"))
		var border := Color("ffd054") if mine else (Color("7fe0ff") if ready else Color("5a5078"))
		button.add_theme_stylebox_override("normal", _style(fill, border))
		button.add_theme_stylebox_override("hover", _style(fill.lightened(0.15), border))
		button.add_theme_stylebox_override("pressed", _style(fill.lightened(0.25), border))
		button.add_theme_stylebox_override("focus", _style(Color(0, 0, 0, 0), Color.WHITE, 4))
		button.modulate = Color.WHITE if mine or ready else Color(0.7, 0.7, 0.78)
		names[id].text = talent.name + ("" if mine else " · %d" % talent.cost)
	lines.queue_redraw()

func _draw_lines() -> void:
	for id in PLACES:
		var parent: String = Talents.LIST[id].needs
		if parent != "":
			lines.draw_line(PLACES[parent], PLACES[id], Color("ffd054") if talents.has(id) else Color("6a5e90"), 5.0)

func _describe(id: String) -> void:
	var why := talents.refusal(id)
	info.text = "%s. %s%s" % [Talents.LIST[id].name, Talents.LIST[id].text, "" if why == "" or talents.has(id) else "  (%s)" % why]

func _choose(id: String) -> void:
	if talents.learn(id):
		refresh()
		learned.emit(id)
	_describe(id)
