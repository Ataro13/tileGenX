# The opening: Lumi naps in her hammock, the ground shakes, she runs outside.
# The room, the hammock and the door are nodes in intro.tscn and can be moved there.
# Space / Enter / click - next line, Esc - skip.
extends Node2D

signal finished

const LUMI := preload("res://characters/lumi/lumi.tscn")
const NEXT := "res://levels/level1/level1.tscn"
const QUAKE_AT := 3.5
const WAKE_AT := 4.8
const LINES := [
	"Ой!.. Что это было?!",
	"Всё трясётся… Неужели это Древо? Надо бежать!"]

var hero := Hero.new()
var phase := "sleep"            # sleep, talk, run, leave, done
var time := 0.0
var line := 0
var line_time := 0.0
var shake := 0.0
var camera := Camera2D.new()
var dialog := Panel.new()
var words := Label.new()
var fade := ColorRect.new()
var dust := CPUParticles2D.new()
var snores: Array[Label] = []
var keys_down := {}
@onready var hammock: Sprite2D = $Гамак

func _ready() -> void:
	camera.position = Vector2(480, 270)
	add_child(camera)
	camera.make_current()
	for i in 3:
		var z := Label.new()
		z.text = "z" if i < 2 else "Z"
		z.add_theme_font_size_override("font_size", 16 + i * 4)
		add_child(z)
		snores.append(z)
	hero.floor_y = $Пол.position.y
	hero.min_x = 0.0
	hero.max_x = 960.0
	hero.position = Vector2($Спрыгнуть.position.x, $Спрыгнуть.position.y)
	hero.visible = false
	add_child(hero)
	hero.setup(LUMI)
	_add_dust()
	_add_dialog()

func _add_dust() -> void:
	dust.position = Vector2(480, -10)
	dust.amount = 80
	dust.lifetime = 1.6
	dust.emitting = false
	dust.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	dust.emission_rect_extents = Vector2(440, 6)
	dust.direction = Vector2(0, 1)
	dust.spread = 8.0
	dust.gravity = Vector2(0, 500)
	dust.initial_velocity_min = 20.0
	dust.initial_velocity_max = 90.0
	dust.scale_amount_min = 2.0
	dust.scale_amount_max = 4.0
	dust.color = Color("d8b98a")
	add_child(dust)

func _add_dialog() -> void:
	var ui := CanvasLayer.new()
	add_child(ui)
	var box := StyleBoxFlat.new()
	box.bg_color = Color(0.1, 0.07, 0.2, 0.95)
	box.border_color = Color("e8b054")
	box.set_border_width_all(3)
	box.set_corner_radius_all(12)
	dialog.add_theme_stylebox_override("panel", box)
	dialog.position = Vector2(170, 440)
	dialog.size = Vector2(620, 82)
	dialog.visible = false
	var face := TextureRect.new()
	face.texture = load("res://ui/portrait.png")
	face.position = Vector2(12, 9)
	dialog.add_child(face)
	words.position = Vector2(92, 8)
	words.size = Vector2(512, 66)
	words.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.add_theme_font_size_override("font_size", 18)
	words.add_theme_color_override("font_color", Color("fff4d6"))
	dialog.add_child(words)
	ui.add_child(dialog)
	var skip := Label.new()
	skip.text = "Пробел — дальше · Esc — пропустить"
	skip.position = Vector2(690, 8)
	skip.add_theme_font_size_override("font_size", 12)
	ui.add_child(skip)
	fade.color = Color(0.03, 0.02, 0.08, 1.0)
	fade.size = Vector2(960, 540)
	fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(fade)

func _pressed_now(id: String, down: bool) -> bool:
	var was: bool = keys_down.get(id, false)
	keys_down[id] = down
	return down and not was

func _physics_process(delta: float) -> void:
	var next := Input.is_physical_key_pressed(KEY_SPACE) or Input.is_physical_key_pressed(KEY_ENTER) or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
	tick(delta, _pressed_now("next", next), _pressed_now("skip", Input.is_physical_key_pressed(KEY_ESCAPE)))

func tick(delta: float, next: bool, skip: bool) -> void:
	if phase == "done":
		return
	time += delta
	if skip:
		_finish()
		return
	if phase != "leave":
		fade.color.a = maxf(0.0, 1.0 - time / 0.9)

	# the earthquake: a hard jolt that settles into a tremble
	if time >= QUAKE_AT:
		var since := time - QUAKE_AT
		shake = maxf(1.5, 9.0 - since * 4.0) if since < 5.0 else 1.0
		dust.emitting = since < 3.0
	camera.offset = Vector2(randf_range(-shake, shake), randf_range(-shake, shake)).round()
	var swing := 0.02 + (0.12 * exp(-(time - QUAKE_AT) * 0.6) if time >= QUAKE_AT else 0.0)
	hammock.rotation = sin(time * (5.0 if time >= QUAKE_AT else 1.6)) * swing

	for i in snores.size():
		var t := fmod(time * 0.6 + i / 3.0, 1.0)
		snores[i].visible = phase == "sleep" and time < QUAKE_AT
		snores[i].position = $Храп.position + Vector2(t * 46, -t * 56)
		snores[i].modulate.a = sin(t * PI)

	match phase:
		"sleep":
			if time >= WAKE_AT:
				phase = "talk"
				hammock.texture = load("res://levels/intro/hammock_awake.png")
				_say(0)
		"talk":
			line_time += delta
			words.visible_characters = int(line_time * 34.0)
			if next and words.visible_characters < words.text.length():
				line_time = 99.0
			elif next or line_time > 4.0 and line_time < 90.0 or line_time > 103.0:
				if line + 1 < LINES.size():
					_say(line + 1)
				else:
					phase = "run"
					dialog.visible = false
					hammock.texture = load("res://levels/intro/hammock_empty.png")
					hero.visible = true
		"run":
			var door: float = $Дверь.position.x
			hero.step(delta, 1.0 if hero.position.y >= hero.floor_y else 0.4, false, false)
			if hero.position.x >= door:
				phase = "leave"
				time = maxf(time, 0.0)
				line_time = 0.0
		"leave":
			line_time += delta
			hero.modulate.a = maxf(0.0, 1.0 - line_time / 0.4)
			fade.color.a = minf(1.0, line_time / 0.7)
			if line_time >= 0.8:
				_finish()

func _say(index: int) -> void:
	line = index
	line_time = 0.0
	words.text = LINES[index]
	words.visible_characters = 0
	dialog.visible = true

func _finish() -> void:
	phase = "done"
	finished.emit()
	if get_tree().current_scene == self:
		Engine.set_meta("from_intro", true)
		get_tree().change_scene_to_file(NEXT)
