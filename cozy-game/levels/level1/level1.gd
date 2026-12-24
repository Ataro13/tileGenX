# The first level. Everything you see is a node in level1.tscn: move, copy or
# delete objects there in the editor. This script only adds the hero, the camera,
# the fireflies and the hints.
extends Node2D

const LUMI := preload("res://characters/lumi/lumi.tscn")

@export var length := 2880.0        # how far Lumi can walk
@export var ground_y := 450.0       # where her feet stand

var hero := Hero.new()
var blot: Blot                      # the first one, used by the check scene
var blots: Array[Blot] = []
var camera := Camera2D.new()
var whale: Sprite2D
var whale_home := Vector2.ZERO
var time := 0.0
var keys_down := {}
const MAX_HEALTH := 3
var health := MAX_HEALTH
var invulnerable := 0.0
var knock := 0.0
var hud := Hud.new(MAX_HEALTH)
var fade := ColorRect.new()
var sound := Sound.new()
var down_time := 0.0             # > 0 while Lumi lies fainted
const DOWN_SECONDS := 2.8

func _ready() -> void:
	hero.floor_y = ground_y
	hero.max_x = length - 60.0
	whale = get_node_or_null("Китенок/Кит")
	if whale:
		whale_home = whale.position
	add_child(_fireflies())
	for child in get_node("Враги").get_children():
		if child is Blot:
			child.limit_x = length - 30.0
			blots.append(child)
	blot = blots[0] if blots else null
	hero.position = Vector2(get_node("Старт").position.x, ground_y)
	add_child(hero)
	hero.setup(LUMI)
	add_child(sound)
	sound.tune("music_island")
	hero.did.connect(_on_hero)
	camera.position = Vector2(480, 270)
	camera.limit_left = 0
	camera.limit_top = 0
	camera.limit_right = int(length)
	camera.limit_bottom = 540
	add_child(camera)
	camera.make_current()
	add_child(hud)
	var help := Label.new()
	help.position = Vector2(12, 512)
	help.text = "A/D — бег · Пробел — прыжок · J — удар хвостом · Shift — кувырок · E — свет · M — звук"
	help.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	hud.add_child(help)
	fade.color = Color(0.03, 0.02, 0.08, 0.0)
	fade.size = Vector2(960, 540)
	fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(fade)
	# coming from the cutscene the level fades in
	if Engine.get_meta("from_intro", false):
		Engine.remove_meta("from_intro")
		fade.color.a = 1.0

func _on_hero(action: String) -> void:
	if action == "step":
		sound.play("step", -4.0, randf_range(0.85, 1.15))
	else:
		sound.play(action)

func _fireflies() -> CPUParticles2D:
	var motes := CPUParticles2D.new()
	motes.position = Vector2(length / 2, 390)
	motes.amount = 90
	motes.lifetime = 7.0
	motes.preprocess = 7.0
	motes.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	motes.emission_rect_extents = Vector2(length / 2, 60)
	motes.gravity = Vector2(0, -2)
	motes.spread = 180.0
	motes.initial_velocity_min = 3.0
	motes.initial_velocity_max = 12.0
	motes.scale_amount_min = 1.0
	motes.scale_amount_max = 2.0
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0.0, 0.3, 0.7, 1.0])
	fade.colors = PackedColorArray([Color(1, 0.9, 0.55, 0), Color(1, 0.9, 0.55, 0.9), Color(1, 0.9, 0.55, 0.7), Color(1, 0.9, 0.55, 0)])
	motes.color_ramp = fade
	return motes

func _pressed_now(id: String, down: bool) -> bool:
	var was: bool = keys_down.get(id, false)
	keys_down[id] = down
	return down and not was

func _physics_process(delta: float) -> void:
	var right := Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT)
	var left := Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT)
	var attack := Input.is_physical_key_pressed(KEY_J) or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
	tick(delta, float(right) - float(left),
		_pressed_now("jump", Input.is_physical_key_pressed(KEY_SPACE)),
		_pressed_now("skill", Input.is_physical_key_pressed(KEY_E)),
		_pressed_now("attack", attack),
		_pressed_now("roll", Input.is_physical_key_pressed(KEY_SHIFT) or Input.is_physical_key_pressed(KEY_K)))

func tick(delta: float, axis: float, jump: bool, skill: bool, attack: bool, roll := false) -> void:
	time += delta
	if down_time > 0.0:
		# darken over the last moment, then wake up at the start
		down_time -= delta
		fade.color.a = clampf(1.0 - down_time / 0.7, 0.0, 1.0)
		if down_time <= 0.0:
			_revive()
	else:
		fade.color.a = maxf(0.0, fade.color.a - delta * 1.5)
	if absf(knock) > 5.0:
		hero.position.x = clampf(hero.position.x + knock * delta, hero.min_x, hero.max_x)
		knock *= pow(0.004, delta)
	hero.step(delta, axis, jump, skill, attack, roll)
	camera.position.x = clampf(hero.position.x, 480.0, length - 480.0)
	# the cloud whale drifts and bobs around the place it was put
	if whale:
		whale.position.x += delta * 5.0
		whale.position.y = whale_home.y + sin(time * 0.6) * 8.0
		if whale.position.x > 1200.0:
			whale.position.x = -240.0
	for enemy in blots:
		enemy.step(delta)
		if hero.is_hitting():
			var ahead := (enemy.position.x - hero.position.x) * hero.facing()
			if ahead > -18.0 and ahead < 100.0 and hero.position.y > enemy.position.y - 50.0:
				if enemy.hit(hero.attack_id, hero.position.x):
					sound.play("blot_hit" if enemy.alive() else "blot_pop")
	_touch_blots(delta)

# A blot that touches Lumi takes a heart. Rolling slips through.
func _touch_blots(delta: float) -> void:
	invulnerable = maxf(0.0, invulnerable - delta)
	hero.modulate.a = 0.35 if invulnerable > 0.0 and fmod(invulnerable, 0.16) < 0.08 else 1.0
	if invulnerable > 0.0 or hero.rolling or hero.dead:
		return
	for enemy in blots:
		if enemy.alive() and absf(enemy.position.x - hero.position.x) < 28.0 and hero.position.y > enemy.position.y - 26.0:
			hurt(enemy.position.x)
			return

func hurt(from_x: float) -> void:
	if hero.dead:
		return
	health -= 1
	hud.set_health(health)
	knock = 320.0 if hero.position.x >= from_x else -320.0
	sound.play("hurt")
	if health > 0:
		invulnerable = 1.4
		hero.take_hit()
		return
	# no game over: she faints, then wakes up again at the start with full hearts
	invulnerable = 0.0
	knock *= 0.5
	down_time = DOWN_SECONDS
	hero.die()
	sound.play("defeat")
	sound.fade_music(1.0)

func _revive() -> void:
	health = MAX_HEALTH
	hud.set_health(health)
	knock = 0.0
	invulnerable = 1.4
	hero.position = Vector2(get_node("Старт").position.x, ground_y)
	hero.revive()
	camera.position.x = clampf(hero.position.x, 480.0, length - 480.0)
	sound.play("revive")
	sound.tune("music_island")
