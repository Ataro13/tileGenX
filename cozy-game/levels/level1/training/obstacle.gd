# A wall that stops Lumi. Hanging thorns leave a low gap that only a roll fits
# through; the dark smoke only vanishes when her light reaches it.
# The node sits on the ground, in the middle.
@tool
class_name Obstacle
extends Sprite2D

@export_enum("колючки", "дым") var kind := "колючки"
@export var half_width := 45.0

var gone := false
var side := -1.0            # which side of the wall Lumi is on
var time := 0.0

func dispel() -> void:
	if gone:
		return
	gone = true
	var fade := create_tween().set_parallel()
	fade.tween_property(self, "modulate", Color(2.5, 2.5, 3.0, 0.0), 0.8)
	fade.tween_property(self, "scale", Vector2(1.7, 1.15), 0.8)

func step(delta: float) -> void:
	time += delta
	if hframes > 1:
		frame = int(time * 10.0) % hframes

# Returns where Lumi may be, given where she was and where she is trying to go.
func block(before: float, after: float, rolling: bool, facing: float) -> float:
	if gone:
		return after
	var was := before - position.x
	var now := after - position.x
	if kind == "колючки":
		if rolling:
			return after
		# a roll that ends inside the bush carries her out the far side
		if absf(now) < half_width and absf(was) < half_width:
			return position.x + half_width * facing
	if absf(now) >= half_width and signf(now) == signf(was):
		return after
	side = signf(was) if was != 0.0 else -facing
	return position.x + side * half_width
