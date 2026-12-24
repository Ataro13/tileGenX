# The first level. Everything you see is a node in level1.tscn: move, copy or
# delete objects there in the editor. This script only adds the hero, the camera,
# the fireflies and the hints.
extends Node2D

const LUMI := preload("res://characters/lumi/lumi.tscn")
const TRAINING := preload("res://levels/level1/training/training.tscn")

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
var talents := Talents.new()
var menu := TalentMenu.new(talents)
var tutorial := Tutorial.new()
var help := Label.new()
var stars: Array[StarShard] = []
var islets: Array[Islet] = []
var walls: Array[Obstacle] = []
var rewarded := {}               # blots that have already given their shard
var light_id := 0                # negative, so a burst never looks like a tail swipe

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
	_add_training()
	_apply_talents()
	camera.position = Vector2(480, 270)
	camera.limit_left = 0
	camera.limit_top = 0
	camera.limit_right = int(length)
	camera.limit_bottom = 540
	add_child(camera)
	camera.make_current()
	add_child(hud)
	help.position = Vector2(12, 512)
	help.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	hud.add_child(help)
	fade.color = Color(0.03, 0.02, 0.08, 0.0)
	fade.size = Vector2(960, 540)
	fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(fade)
	add_child(tutorial)
	add_child(menu)
	menu.learned.connect(_on_learned)
	# coming from the cutscene the level fades in
	if Engine.get_meta("from_intro", false):
		Engine.remove_meta("from_intro")
		fade.color.a = 1.0

# The stars, islets and walls live in training/training.tscn. A level1.tscn that
# was saved before they appeared gets them added here.
func _add_training() -> void:
	if not has_node("Обучение"):
		var training := TRAINING.instantiate()
		training.name = "Обучение"
		add_child(training)
		move_child(training, get_node("Враги").get_index())
	for node in get_node("Обучение").find_children("*", "Sprite2D", true, false):
		if node is StarShard:
			stars.append(node)
		elif node is Islet:
			islets.append(node)
		elif node is Obstacle:
			walls.append(node)

func _apply_talents() -> void:
	hero.can_roll = talents.has("roll")
	hero.can_skill = talents.has("light")
	var keys := "A/D — бег · Пробел — прыжок · J — удар хвостом"
	if hero.can_roll:
		keys += " · Shift — кувырок"
	if hero.can_skill:
		keys += " · E — свет"
	help.text = keys + " · I — таланты · M — звук"

func _on_learned(id: String) -> void:
	_apply_talents()
	sound.play("learn")
	hud.set_stars(talents.stars)
	if id == "heart":
		hud.add_heart()
		health += 1
		hud.set_health(health)

func max_health() -> int:
	return MAX_HEALTH + (1 if talents.has("heart") else 0)

func _gain_star(count := 1) -> void:
	talents.stars += count
	hud.set_stars(talents.stars)
	sound.play("star")

func _on_hero(action: String) -> void:
	sound.play(action)
	if action == "light":
		_burst_light()

# The light reaches walls of darkness and blots around her.
func _burst_light() -> void:
	var reach := 280.0 if talents.has("glow") else 180.0
	light_id -= 1
	for wall in walls:
		if wall.kind == "тьма" and absf(wall.position.x - hero.position.x) < reach:
			wall.dispel()
	for enemy in blots:
		if absf(enemy.position.x - hero.position.x) < reach:
			_strike(enemy, light_id, 2 if talents.has("glow") else 1)

func _strike(enemy: Blot, id: int, power: int) -> void:
	if not enemy.hit(id, hero.position.x, power):
		return
	sound.play("blot_hit" if enemy.alive() else "blot_pop")
	if not enemy.alive() and not rewarded.has(enemy):
		rewarded[enemy] = true
		_gain_star()

func _standing_height() -> float:
	var height := ground_y
	for islet in islets:
		if absf(hero.position.x - islet.position.x) < islet.half_width and hero.position.y <= islet.position.y + 1.0:
			height = minf(height, islet.position.y)
	return height

func _hint() -> String:
	var x := hero.position.x
	if hero.dead:
		return ""
	for wall in walls:
		if wall.gone or absf(x - wall.position.x) > 230.0 or x > wall.position.x:
			continue
		if wall.kind == "колючки":
			return "Shift — кувырок. Прокатитесь под колючками!" if talents.has("roll") else "Колючки не перепрыгнуть. Нажмите I и откройте Кувырок (3 осколка)."
		return "Нажмите E — свет разгонит тьму." if talents.has("light") else "Тьму хвостом не ударить. Нажмите I и откройте Свет (4 осколка)."
	for enemy in blots:
		if enemy.alive() and not rewarded.has(enemy) and absf(enemy.position.x - x) < 220.0:
			return "Клякса! J или клик — удар хвостом. Прыжком её можно обойти."
	if not talents.has("roll") and talents.stars >= 3:
		return "Осколков хватает! Нажмите I — откройте Кувырок в Древе талантов."
	if x < 430.0:
		return "A / D — идти. Соберите осколки звёзд: за них открываются навыки."
	if x < 720.0:
		return "Пробел — прыжок. На островки можно запрыгнуть."
	if x > length - 220.0:
		return "Конец тестового участка. Дальше уровень ещё строится."
	return ""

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
	if _pressed_now("menu", Input.is_physical_key_pressed(KEY_I)) or menu.visible and Input.is_physical_key_pressed(KEY_ESCAPE):
		toggle_menu()
	if menu.visible:
		# remember what is held, so closing the menu does not make her jump or strike
		_pressed_now("jump", Input.is_physical_key_pressed(KEY_SPACE))
		_pressed_now("attack", attack)
		return
	if not hero.can_roll and (Input.is_physical_key_pressed(KEY_SHIFT) or Input.is_physical_key_pressed(KEY_K)) \
			or not hero.can_skill and Input.is_physical_key_pressed(KEY_E):
		tutorial.say("Этот навык ещё не открыт. Нажмите I — Древо талантов.")
	tick(delta, float(right) - float(left),
		_pressed_now("jump", Input.is_physical_key_pressed(KEY_SPACE)),
		_pressed_now("skill", Input.is_physical_key_pressed(KEY_E)),
		_pressed_now("attack", attack),
		_pressed_now("roll", Input.is_physical_key_pressed(KEY_SHIFT) or Input.is_physical_key_pressed(KEY_K)))

func toggle_menu() -> void:
	if hero.dead and not menu.visible:
		return
	menu.toggle()
	hero.process_mode = Node.PROCESS_MODE_DISABLED if menu.visible else Node.PROCESS_MODE_INHERIT
	sound.play("pop")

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
		knock *= pow(0.004, delta)
	var before := hero.position.x
	if absf(knock) > 5.0:
		hero.position.x = clampf(hero.position.x + knock * delta, hero.min_x, hero.max_x)
	hero.floor_y = _standing_height()
	hero.step(delta, axis, jump, skill, attack, roll)
	for wall in walls:
		wall.step(delta)
		hero.position.x = wall.block(before, hero.position.x, hero.rolling, hero.facing())
	for shard in stars:
		shard.step(delta)
		if not shard.taken and not hero.dead and absf(shard.position.x - hero.position.x) < 30.0 \
				and absf(shard.position.y - (hero.position.y - 40.0)) < 48.0:
			shard.take()
			_gain_star()
	tutorial.show_hint(delta, _hint())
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
				_strike(enemy, hero.attack_id, 2 if talents.has("power") else 1)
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
	health = max_health()
	hud.set_health(health)
	knock = 0.0
	invulnerable = 1.4
	hero.position = Vector2(get_node("Старт").position.x, ground_y)
	hero.revive()
	camera.position.x = clampf(hero.position.x, 480.0, length - 480.0)
	sound.play("revive")
	sound.tune("music_island")
