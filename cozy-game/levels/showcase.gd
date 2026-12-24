# A small stage to try Lumi: run, jump and attack the blot.
extends Node2D

const LUMI := preload("res://characters/lumi/lumi.tscn")

var hero := Hero.new()
var blot := Blot.new()
var keys_down := {}

func _ready() -> void:
	blot.position = Vector2(500, hero.floor_y)
	add_child(blot)
	hero.position = Vector2(180, hero.floor_y)
	add_child(hero)
	hero.setup(LUMI)
	var help := Label.new()
	help.position = Vector2(12, 10)
	help.text = "Луми, хранительница света\nA/D — бег · Пробел — прыжок · J или левая кнопка — удар хвостом · Shift или K — кувырок · E — вспышка света"
	add_child(help)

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
	hero.step(delta, axis, jump, skill, attack, roll)
	blot.step(delta)
	if hero.is_hitting():
		var ahead := (blot.position.x - hero.position.x) * hero.facing()
		if ahead > -18.0 and ahead < 100.0 and hero.position.y > blot.position.y - 50.0:
			blot.hit(hero.attack_id, hero.position.x)

func _draw() -> void:
	draw_rect(Rect2(0, 0, 960, 540), Color("27344e"))
	draw_rect(Rect2(0, 450, 960, 90), Color("3e684e"))
	draw_rect(Rect2(0, 450, 960, 6), Color("7eb86a"))
