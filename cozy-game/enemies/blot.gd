# A "blot of oblivion", the first shadow: it creeps about and bursts into
# sparks after three swipes of the tail, for good.
@tool
class_name Blot
extends Node2D

@export var max_health := 3
@export var speed := 36.0
@export var roam := 75.0
@export var respawns := false     # a burst blot normally stays gone
@export var respawn_time := 2.0
@export var limit_x := 930.0

var health := 3
var home := 0.0
var direction := -1.0
var knock := 0.0
var flash := 0.0
var away := 0.0             # time left before it comes back
var last_attack := -1
var time := 0.0
var sparks: Array = []

func _ready() -> void:
	home = position.x
	health = max_health

func alive() -> bool:
	return away <= 0.0

# true when this swipe has hit for the first time
func hit(attack_id: int, from_x: float, power := 1) -> bool:
	if not alive() or attack_id == last_attack:
		return false
	last_attack = attack_id
	health -= power
	flash = 0.12
	var side := signf(position.x - from_x)
	knock = 250.0 * (side if side != 0.0 else 1.0)
	_burst(8)
	if health <= 0:
		_burst(30)
		away = respawn_time
	return true

func _burst(count: int) -> void:
	for i in count:
		var angle := randf() * TAU
		sparks.append({"p": Vector2(0, -10), "v": Vector2(cos(angle), sin(angle)) * randf_range(30, 110), "t": randf_range(0.25, 0.6)})

func step(delta: float) -> void:
	time += delta
	flash = maxf(0.0, flash - delta)
	for s in sparks:
		s.t -= delta
		s.p += s.v * delta
	sparks = sparks.filter(func(s): return s.t > 0.0)
	if not alive():
		if not respawns:
			queue_redraw()
			return
		away -= delta
		if away <= 0.0:
			health = max_health
			position.x = home
	else:
		if absf(knock) > 5.0:
			position.x += knock * delta
			knock *= pow(0.01, delta)
		else:
			position.x += direction * speed * delta
			if absf(position.x - home) > roam:
				direction = signf(home - position.x)
		position.x = clampf(position.x, 30.0, limit_x)
	queue_redraw()

func _draw() -> void:
	if alive():
		var squish := sin(time * 6.0)
		var half := 13.0 + squish * 1.5
		var height := 18.0 - squish * 2.0
		var y := 0.0
		while y < height:
			var width := roundf(half * sqrt(1.0 - pow(y / height, 2.0)))
			draw_rect(Rect2(-width - 1, -y - 2, width * 2 + 2, 2), Color("08040c"))
			y += 1.0
		y = 0.0
		while y < height - 2:
			var width := roundf(half * sqrt(1.0 - pow(y / height, 2.0)))
			draw_rect(Rect2(-width, -y - 1, width * 2, 1), Color.WHITE if flash > 0.0 else Color("4a2f6e").lerp(Color("7a58a8"), y / height))
			y += 1.0
		for x in [-6.0, 3.0]:
			draw_rect(Rect2(x + direction * 2, -12, 3, 4), Color("fff3c0"))
			draw_rect(Rect2(x + direction * 3, -11, 1, 2), Color("08040c"))
	for s in sparks:
		draw_rect(Rect2(s.p.round(), Vector2(2, 2)), Color("ffe9a0"))
