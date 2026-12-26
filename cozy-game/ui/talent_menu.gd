# The Tree of Talents, opened with "I". The game waits while it is open.
class_name TalentMenu
extends CanvasLayer

signal learned(id: String)

# where each talent hangs on the Tree
const PLACES := {"tail": Vector2(480, 396), "roll": Vector2(360, 298), "double": Vector2(612, 396), "light": Vector2(530, 214),
	"power": Vector2(626, 310), "heart": Vector2(236, 204), "glow": Vector2(682, 134)}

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
	lines.draw.connect(_draw_vines)
	root.add_child(lines)
	_plank(Rect2(330, 14, 300, 74))
	_label(Vector2(330, 20), 300, 26, "Древо талантов")
	var shard := TextureRect.new()
	shard.texture = load("res://levels/level1/training/star.png")
	shard.position = Vector2(394, 56)
	root.add_child(shard)
	stars = _label(Vector2(418, 58), 170, 16, "")
	for id in PLACES:
		var button := Button.new()
		button.position = PLACES[id] - Vector2(40, 40)
		button.size = Vector2(80, 80)
		for style in ["normal", "hover", "pressed", "focus", "disabled"]:
			button.add_theme_stylebox_override(style, StyleBoxEmpty.new())
		var ring := TextureRect.new()
		ring.name = "ring"
		ring.mouse_filter = Control.MOUSE_FILTER_IGNORE
		button.add_child(ring)
		var icon := TextureRect.new()
		icon.name = "icon"
		icon.texture = load("res://ui/talent_%s.png" % id)
		icon.position = (Vector2(80, 80) - icon.texture.get_size()) / 2.0
		icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		button.add_child(icon)
		if Talents.LIST[id].level > talents.level:
			var lock := TextureRect.new()
			lock.texture = load("res://ui/lock.png")
			lock.position = Vector2(42, 40)
			lock.mouse_filter = Control.MOUSE_FILTER_IGNORE
			button.add_child(lock)
		button.pressed.connect(_choose.bind(id))
		button.focus_entered.connect(_describe.bind(id))
		button.mouse_entered.connect(button.grab_focus)
		button.draw.connect(_draw_focus.bind(button))
		button.focus_entered.connect(button.queue_redraw)
		button.focus_exited.connect(button.queue_redraw)
		root.add_child(button)
		buttons[id] = button
		names[id] = _label(PLACES[id] + Vector2(-100, 38), 200, 14, "")
	_plank(Rect2(150, 462, 660, 62))
	info = _label(Vector2(166, 470), 628, 15, "")
	_label(Vector2(150, 502), 660, 11, "Стрелки или мышь — выбрать · Enter или клик — открыть · I или Esc — закрыть")
	add_child(root)

func _plank(rect: Rect2) -> void:
	var box := StyleBoxFlat.new()
	box.bg_color = Color(0.24, 0.13, 0.1, 0.94)
	box.border_color = Color("c8843c")
	box.set_border_width_all(3)
	box.set_corner_radius_all(14)
	box.shadow_color = Color(0, 0, 0, 0.45)
	box.shadow_size = 6
	var plank := Panel.new()
	plank.add_theme_stylebox_override("panel", box)
	plank.position = rect.position
	plank.size = rect.size
	root.add_child(plank)

func _label(at: Vector2, width: float, font: int, text: String) -> Label:
	var label := Label.new()
	label.position = at
	label.size = Vector2(width, 20)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.add_theme_font_size_override("font_size", font)
	label.add_theme_color_override("font_color", Color("fff4d6"))
	label.add_theme_color_override("font_outline_color", Color("24101c"))
	label.add_theme_constant_override("outline_size", 6)
	label.text = text
	root.add_child(label)
	return label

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
		button.get_node("ring").texture = load("res://ui/slot_%s.png" % ("owned" if mine else ("ready" if ready else "locked")))
		button.get_node("icon").modulate = Color.WHITE if mine or ready else Color(0.55, 0.52, 0.68)
		var tag := ""
		if not mine:
			tag = " · уровень %d" % talent.level if talent.level > talents.level else " · %d ★" % talent.cost
		names[id].text = talent.name + tag
	lines.queue_redraw()

# living branches between a talent and the one it grows from
func _draw_vines() -> void:
	for id in PLACES:
		var parent: String = Talents.LIST[id].needs
		if parent == "":
			continue
		var a: Vector2 = PLACES[parent]
		var b: Vector2 = PLACES[id]
		var bend := (b - a).orthogonal().normalized() * 18.0
		var points := PackedVector2Array()
		for i in 21:
			var t := i / 20.0
			points.append(a.lerp(b, t) + bend * sin(t * PI))
		var alive := talents.has(id)
		lines.draw_polyline(points, Color("24101c"), 12.0)
		lines.draw_polyline(points, Color("ffd054") if alive else Color("8a5a34"), 6.0)
		for i in [5, 9, 13, 16]:
			var side := 1.0 if i % 2 else -1.0
			var at := points[i] + bend.normalized() * side * 8.0
			lines.draw_rect(Rect2(at - Vector2(5, 3), Vector2(10, 7)), Color("24101c"))
			lines.draw_rect(Rect2(at - Vector2(3, 2), Vector2(7, 4)), Color("a8dc48") if alive else Color("6e8c3c"))

func _draw_focus(button: Button) -> void:
	if button.has_focus():
		button.draw_arc(Vector2(40, 40), 43.0, 0.0, TAU, 40, Color.WHITE, 3.0)

func _describe(id: String) -> void:
	var why := talents.refusal(id)
	info.text = "%s. %s%s" % [Talents.LIST[id].name, Talents.LIST[id].text, "" if why == "" or talents.has(id) else "  (%s)" % why]

func _choose(id: String) -> void:
	if talents.learn(id):
		refresh()
		learned.emit(id)
	_describe(id)
