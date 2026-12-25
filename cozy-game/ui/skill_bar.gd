# The skill icons in the bottom left corner, each with its key, and the Tree on "I".
class_name SkillBar
extends Control

const SLOTS := [["tail", "J"], ["roll", "Shift"], ["double", "Space"], ["light", "E"], ["tree", "I"]]

var talents: Talents
var slots := {}
var time := 0.0
var shaking := {}

func _init(owned: Talents) -> void:
	talents = owned
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	for i in SLOTS.size():
		var id: String = SLOTS[i][0]
		var slot := Control.new()
		slot.position = _place(i)
		add_child(slot)
		var ring := TextureRect.new()
		ring.name = "ring"
		slot.add_child(ring)
		var icon := TextureRect.new()
		icon.name = "icon"
		icon.texture = load("res://ui/talent_%s.png" % id)
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.size = Vector2(34, 34)
		icon.position = Vector2(9, 9)
		slot.add_child(icon)
		var lock := TextureRect.new()
		lock.name = "lock"
		lock.texture = load("res://ui/lock.png")
		lock.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		lock.size = Vector2(28, 28)
		lock.position = Vector2(26, 22)
		slot.add_child(lock)
		var cap := Label.new()
		cap.text = SLOTS[i][1]
		cap.add_theme_font_size_override("font_size", 12)
		cap.add_theme_color_override("font_color", Color("24101c"))
		var box := StyleBoxFlat.new()
		box.bg_color = Color("fff4d6")
		box.border_color = Color("24101c")
		box.set_border_width_all(2)
		box.set_corner_radius_all(4)
		box.content_margin_left = 6
		box.content_margin_right = 6
		cap.add_theme_stylebox_override("normal", box)
		cap.position = Vector2(26 - (22 if SLOTS[i][1] in ["Shift", "Space"] else 9), 45)
		slot.add_child(cap)
		slots[id] = slot
	refresh()

func _place(i: int) -> Vector2:
	return Vector2(12 + i * 60 + (14 if SLOTS[i][0] == "tree" else 0), 466)

func is_locked(id: String) -> bool:
	return id != "tree" and id != "double" and not talents.has(id)

func refresh() -> void:
	for id in slots:
		var slot: Control = slots[id]
		var locked := is_locked(id)
		slot.get_node("ring").texture = load("res://ui/slot_%s_hud.png" % ("locked" if locked else "owned"))
		slot.get_node("icon").modulate = Color(0.35, 0.32, 0.45) if locked else Color.WHITE
		slot.get_node("lock").visible = locked

# a locked skill was pressed: its slot shakes
func nudge(id: String) -> void:
	shaking[id] = 0.35

func step(delta: float) -> void:
	time += delta
	for i in SLOTS.size():
		var id: String = SLOTS[i][0]
		var left: float = maxf(0.0, shaking.get(id, 0.0) - delta)
		shaking[id] = left
		slots[id].position = _place(i) + Vector2(roundf(sin(left * 70.0) * 5.0 * signf(left)), 0)
	# the Tree glows while there is something Lumi can learn
	var ready := Talents.LIST.keys().any(func(id): return talents.refusal(id) == "")
	slots.tree.get_node("ring").texture = load("res://ui/slot_%s_hud.png" % ("ready" if ready and fmod(time, 0.9) < 0.6 else "owned"))
