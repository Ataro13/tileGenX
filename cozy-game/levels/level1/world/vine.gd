# A vine to climb with W / S. The node is at its top end; "length" reaches down.
@tool
class_name Vine
extends Sprite2D

@export var length := 200.0

func bottom() -> float:
	return position.y + length
