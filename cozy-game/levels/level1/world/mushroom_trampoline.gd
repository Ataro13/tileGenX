# A springy toadstool. The node sits on the middle of the cap top: land on it (or
# walk into the cap) and Lumi is thrown up. "bounce_speed" is how strong the cap is.
@tool
class_name MushroomTrampoline
extends Sprite2D

@export var bounce_speed := 830.0
@export var half_width := 52.0

var squash := 0.0
var base_scale := Vector2.ONE

func _ready() -> void:
	base_scale = scale

func bounce() -> void:
	squash = 1.0

func step(delta: float) -> void:
	squash = maxf(0.0, squash - delta * 2.2)
	scale = Vector2(base_scale.x * (1.0 + 0.16 * squash), base_scale.y * (1.0 - 0.24 * squash))
