# A star shard. Lumi picks it up by touching it; it is the price of talents.
@tool
class_name StarShard
extends Sprite2D

var taken := false
var time := 0.0

func step(delta: float) -> void:
	time += delta
	offset.y = roundf(sin(time * 3.0 + position.x * 0.05) * 3.0)

func take() -> void:
	taken = true
	visible = false
