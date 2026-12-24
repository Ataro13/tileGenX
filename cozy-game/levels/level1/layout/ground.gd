# A piece of the ground. Its shape is the polygon: in the editor drag its points
# to reshape hills, pits and tunnels. Grass grows on every edge that faces up,
# roots hang from every edge that faces down.
@tool
class_name Ground
extends Polygon2D

@export var slide := false      # Lumi slides down the sloping parts of this piece

const INK := Color("140c1c")
var trim := Node2D.new()
var drawn := PackedVector2Array()
var grass: Texture2D

func _ready() -> void:
	texture = load("res://levels/level1/layout/earth.png")
	texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	grass = load("res://levels/level1/layout/grass.png")
	trim.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	trim.draw.connect(_draw_trim)
	add_child(trim)

func _process(_delta: float) -> void:
	# keeps the grass on the shape while it is being edited
	if Engine.is_editor_hint() and drawn != polygon:
		trim.queue_redraw()

# true if the edge a-b is a surface one can see from above
func _faces_up(a: Vector2, b: Vector2) -> bool:
	return not Geometry2D.is_point_in_polygon((a + b) / 2.0 + Vector2(0, -2), polygon)

func _draw_trim() -> void:
	drawn = polygon.duplicate()
	var size := grass.get_size()
	var count := polygon.size()
	for i in count:
		var a := polygon[i]
		var b := polygon[(i + 1) % count]
		trim.draw_line(a, b, INK, 3.0)
	for i in count:
		var a := polygon[i]
		var b := polygon[(i + 1) % count]
		if absf(b.x - a.x) < 1.0 or absf(b.y - a.y) > absf(b.x - a.x) * 1.6:
			continue
		var left := a if a.x < b.x else b
		var right := b if a.x < b.x else a
		if _faces_up(a, b):
			var up := Vector2(0, -14)
			var down := Vector2(0, size.y - 14)
			var u0 := (left.x + position.x) / size.x
			var u1 := (right.x + position.x) / size.x
			var tint := Color(0.62, 0.95, 1.2) if slide and absf(right.y - left.y) > 8.0 else Color.WHITE
			trim.draw_polygon(PackedVector2Array([left + up, right + up, right + down, left + down]),
				PackedColorArray([tint, tint, tint, tint]),
				PackedVector2Array([Vector2(u0, 0), Vector2(u1, 0), Vector2(u1, 1), Vector2(u0, 1)]), grass)
			if slide and absf(right.y - left.y) > 8.0:
				# wet, shining streaks show that this slope is slippery
				var steps := int(left.distance_to(right) / 46.0)
				for k in steps:
					var at := left.lerp(right, (k + 0.5) / steps)
					var along := (right - left).normalized()
					trim.draw_line(at - along * 12.0, at + along * 12.0, Color(0.85, 0.98, 1.0, 0.9), 2.0)
		else:
			# hanging roots under ceilings and overhangs
			var x := left.x + 9.0
			while x < right.x - 6.0:
				var y := lerpf(left.y, right.y, (x - left.x) / (right.x - left.x))
				var hang := 5.0 + float(int(x * 7.0) % 11)
				trim.draw_line(Vector2(x, y), Vector2(x + 2.0, y + hang), INK, 4.0)
				trim.draw_line(Vector2(x, y), Vector2(x + 2.0, y + hang), Color("7a5230"), 2.0)
				x += 17.0
