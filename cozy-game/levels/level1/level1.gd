# The first level: a mossy road under the fading Tree of Echo.
# Layer pictures, speeds and places come from layout.json (tools/build_level.py).
extends Node2D

const LUMI := preload("res://characters/lumi/lumi.tscn")
const BLOTS := [760.0, 1620.0, 2450.0]

var hero := Hero.new()
var blot: Blot                      # the first one, used by the check scene
var blots: Array[Blot] = []
var camera := Camera2D.new()
var whale: Sprite2D
var length := 2880.0
var time := 0.0
var keys_down := {}

func _ready() -> void:
	var layout: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://levels/level1/layout.json"))
	length = layout.length
	hero.floor_y = layout.ground_y
	hero.max_x = length - 60.0
	for layer: Dictionary in layout.layers:
		_add_layer(layer)
	add_child(_fireflies())
	for x: float in BLOTS:
		var enemy := Blot.new()
		enemy.position = Vector2(x, hero.floor_y)
		enemy.limit_x = length - 30.0
		add_child(enemy)
		blots.append(enemy)
	blot = blots[0]
	hero.position = Vector2(140, hero.floor_y)
	add_child(hero)
	hero.setup(LUMI)
	camera.position = Vector2(480, 270)
	camera.limit_left = 0
	camera.limit_top = 0
	camera.limit_right = int(length)
	camera.limit_bottom = 540
	add_child(camera)
	camera.make_current()
	var hud := CanvasLayer.new()
	var help := Label.new()
	help.position = Vector2(12, 10)
	help.text = "A/D — бег · Пробел — прыжок · J — удар хвостом · Shift — кувырок · E — свет"
	help.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	hud.add_child(help)
	add_child(hud)

func _add_layer(layer: Dictionary) -> void:
	var parallax := Parallax2D.new()
	parallax.scroll_scale = Vector2(layer.scroll, 1.0)
	if layer.repeat > 0:
		parallax.repeat_size = Vector2(layer.repeat, 0)
		parallax.repeat_times = 3
	var sprite := Sprite2D.new()
	sprite.texture = load("res://levels/level1/%s.png" % layer.name)
	sprite.centered = false
	sprite.position = Vector2(layer.x, layer.y)
	parallax.add_child(sprite)
	add_child(parallax)
	if layer.name == "whale":
		whale = sprite

# slow motes of light over the road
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
	hero.step(delta, axis, jump, skill, attack, roll)
	camera.position.x = clampf(hero.position.x, 480.0, length - 480.0)
	# the cloud whale drifts and bobs
	whale.position += Vector2(delta * 5.0, 0)
	whale.position.y = 70.0 + sin(time * 0.6) * 8.0
	if whale.position.x > 1200.0:
		whale.position.x = -240.0
	for enemy in blots:
		enemy.step(delta)
		if hero.is_hitting():
			var ahead := (enemy.position.x - hero.position.x) * hero.facing()
			if ahead > -18.0 and ahead < 100.0 and hero.position.y > enemy.position.y - 50.0:
				enemy.hit(hero.attack_id, hero.position.x)
