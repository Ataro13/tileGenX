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

func setup(scene: PackedScene) -> void:
	if art != null:
		art.queue_free()
	art = scene.instantiate()
	add_child(art)
	player = art.get_node("AnimationPlayer")
	using_skill = false
	attacking = false
	rolling = false
	_play("idle")

func _play(anim: String) -> void:
	if player.current_animation != anim:
		player.play(&"RESET")
		player.advance(0.0)
		player.play(anim)

# axis: -1, 0 or 1
func step(delta: float, axis: float, jump: bool, skill: bool, attack := false, roll := false) -> void:
	var grounded := position.y >= floor_y
	if rolling and not player.is_playing():
		rolling = false
	if roll and grounded and not rolling and not using_skill:
		rolling = true
		attacking = false
		if axis != 0.0:
			art.scale.x = signf(axis)
		_play("roll")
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
	if skill and grounded and not using_skill and not attacking:
		using_skill = true
		_play("skill")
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
	if not grounded:
		fall_speed += gravity * delta
		position.y = minf(floor_y, position.y + fall_speed * delta)
		if position.y >= floor_y:
			fall_speed = 0.0
		if not attacking:
			_play("jump" if fall_speed < 0.0 else "fall")
	elif not attacking:
		_play("run" if axis != 0.0 else "idle")

func facing() -> float:
	return art.scale.x

# true while the tail is sweeping in front of the hero
func is_hitting() -> bool:
	if not attacking or player.current_animation != "attack":
		return false
	var at := player.current_animation_position
	return at >= 0.09 and at < 0.27
