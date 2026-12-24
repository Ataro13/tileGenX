# A lantern signpost: once Lumi has passed it, she wakes up here instead of at home.
class_name Checkpoint
extends Sprite2D

var lit := false

func light_up() -> void:
	lit = true
	var flash := create_tween()
	flash.tween_property(self, "modulate", Color(1.9, 1.7, 1.2), 0.2)
	flash.tween_property(self, "modulate", Color(1.2, 1.15, 1.0), 0.5)
