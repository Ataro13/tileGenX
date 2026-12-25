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

func _ready() -> void:
	if Engine.is_editor_hint():
		var icon := Sprite2D.new()
		icon.name = "СовунВРедакторе"
		icon.texture = load("res://levels/level1/training/owl.png")
		icon.hframes = 2
		icon.scale = Vector2(0.35, 0.35)
		icon.position = Vector2(0, -28)
		add_child(icon)
	queue_redraw()

func _draw() -> void:
	if not Engine.is_editor_hint():
		return
	draw_arc(Vector2.ZERO, trigger_radius, 0.0, TAU, 72, Color(1.0, 0.85, 0.4, 0.35), 2.0, true)
	draw_line(Vector2.ZERO, owl_offset, Color(1.0, 0.85, 0.4, 0.8), 2.0, true)

# the hint words, one per non-empty line; blank lines in the Inspector are ignored
func hint_lines() -> Array:
	var out: Array = []
	for line in lines.split("\n"):
		var text := line.strip_edges()
		if not text.is_empty():
			out.append(text)
	return out
