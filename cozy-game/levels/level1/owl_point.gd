# A place where the Wise Owl appears with a hint. Drag this marker in the editor:
# it stands exactly where the owl will appear. Lumi only has to come within
# "trigger_radius" of it. The words are the hint, one line per line of text.
@tool
class_name OwlPoint
extends Marker2D

@export var lesson_id := "start"      # unique name; a hint is told only once (saved in the game)
@export_multiline var lines := "Ух-ху! Привет, Луми."
@export var trigger_radius := 260.0:   # how close Lumi must be for the owl to appear
	set(value):
		trigger_radius = value
		queue_redraw()
@export var active := true             # switch a hint off without deleting the point
@export var skill_hint := ""           # "roll", "double" or "light": adds the "open it with I and stars" reminder
@export var owl_offset := Vector2.ZERO # small shift of the owl from the marker itself

var _owl_tex: Texture2D

# In the editor the point is impossible to miss: the owl herself, a speech
# bubble with her replica, and the circle of the trigger radius around her.
func _draw() -> void:
	if not Engine.is_editor_hint():
		return
	var gold := Color(1.0, 0.82, 0.35)
	draw_arc(Vector2.ZERO, trigger_radius, 0.0, TAU, 80, Color(gold, 0.55), 2.0, true)
	draw_line(Vector2.ZERO, owl_offset, Color(gold, 0.9), 2.0, true)
	draw_circle(Vector2.ZERO, 5.0, gold)
	draw_circle(Vector2.ZERO, 2.0, Color(0.15, 0.1, 0.02))
	if _owl_tex == null:
		_owl_tex = load("res://levels/level1/training/owl.png") as Texture2D
	draw_circle(Vector2(0, -64), 36.0, Color(gold, 0.16))
	draw_arc(Vector2(0, -64), 36.0, 0.0, TAU, 48, Color(gold, 0.7), 2.0, true)
	if _owl_tex != null:
		var fw := _owl_tex.get_width() / 2
		var fh := _owl_tex.get_height()
		draw_texture_rect_region(_owl_tex, Rect2(-26, -92, 52, 37), Rect2(0, 0, fw, fh))
	var bubble := Rect2(-30, -128, 60, 30)
	draw_rect(bubble, Color(1, 1, 1, 0.95))
	draw_rect(bubble, Color(0.12, 0.1, 0.08, 0.95), false, 2.0, true)
	draw_colored_polygon(PackedVector2Array([Vector2(-7, -99), Vector2(7, -99), Vector2(0, -87)]), Color(1, 1, 1, 0.95))
	for i in 3:
		draw_circle(Vector2(-13 + i * 13, -113), 3.5, Color(0.15, 0.13, 0.1))

# the hint words, one per non-empty line; blank lines in the Inspector are ignored
func hint_lines() -> Array:
	var out: Array = []
	for line in lines.split("\n"):
		var text := line.strip_edges()
		if not text.is_empty():
			out.append(text)
	return out
