# Solid stepped wooden bridge: a flat top in the middle and steps down on both
# sides, with no beams underneath. The node sits in the middle of the flat top;
# set "half_width" to half the bridge (over the outermost steps). The hero
# walks the steps themselves: surface_at reports the tread under any x.
@tool
class_name WoodBridge
extends Islet

@export var step_drop := 29.0        # texture pixels per step (multiplied by scale.y)
@export var flat_fraction := 0.67    # share of half_width that is the flat top
@export var step_count := 3          # treads down on each side

func surface_at(x: float) -> float:
	var rel := absf(x - position.x) / maxf(1.0, half_width)
	if rel >= 1.0:
		return INF
	if rel <= flat_fraction:
		return position.y
	var zone := clampf((rel - flat_fraction) / maxf(0.01, 1.0 - flat_fraction), 0.0, 1.0)
	var step := mini(step_count, 1 + int(zone * float(step_count)))
	return position.y + float(step) * step_drop * absf(scale.y)
