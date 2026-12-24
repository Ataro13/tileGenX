# Movement shared by both heroes. The picture and its animations live in the
# "art" scene (lumi.tscn or nix.tscn); tune the numbers in the Inspector.
class_name Hero
extends Node2D

@export var run_speed := 150.0
@export var jump_speed := 340.0
@export var gravity := 900.0
@export var floor_y := 300.0

var art: Node2D
var player: AnimationPlayer
var fall_speed := 0.0
var using_skill := false

func setup(scene: PackedScene) -> void:
	if art != null:
		art.queue_free()
	art = scene.instantiate()
	add_child(art)
	player = art.get_node("AnimationPlayer")
	using_skill = false
	_play("idle")

func _play(anim: String) -> void:
	if player.current_animation != anim:
		player.play(&"RESET")
		player.advance(0.0)
		player.play(anim)

# axis: -1, 0 or 1
func step(delta: float, axis: float, jump: bool, skill: bool) -> void:
	var grounded := position.y >= floor_y
	if using_skill and not player.is_playing():
		using_skill = false
	if skill and grounded and not using_skill:
		using_skill = true
		_play("skill")
	if using_skill:
		return
	if axis != 0.0:
		art.scale.x = signf(axis)
	position.x = clampf(position.x + axis * run_speed * delta, 40.0, 600.0)
	if jump and grounded:
		fall_speed = -jump_speed
		position.y -= 1.0
		grounded = false
	if not grounded:
		fall_speed += gravity * delta
		position.y = minf(floor_y, position.y + fall_speed * delta)
		if position.y >= floor_y:
			fall_speed = 0.0
		_play("jump" if fall_speed < 0.0 else "fall")
	else:
		_play("run" if axis != 0.0 else "idle")
