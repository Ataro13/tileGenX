# A small stage to try Lumi: run, jump, attack the blot and talk to Nix.
extends Node2D

const LUMI := preload("res://characters/lumi/lumi.tscn")
const NIX := preload("res://characters/nix/nix.tscn")
const TALK := [
	"Луми: Я уверена, что там спрятано сокровище!\nНикс: В прошлый раз там была огромная улитка.\nЛуми: Но она выглядела подозрительно богато!",
	"Никс: Видела кляксу? Стукни её хвостом.\nЛуми: А ты?\nНикс: А я буду морально поддерживать.",
	"Луми: Ты опять стоишь на месте?\nНикс: Я исследую. Очень глубоко.\nЛуми: Свои ботинки?\nНикс: Они многое повидали."]

var hero := Hero.new()
var blot := Blot.new()
var nix: Node2D
var speech := Label.new()
var talk_index := -1
var near_nix := false
var keys_down := {}

func _ready() -> void:
	nix = NIX.instantiate()
	nix.position = Vector2(540, hero.floor_y)
	nix.scale.x = -1
	add_child(nix)
	blot.position = Vector2(330, hero.floor_y)
	add_child(blot)
	hero.position = Vector2(120, hero.floor_y)
	add_child(hero)
	hero.setup(LUMI)
	var help := Label.new()
	help.position = Vector2(12, 10)
	help.text = "Луми, хранительница света\nA/D — бег · Пробел — прыжок · J или левая кнопка — удар хвостом · E — вспышка света"
	add_child(help)
	speech.position = Vector2(200, 160)
	speech.size = Vector2(430, 80)
	speech.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	speech.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	speech.add_theme_font_size_override("font_size", 13)
	speech.visible = false
	add_child(speech)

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
		_pressed_now("attack", attack))

func tick(delta: float, axis: float, jump: bool, skill: bool, attack: bool) -> void:
	hero.step(delta, axis, jump, skill, attack)
	blot.step(delta)
	if hero.is_hitting():
		var ahead := (blot.position.x - hero.position.x) * hero.facing()
		if ahead > -12.0 and ahead < 52.0 and hero.position.y > blot.position.y - 34.0:
			blot.hit(hero.attack_id, hero.position.x)
	var near := absf(hero.position.x - nix.position.x) < 80.0
	if near and not near_nix:
		talk_index = (talk_index + 1) % TALK.size()
		speech.text = TALK[talk_index]
	near_nix = near
	speech.visible = near

func _draw() -> void:
	draw_rect(Rect2(0, 0, 640, 360), Color("27344e"))
	draw_rect(Rect2(0, 300, 640, 60), Color("3e684e"))
	draw_rect(Rect2(0, 300, 640, 4), Color("7eb86a"))
