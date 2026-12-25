# A vine to climb with W / S. The node is at its top end; "length" reaches down.
@tool
class_name Vine
extends Sprite2D

@export var length := 200.0:
	set(value):
		length = value
		scale.y = value / 302.0          # the picture is 302 px tall and stretches with the vine

func bottom() -> float:
	return position.y + length
