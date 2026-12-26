# Movement and attack of the playable hero. The picture and its animations live
# in the "art" scene (lumi.tscn); tune the numbers in the Inspector.
class_name Hero
extends Node2D

@export var run_speed := 250.0
@export var roll_speed := 420.0
@export var jump_speed := 480.0
@export var gravity := 1350.0
@export var floor_y := 450.0
@export var min_x := 60.0
@export var max_x := 900.0

var art: Node2D
var player: AnimationPlayer
var fall_speed := 0.0
var using_skill := false
var attacking := false
var rolling := false
var attack_id := 0          # lets a target count each swipe only once
var hurt_time := 0.0        # still reeling from a hit
var dead := false
var can_roll := true
var can_skill := true
var can_double := false         # second jump: locked until the talent "Двойной прыжок" is learned
var air_jumps := 0              # extra jumps used since she left the ground

# climbing: the level fills these with its islets and vines
var islets: Array = []
var vines: Array = []
var mode := ""              # "", "hang" (on an edge), "pull" (getting up), "climb" (on a vine)
var grab_wait := 0.0        # short pause after letting go, so she does not catch it again
var vine: Vine
var ledge: Islet
var pull_from := Vector2.ZERO
var pull_to := Vector2.ZERO
var pull_time := 0.0
var slide_speed := 0.0
const HANG := 100.0         # from her feet to her raised hands
const CLIMB_SPEED := 130.0
const PULL_SECONDS := 0.45

# the shape of the earth; without it she walks on the flat floor_y
var map: LevelMap
var momentum := 0.0         # speed kept from a slide, fading out
var slide_dir := 0.0
const STAND := 86.0         # how tall the body is for walls and ceilings
const CRAWL := 46.0         # curled up in a roll
const SIDE := 14.0
const SLIDE_SPEED := 540.0

# "jump", "land", "attack", "roll", "light", "grab", "pull": the level turns these into sounds
signal did(action: String)

func setup(scene: PackedScene) -> void:
	z_index = 1                 # in front of the slope tiles
	if art != null:
		art.queue_free()
	art = scene.instantiate()
	add_child(art)
	player = art.get_node("AnimationPlayer")
	using_skill = false
	attacking = false
	rolling = false
	revive()

func _play(anim: String) -> void:
	if player.current_animation != anim:
		player.play(&"RESET")
		player.advance(0.0)
		player.play(anim)

# axis: -1, 0 or 1
func take_hit() -> void:
	hurt_time = 0.3
	_interrupt()
	_play("hit")

func die() -> void:
	dead = true
	hurt_time = 0.0
	_interrupt()
	_play("death")

func revive() -> void:
	dead = false
	hurt_time = 0.0
	fall_speed = 0.0
	air_jumps = 0
	_interrupt()
	_play("idle")
	queue_redraw()

func _interrupt() -> void:
	using_skill = false
	air_jumps = 0
	attacking = false
	rolling = false
	mode = ""
	momentum = 0.0
	if player != null:
		player.speed_scale = 1.0

# the surface under her feet: earth, or an islet she is above
func _surface() -> float:
	if map == null:
		return floor_y
	var height := map.floor_at(position.x, position.y)
	for islet in islets:
		if absf(position.x - islet.position.x) >= islet.half_width:
			continue
		var top: float = islet.position.y
		var reach := 0.01
		if islet.has_method("surface_at"):   # stepped bridge: tread under her x, and she may step up onto it
			top = islet.surface_at(position.x)
			reach = 40.0
		elif islet.has_meta("step_up"):   # a tread made from a CollisionShape2D: same step-up
			reach = 40.0
		if top > 1.0e8:
			continue
		if position.y <= top + reach:
			height = minf(height, top)
	# rounded like position itself (32 bit), or on a slope she never "touches" it
	return Vector2(0.0, height).y

func _fall(delta: float) -> void:
	if map != null:
		floor_y = _surface()
	if position.y >= floor_y and fall_speed >= 0.0:
		if map != null:
			position.y = floor_y
		fall_speed = 0.0
		air_jumps = 0
		return
	fall_speed = minf(900.0, fall_speed + gravity * delta)
	var next := position.y + fall_speed * delta
	if map != null and fall_speed < 0.0:
		var roof := map.ceiling_hit(position.x, position.y - STAND, next - STAND)
		if roof >= 0.0:
			next = roof + STAND
			fall_speed = 0.0
	# still rising past a ledge: the surface only catches her on the way down
	position.y = next if fall_speed < 0.0 else minf(floor_y, next)
	if position.y >= floor_y and fall_speed >= 0.0:
		fall_speed = 0.0
		air_jumps = 0
		did.emit("land")

# walks sideways, stopped by walls; on the ground she follows the slope
func move(dx: float, height := STAND) -> bool:
	if dx == 0.0:
		return true
	var x := clampf(position.x + dx, min_x, max_x)
	if map == null:
		position.x = x
		return true
	var grounded := position.y >= floor_y and fall_speed >= 0.0
	if map.blocked(x + signf(dx) * SIDE, position.y, height) or map.blocked(x, position.y, height):
		return false
	position.x = x
	if grounded:
		var below := _surface()
		if below - position.y <= 16.0:
			position.y = below
			floor_y = below
		else:
			floor_y = below          # walked off an edge
	return true

func low_ceiling() -> bool:
	return map != null and map.blocked(position.x, position.y, STAND)

# climb: -1 is up (W), 1 is down (S)
func step(delta: float, axis: float, jump: bool, skill: bool, attack := false, roll := false, climb := 0.0) -> void:
	grab_wait = maxf(0.0, grab_wait - delta)
	if map != null and mode in ["", "slide"]:
		floor_y = _surface()
	# hit or fainted: no control, but she still falls
	if dead or hurt_time > 0.0:
		hurt_time = maxf(0.0, hurt_time - delta)
		_fall(delta)
		queue_redraw()
		return
	match mode:
		"hang":
			_hang(jump, climb)
			return
		"pull":
			_pull(delta)
			return
		"climb":
			_climb(delta, axis, jump, climb)
			return
		"slide":
			_slide(delta, jump)
			return
	if climb != 0.0 and grab_wait <= 0.0 and not rolling and not using_skill and _catch_vine(climb):
		return
	var grounded := position.y >= floor_y
	if map != null and grounded and not rolling and map.slide_at(position.x, position.y) != 0.0:
		_start_slide()
		return
	if rolling and not player.is_playing():
		if low_ceiling():
			player.play("roll")      # still under something: keep rolling until clear
		else:
			rolling = false
	if roll and can_roll and grounded and not rolling and not using_skill:
		rolling = true
		attacking = false
		if axis != 0.0:
			art.scale.x = signf(axis)
		_play("roll")
		did.emit("roll")
	if rolling:
		if not move(facing() * roll_speed * delta, CRAWL) and low_ceiling():
			art.scale.x = -facing()   # a dead end under a roof: roll back out
		_fall(delta)                # a roll off an islet drops down
		return
	if using_skill and not player.is_playing():
		using_skill = false
	if attacking and not player.is_playing():
		attacking = false
	if attack and not attacking and not using_skill:
		attacking = true
		attack_id += 1
		_play("attack")
		did.emit("attack")
	if skill and can_skill and grounded and not using_skill and not attacking:
		using_skill = true
		_play("skill")
		did.emit("light")
	if using_skill:
		return
	if axis != 0.0 and not attacking:
		art.scale.x = signf(axis)
	var speed := run_speed * (0.35 if attacking and grounded else 1.0)
	momentum = move_toward(momentum, 0.0, (900.0 if grounded else 160.0) * delta)
	if absf(momentum) > 1.0:
		# carried on from a slide: steering only helps or brakes a little
		var steer := axis * speed * 0.4
		if not move((momentum + steer) * delta):
			momentum = 0.0
	else:
		move(axis * speed * delta)
	grounded = position.y >= floor_y and fall_speed >= 0.0
	# the ground jump, and one more while she is already flying
	if jump and (grounded or can_double and air_jumps < 1):
		var from_ground := grounded
		fall_speed = -jump_speed * (1.0 if from_ground else 0.95)
		position.y -= 1.0
		grounded = false
		air_jumps += 0 if from_ground else 1
		did.emit("jump")
	if not grounded:
		_fall(delta)
		if not attacking:
			_play("jump" if fall_speed < 0.0 else "fall")
			if not grounded and climb <= 0.0 and grab_wait <= 0.0:
				_catch_ledge()
	elif not attacking:
		_play("run" if axis != 0.0 else "idle")

# in the air, close beside an edge and facing it: her hands close on it
func _catch_ledge() -> void:
	if position.y >= floor_y or fall_speed < -80.0:
		return
	var hands := position.y - HANG
	for islet in islets:
		if not islet.grab or hands < islet.position.y - 16.0 or hands > islet.position.y + 22.0:
			continue
		for side in [-1.0, 1.0]:
			var outside: float = (position.x - (islet.position.x + side * islet.half_width)) * side
			if outside >= -8.0 and outside <= 28.0 and facing() == -side:
				mode = "hang"
				ledge = islet
				fall_speed = 0.0
				position = Vector2(islet.position.x + side * (islet.half_width + 8.0), islet.position.y + HANG)
				_play("hang")
				did.emit("grab")
				return

func _hang(jump: bool, climb: float) -> void:
	if jump or climb < 0.0:
		mode = "pull"
		pull_time = 0.0
		pull_from = position
		pull_to = Vector2(ledge.position.x - facing() * (ledge.half_width - 20.0), ledge.position.y)
		_play("pull")
		did.emit("pull")
	elif climb > 0.0:
		mode = ""
		grab_wait = 0.35
		position.y += 2.0

# up first, then forward onto the top
func _pull(delta: float) -> void:
	pull_time = minf(1.0, pull_time + delta / PULL_SECONDS)
	position.y = lerpf(pull_from.y, pull_to.y, minf(1.0, pull_time * 1.4))
	position.x = lerpf(pull_from.x, pull_to.x, clampf((pull_time - 0.45) / 0.55, 0.0, 1.0))
	if pull_time >= 1.0:
		mode = ""
		floor_y = pull_to.y
		fall_speed = 0.0
		air_jumps = 0
		_play("idle")

func _catch_vine(climb: float) -> bool:
	for candidate in vines:
		if absf(position.x - candidate.position.x) > 26.0:
			continue
		var top: float = candidate.position.y
		var up: bool = climb < 0.0 and position.y > top + 2.0 and position.y - 60.0 < candidate.bottom()
		var down: bool = climb > 0.0 and absf(position.y - top) < 3.0       # from the platform above
		if up or down:
			_interrupt()
			vine = candidate
			mode = "climb"
			fall_speed = 0.0
			position.x = vine.position.x
			if down:
				position.y += 4.0
			_play("climb")
			did.emit("grab")
			return true
	return false

func _climb(delta: float, axis: float, jump: bool, climb: float) -> void:
	if jump:
		# leap off, towards the side she is steering
		mode = ""
		grab_wait = 0.3
		player.speed_scale = 1.0
		if axis != 0.0:
			art.scale.x = signf(axis)
			position.x += axis * 30.0
		fall_speed = -jump_speed * 0.75
		position.y -= 1.0
		did.emit("jump")
		return
	player.speed_scale = 1.0 if climb != 0.0 else 0.0
	position.y += climb * CLIMB_SPEED * delta
	if climb < 0.0 and position.y <= vine.position.y:
		# the top: step onto the platform the vine hangs from
		position.y = vine.position.y
		floor_y = position.y
		mode = ""
		air_jumps = 0
		grab_wait = 0.25
		player.speed_scale = 1.0
		_play("idle")
	elif climb > 0.0 and position.y >= minf(vine.bottom() + 60.0, floor_y):
		mode = ""
		grab_wait = 0.35
		player.speed_scale = 1.0

func _start_slide() -> void:
	_interrupt()
	slide_dir = map.slide_at(position.x, position.y)
	art.scale.x = slide_dir
	mode = "slide"
	momentum = 0.0
	slide_speed = run_speed
	_play("slide")
	did.emit("slide")

func _slide(delta: float, jump: bool) -> void:
	slide_speed = minf(SLIDE_SPEED, slide_speed + 520.0 * delta)
	if jump:
		# a leap off the slope keeps the speed
		mode = ""
		momentum = slide_dir * slide_speed * 0.85
		fall_speed = -jump_speed
		position.y -= 1.0
		floor_y = _surface()
		_play("jump")
		did.emit("jump")
		return
	move(slide_dir * slide_speed * delta)
	if position.y < floor_y:
		mode = ""
		momentum = slide_dir * slide_speed * 0.8
	elif map.slide_at(position.x, position.y) != slide_dir:
		mode = ""                    # flat ground: run out the speed
		momentum = slide_dir * slide_speed * 0.8
		_play("run")

func facing() -> float:
	return art.scale.x

# little stars circle her head while she is out
func _draw() -> void:
	if not dead or player.current_animation_position < 0.7 and player.is_playing():
		return
	var time := Time.get_ticks_msec() / 1000.0
	for i in 3:
		var angle := time * 3.0 + i * TAU / 3.0
		var at := (Vector2(30.0 * facing(), -52) + Vector2(cos(angle) * 22.0, sin(angle) * 6.0)).round()
		draw_rect(Rect2(at.x - 4, at.y - 1, 9, 3), Color("ffd054"))
		draw_rect(Rect2(at.x - 1, at.y - 4, 3, 9), Color("ffd054"))
		draw_rect(Rect2(at.x - 1, at.y - 1, 3, 3), Color.WHITE)

# true while the tail is sweeping in front of the hero
func is_hitting() -> bool:
	if not attacking or player.current_animation != "attack":
		return false
	var at := player.current_animation_position
	return at >= 0.09 and at < 0.27
