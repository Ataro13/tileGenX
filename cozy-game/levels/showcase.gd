# A stage for trying the heroes: A/D or arrows, Space, E (skill), Tab (switch).
extends Node2D

const HEROES := [
	{"name": "Луми, хранитель света", "scene": preload("res://characters/lumi/lumi.tscn"), "skill": "вспышка света"},
	{"name": "Никс, хранитель природы", "scene": preload("res://characters/nix/nix.tscn"), "skill": "росток-батут"}]

var hero := Hero.new()
var chosen := 0
var label := Label.new()
var keys_down := {}

func _ready() -> void:
	hero.position = Vector2(320, hero.floor_y)
	add_child(hero)
	label.position = Vector2(12, 10)
	add_child(label)
	choose(0)

func choose(index: int) -> void:
	chosen = index
	hero.setup(HEROES[index].scene)
	label.text = "%s\nA/D — бег · Пробел — прыжок · E — %s · Tab — другой герой" % [HEROES[index].name, HEROES[index].skill]

func _pressed_now(key: Key) -> bool:
	var down := Input.is_physical_key_pressed(key)
	var was: bool = keys_down.get(key, false)
	keys_down[key] = down
	return down and not was

func _physics_process(delta: float) -> void:
	var right := Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT)
	var left := Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT)
	if _pressed_now(KEY_TAB):
		choose(1 - chosen)
	hero.step(delta, float(right) - float(left), _pressed_now(KEY_SPACE), _pressed_now(KEY_E))

func _draw() -> void:
	draw_rect(Rect2(0, 0, 640, 360), Color("27344e"))
	draw_rect(Rect2(0, 300, 640, 60), Color("3e684e"))
	draw_rect(Rect2(0, 300, 640, 4), Color("7eb86a"))
