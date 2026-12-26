# The Wise Owl. A portal opens, he steps out, says his piece and steps back in.
class_name Owl
extends Node2D

var portal := Sprite2D.new()
var bird := Sprite2D.new()
var state := "hidden"            # hidden, open, out, talk, in, close
var clock := 0.0
var time := 0.0
var talking := false             # moves the beak while words are appearing
const STEP := 58.0               # how far in front of the portal he stands

func _init() -> void:
	portal.texture = load("res://levels/level1/training/portal.png")
	portal.hframes = 12
	portal.position = Vector2(0, -76)
	add_child(portal)
	bird.texture = load("res://levels/level1/training/owl.png")
	bird.hframes = 2
	bird.centered = false
	bird.offset = Vector2(-bird.texture.get_width() / 4.0, -bird.texture.get_height()).round()
	add_child(bird)
	visible = false

# "at" is the spot on the ground where the owl will stand
func appear(at: Vector2) -> void:
	position = at + Vector2(STEP, 0)
	visible = true
	state = "open"
	clock = 0.0
	step(0.0)

func leave() -> void:
	if state == "talk" or state == "out" or state == "open":
		state = "in"
		clock = 0.0
		talking = false

func busy() -> bool:
	return state != "hidden"

func step(delta: float) -> void:
	if state == "hidden":
		return
	time += delta
	clock += delta
	var open := 1.0
	var out := 1.0
	match state:
		"open":
			open = minf(1.0, clock / 0.4)
			out = 0.0
			if clock >= 0.4:
				_next("out")
		"out":
			out = minf(1.0, clock / 0.45)
			if clock >= 0.45:
				_next("talk")
		"talk":
			open = maxf(0.0, 1.0 - clock / 0.4)       # the portal shuts behind him
		"in":
			open = minf(1.0, clock / 0.3)
			out = 1.0 - clampf((clock - 0.3) / 0.45, 0.0, 1.0)
			if clock >= 0.75:
				_next("close")
		"close":
			open = maxf(0.0, 1.0 - clock / 0.35)
			out = 0.0
			if clock >= 0.35:
				state = "hidden"
				visible = false
	portal.visible = open > 0.02
	portal.scale = Vector2(open, open * (1.0 + sin(time * 5.0) * 0.03))
	portal.frame = int(time * 12.0) % portal.hframes
	bird.visible = out > 0.02
	bird.scale = Vector2(out, out)
	var hover := roundf(sin(time * 2.5) * 3.0) if state == "talk" else 0.0
	bird.position = Vector2(-STEP * out, -40.0 * (1.0 - out) + hover)
	bird.frame = int(time * 7.0) % 2 if talking else 0

func _next(to: String) -> void:
	state = to
	clock = 0.0
