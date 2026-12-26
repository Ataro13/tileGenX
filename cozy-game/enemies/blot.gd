# A "blot of oblivion", the first shadow: a slime of darkness. It creeps about,
# hops low steps, goes for Lumi when she is near, never walks into water and
# bursts into sparks after three swipes of the tail. The scene is built like any
# other enemy: this script on the root, a Sprite2D "Картинка" and an Area2D "Урон"
# with a CollisionShape2D for the body. Touch damage is tested against that shape.
@tool
class_name Blot
extends Node2D

const PICTURE := preload("res://enemies/slime.png")   # it looks to the right
const HALF := 24.0                # half of the body width, for walls and ledges
const TALL := 44.0
const NOTICE := 260.0             # how far it sees Lumi
const GRAVITY := 1350.0

@export var max_health := 3
@export var speed := 40.0
@export var roam := 90.0
@export var respawns := false     # a burst blot normally stays gone
@export var respawn_time := 2.0
@export var limit_x := 930.0

var health := 3
var home := Vector2.ZERO
var direction := -1.0
var knock := 0.0
var fall_speed := 0.0
var grounded := true
var chasing := false
var flash := 0.0
var away := 0.0             # time left before it comes back
var last_attack := -1
var time := 0.0
var rest := 0.0             # a pause after turning round
var sparks: Array = []
var picture: Sprite2D       # the "Картинка" child (made on the spot for bare scenes)

func _enter_tree() -> void:
	_ensure_picture()

func _ready() -> void:
	z_index = 1                      # in front of the slope tiles
	home = position
	health = max_health
	time = fmod(position.x, 7.0)    # so that they do not breathe in step
	_ensure_picture()

# the slime picture: the scene's own "Картинка" child if there is one,
# otherwise a sprite made here so old bare nodes still look right
func _ensure_picture() -> Sprite2D:
	if picture != null and is_instance_valid(picture):
		return picture
	picture = get_node_or_null("Картинка") as Sprite2D
	if picture == null:
		picture = Sprite2D.new()
		picture.name = "Картинка"
		picture.texture = PICTURE
		picture.centered = false
		picture.offset = Vector2(-PICTURE.get_width() / 2.0, -PICTURE.get_height() + 2.0)
		add_child(picture)
	return picture

# the solid body, from the scene's collision shape when it has one
func body_rect() -> Rect2:
	for node in find_children("*", "CollisionShape2D", true, false):
		var cs := node as CollisionShape2D
		if cs != null and not cs.disabled and cs.shape is RectangleShape2D:
			var size := (cs.shape as RectangleShape2D).size
			return Rect2(cs.global_position - size * 0.5, size)
	return Rect2(global_position + Vector2(-HALF, -TALL), Vector2(HALF * 2.0, TALL))

# gone without a fight (beaten before the game was saved)
func vanish() -> void:
	health = 0
	away = respawn_time
	respawns = false
	if picture != null and is_instance_valid(picture):
		picture.visible = false
	queue_redraw()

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
		sparks.append({"p": Vector2(0, -24), "v": Vector2(cos(angle), sin(angle)) * randf_range(40, 140), "t": randf_range(0.25, 0.6)})

func step(delta: float, map: LevelMap = null, target := Vector2.INF) -> void:
	time += delta
	flash = maxf(0.0, flash - delta)
	for s in sparks:
		s.t -= delta
		s.p += s.v * delta
	sparks = sparks.filter(func(s): return s.t > 0.0)
	if not alive():
		if respawns:
			away -= delta
			if away <= 0.0:
				health = max_health
				position = home
	elif map != null:
		_move(delta, map, target)
	queue_redraw()
	var pic := _ensure_picture()
	pic.visible = alive()
	if pic.visible:
		var beat := sin(time * (11.0 if chasing else 5.0))
		var size := Vector2(1.0 + beat * 0.06, 1.0 - beat * 0.08)
		if not grounded:
			size = Vector2(0.88, 1.14)
		pic.scale = size
		pic.flip_h = direction < 0.0
		pic.modulate = Color(3.0, 3.0, 3.0) if flash > 0.0 else Color.WHITE

# room for the body at x, with its feet at y
func _free(map: LevelMap, x: float, y: float) -> bool:
	return x > 30.0 and x < limit_x and not map.blocked(x, y, TALL, 18.0)

# is there dry ground not too far below x?
func _safe(map: LevelMap, x: float, depth: float) -> bool:
	var floor_there := map.floor_at(x, position.y, 18.0)
	return floor_there - position.y <= depth and not map.is_water(Vector2(x, floor_there - 8.0))

func _move(delta: float, map: LevelMap, target: Vector2) -> void:
	# never stay inside the earth, whatever pushed it there
	for span in map.spans(position.x):
		if span[0] < position.y - 2.0 and span[1] >= position.y - 2.0:
			position.y = span[0]
			fall_speed = 0.0
	chasing = absf(target.x - position.x) < NOTICE and absf(target.y - position.y) < 110.0 and speed > 0.0
	rest = maxf(0.0, rest - delta)
	var walk := 0.0
	if absf(knock) > 5.0:
		var x := position.x + knock * delta
		var side := signf(knock) * HALF
		if _free(map, x + side, position.y) and _safe(map, x + side, 200.0):
			position.x = x
		else:
			knock = 0.0
		knock *= pow(0.01, delta)
	elif grounded and rest <= 0.0:
		if chasing:
			if absf(target.x - position.x) > 8.0:
				direction = signf(target.x - position.x)
				walk = speed * 1.7
		else:
			if absf(position.x - home.x) > roam:
				direction = signf(home.x - position.x)
			walk = speed
	if walk > 0.0:
		var ahead := position.x + direction * (HALF + 2.0)
		if _free(map, ahead, position.y) and _safe(map, ahead, 40.0):
			position.x += direction * walk * delta
		elif chasing and _free(map, ahead + direction * 8.0, position.y - 48.0) and _safe(map, ahead, 40.0):
			fall_speed = -430.0              # a hop up a low step
			grounded = false
		else:
			# a wall or a drop: turn round, and settle here if home is out of reach
			direction = -direction
			rest = 0.5
			if absf(position.x - home.x) > roam:
				home.x = position.x
	if not grounded and fall_speed < 80.0 and knock == 0.0:
		var forward := position.x + direction * speed * 2.0 * delta
		if _free(map, forward + direction * HALF, position.y):
			position.x = forward
	var floor_there := map.floor_at(position.x, position.y, 18.0)
	fall_speed = minf(700.0, fall_speed + GRAVITY * delta)
	var next := position.y + fall_speed * delta
	if fall_speed >= 0.0 and (next >= floor_there or (grounded and floor_there - position.y < 14.0)):
		position.y = floor_there
		fall_speed = 0.0
		grounded = true
	else:
		position.y = next
		grounded = false
	if position.y > 900.0 or map.is_water(position + Vector2(0, -20)):
		position = home                      # fell out of the world: back to its place
		fall_speed = 0.0
		knock = 0.0

# only the effects are drawn here; the body itself is the "Картинка" sprite,
# so it can be swapped in the editor like any other picture
func _draw() -> void:
	if alive():
		if chasing:
			draw_circle(Vector2(0, -24), 34.0, Color(0.55, 0.3, 0.85, 0.16))
		for i in 3:     # wisps of dark smoke
			var age := fmod(time * 0.7 + i / 3.0, 1.0)
			draw_circle(Vector2(sin(age * 6.0 + i * 2.0) * 9.0, -52.0 - age * 24.0), 4.0 * (1.0 - age), Color(0.2, 0.08, 0.32, 0.8 * (1.0 - age)))
	for s in sparks:
		draw_rect(Rect2(s.p.round(), Vector2(3, 3)), Color("ffe9a0"))
