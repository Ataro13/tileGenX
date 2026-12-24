# Answers "where is the ground?" from the shapes of all Ground pieces.
# At any x the earth is a list of solid spans [top, bottom].
class_name LevelMap
extends RefCounted

const NOTHING := 4000.0      # "the floor" over a bottomless pit

var pieces: Array = []       # {points (in level space), left, right, slide}

func add(ground: Ground) -> void:
	var points := PackedVector2Array()
	for p in ground.polygon:
		points.append(ground.position + p)
	var left := INF
	var right := -INF
	for p in points:
		left = minf(left, p.x)
		right = maxf(right, p.x)
	pieces.append({"points": points, "left": left, "right": right, "slide": ground.slide})

func spans(x: float) -> Array:
	var out: Array = []
	for piece in pieces:
		if x < piece.left or x >= piece.right:
			continue
		var cuts: Array[float] = []
		var points: PackedVector2Array = piece.points
		for i in points.size():
			var a := points[i]
			var b := points[(i + 1) % points.size()]
			if (a.x <= x and b.x > x) or (b.x <= x and a.x > x):
				cuts.append(a.y + (b.y - a.y) * (x - a.x) / (b.x - a.x))
		cuts.sort()
		for i in range(0, cuts.size() - 1, 2):
			out.append([cuts[i], cuts[i + 1], piece.slide])
	return out

# the highest surface at x that is not above y - step
func floor_at(x: float, y: float, step := 14.0) -> float:
	var best := NOTHING
	for span in spans(x):
		if span[0] >= y - step and span[0] < best:
			best = span[0]
	return best

# is there earth where a body of this height, standing on y, would be?
func blocked(x: float, y: float, height: float, step := 14.0) -> bool:
	for span in spans(x):
		if span[0] < y - step and span[1] > y - height:
			return true
	return false

# the underside met by a head moving up from "before" to "after"; -1 if none
func ceiling_hit(x: float, before: float, after: float) -> float:
	for span in spans(x):
		if span[1] <= before + 1.0 and span[1] > after:
			return span[1]
	return -1.0

# -1 or 1: the downhill direction of a slippery slope under her feet, else 0
func slide_at(x: float, y: float) -> float:
	for span in spans(x):
		if span[2] and absf(span[0] - y) < 16.0:
			var left := floor_at(x - 6.0, y, 24.0)
			var right := floor_at(x + 6.0, y, 24.0)
			if absf(right - left) > 14.0:
				continue                 # a step or a wall, not a slope
			if right - left > 2.0:
				return 1.0
			if left - right > 2.0:
				return -1.0
	return 0.0
