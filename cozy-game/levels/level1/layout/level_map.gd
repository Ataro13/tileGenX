# Answers "where is the ground?" from the painted TileMapLayer.
# At any x the earth is a list of solid spans [top, bottom].
class_name LevelMap
extends RefCounted

const NOTHING := 4000.0      # "the floor" over a bottomless pit
const SOLID := 0             # the values of the "kind" custom data of a tile
const LEDGE := 1
const WATER := 2
const DECOR := 3

var origin := Vector2.ZERO
var cell := Vector2(32, 32)
var columns := {}            # column -> solid and ledge cells, top to bottom
var water: Array = []        # [layer position, {cell -> true}] for every layer with water

func add(layer: TileMapLayer) -> void:
	if layer.tile_set == null:
		return
	var wet := {}
	cell = Vector2(layer.tile_set.tile_size)
	# The "Фон" backdrop layer is walked through, whatever tiles are painted on it:
	# its cells must never turn into invisible walls behind the ground layer.
	var backdrop := layer.name == &"Фон"
	for at in layer.get_used_cells():
		var data := layer.get_cell_tile_data(at)
		if data == null:
			continue
		var kind: int = data.get_custom_data("kind")
		if kind == WATER:
			wet[at] = true
		elif (kind == SOLID or kind == LEDGE) and not backdrop:
			origin = layer.position      # where the ground layer stands
			var column: Array = columns.get_or_add(at.x, [])
			column.append({"row": at.y, "ledge": kind == LEDGE, "left": data.get_custom_data("left"),
				"right": data.get_custom_data("right"), "slide": data.get_custom_data("slide")})
	if not wet.is_empty():
		water.append([layer.position, wet])
	for column in columns.values():
		column.sort_custom(func(a, b): return a.row < b.row)

func is_water(point: Vector2) -> bool:
	return water.any(func(layer): return layer[1].has(Vector2i(((point - layer[0]) / cell).floor())))

func water_cells() -> int:
	var total := 0
	for layer in water:
		total += layer[1].size()
	return total

# [top, bottom, slide] of everything solid at x
func spans(x: float) -> Array:
	var local := (x - origin.x) / cell.x
	var fx := local - floorf(local)
	var out: Array = []
	for tile in columns.get(int(floorf(local)), []):
		if tile.ledge:
			continue
		var y: float = origin.y + tile.row * cell.y
		var top: float = y + lerpf(tile.left, tile.right, fx)
		if not out.is_empty() and out[-1][1] >= top - 0.5:
			out[-1][1] = y + cell.y
		else:
			out.append([top, y + cell.y, tile.slide])
	return out

# the highest surface at x that is not above y - step
func floor_at(x: float, y: float, step := 14.0) -> float:
	var best := NOTHING
	for span in spans(x):
		if span[0] >= y - step and span[0] < best:
			best = span[0]
	# one-way ledges only hold her from above
	for tile in columns.get(int(floorf((x - origin.x) / cell.x)), []):
		if tile.ledge:
			var top: float = origin.y + tile.row * cell.y
			if top >= y - 2.0 and top < best:
				best = top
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
