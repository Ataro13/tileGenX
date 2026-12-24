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
var stride := 0.0           # time to the next footstep

# "jump", "land", "step", "attack", "roll", "light": the level turns these into sounds
signal did(action: String)

func setup(scene: PackedScene) -> void:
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
	_interrupt()
	_play("idle")
	queue_redraw()

func _interrupt() -> void:
	using_skill = false
	attacking = false
	rolling = false

func _fall(delta: float) -> void:
	if position.y >= floor_y:
		return
	fall_speed += gravity * delta
	position.y = minf(floor_y, position.y + fall_speed * delta)
	if position.y >= floor_y:
		fall_speed = 0.0
		did.emit("land")

func step(delta: float, axis: float, jump: bool, skill: bool, attack := false, roll := false) -> void:
	# hit or fainted: no control, but she still falls
	if dead or hurt_time > 0.0:
		hurt_time = maxf(0.0, hurt_time - delta)
		_fall(delta)
		queue_redraw()
		return
	var grounded := position.y >= floor_y
	if rolling and not player.is_playing():
		rolling = false
	if roll and grounded and not rolling and not using_skill:
		rolling = true
		attacking = false
		if axis != 0.0:
			art.scale.x = signf(axis)
		_play("roll")
		did.emit("roll")
	if rolling:
		position.x = clampf(position.x + facing() * roll_speed * delta, min_x, max_x)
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
	if skill and grounded and not using_skill and not attacking:
		using_skill = true
		_play("skill")
		did.emit("light")
	if using_skill:
		return
	if axis != 0.0 and not attacking:
		art.scale.x = signf(axis)
	var speed := run_speed * (0.35 if attacking and grounded else 1.0)
	position.x = clampf(position.x + axis * speed * delta, min_x, max_x)
	if jump and grounded:
		fall_speed = -jump_speed
		position.y -= 1.0
		grounded = false
		did.emit("jump")
	if not grounded:
		_fall(delta)
		if not attacking:
			_play("jump" if fall_speed < 0.0 else "fall")
	elif not attacking:
		_play("run" if axis != 0.0 else "idle")
	stride -= delta
	if position.y >= floor_y and axis != 0.0 and not attacking and stride <= 0.0:
		stride = 0.28
		did.emit("step")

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
