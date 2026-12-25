# The first level. Everything you see is a node in level1.tscn: move, copy or
# delete objects there in the editor. This script only adds the hero, the camera,
# the fireflies and the hints.
extends Node2D

const LUMI := preload("res://characters/lumi/lumi.tscn")
const LIGHT_COOLDOWN := 7.0
const LEVEL := 1
# How far away each layer of distant things is: 0 hangs still on the screen, 1 moves
# with the ground. Smaller is farther.
const DEPTH := {"Небо": 0.0, "Горы": 0.1, "ДальниеДомики": 0.2, "Древо": 0.16, "Китенок": 0.2, "Острова": 0.3}
# the night air between: the farther, the bluer and dimmer (white = no haze)
const HAZE := {"Небо": Color.WHITE, "Горы": Color.WHITE, "ДальниеДомики": Color(0.66, 0.68, 0.9),
	"Древо": Color(0.82, 0.83, 0.98), "Китенок": Color(0.76, 0.79, 0.96), "Острова": Color(0.77, 0.79, 0.95)}
# whole strips (the sky, the repeating mountains): every piece shares one anchor,
# so the pieces keep their editor spacing instead of bunching up as the camera moves
const STRIPS := {"Небо": true, "Горы": true}
var bottom := 800                # the lowest the camera looks, from the painted ground
var top := 0

@export var length := 2880.0        # how far Lumi can walk
@export var ground_y := 450.0       # where her feet stand

var hero := Hero.new()
var blot: Blot                      # the first one, used by the check scene
var blots: Array[Blot] = []
var camera := Camera2D.new()
var far := []                    # [picture, place in the editor, depth, camera x it was placed for]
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
var owl := Owl.new()
var owl_points: Array = []           # OwlPoint markers from the scene, left to right
var dialog := Dialog.new()
var skills := SkillBar.new(talents)
var told := {}                   # things the owl has already explained
var help := Label.new()
var stars: Array[StarShard] = []
var islets: Array[Islet] = []
var walls: Array[Obstacle] = []
var rewarded := {}               # blots that have already given their shard
var lesson_lines: Array = []
var light_wait := 0.0            # seconds until the light can be cast again
var vines: Array[Vine] = []
var spikes: Array[WoodSpikes] = []
var bouncers: Array[MushroomTrampoline] = []
var waterfalls: Array[Sprite2D] = []
var lanterns: Array[Checkpoint] = []
var wake := Vector2.ZERO         # where Lumi wakes up after fainting
var map := LevelMap.new()
var safe := Vector2.ZERO         # last firm ground, for climbing back out of a pit
var pause := PauseMenu.new()
var light_id := 0                # negative, so a burst never looks like a tail swipe

func _ready() -> void:
	_add_layout()
	hero.floor_y = ground_y
	hero.max_x = length - 60.0
	_place_far()
	add_child(_fireflies())
	for child in get_node("Враги").get_children():
		if child is Blot:
			child.limit_x = length - 30.0
			blots.append(child)
	blot = blots[0] if blots else null
	hero.position = get_node("Старт").position
	var under := map.floor_at(hero.position.x, hero.position.y, 40.0)
	hero.floor_y = under if under < LevelMap.NOTHING else hero.position.y
	add_child(hero)
	hero.setup(LUMI)
	add_child(sound)
	sound.tune("music_island")
	hero.did.connect(_on_hero)
	hero.islets = islets
	hero.vines = vines
	hero.map = map
	wake = hero.position
	safe = hero.position
	_apply_talents()
	camera.position = Vector2(480, 270)
	camera.limit_left = 0
	camera.limit_top = top
	camera.limit_right = int(length)
	camera.limit_bottom = bottom
	add_child(camera)
	camera.make_current()
	add_child(hud)
	help.text = "A/D — бег · Пробел — прыжок (двойной — талант Древа) · W/S — уступы и лианы · Esc — меню"
	help.add_theme_font_size_override("font_size", 13)
	help.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	# the hint hugs the lower right corner, however long the words are
	help.position = Vector2(940.0 - help.get_minimum_size().x, 514)
	hud.add_child(help)
	fade.color = Color(0.03, 0.02, 0.08, 0.0)
	fade.size = Vector2(960, 540)
	fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(fade)
	add_child(dialog)
	hud.add_child(skills)
	add_child(owl)
	owl.z_index = 1
	move_child(owl, hero.get_index())
	add_child(menu)
	menu.learned.connect(_on_learned)
	add_child(pause)
	pause.snapshot = snapshot
	pause.closed.connect(_on_resume)
	if Engine.has_meta("load"):
		restore(Engine.get_meta("load"))
		Engine.remove_meta("load")
		fade.color.a = 1.0
	# coming from the cutscene the level fades in
	if Engine.get_meta("from_intro", false):
		Engine.remove_meta("from_intro")
		fade.color.a = 1.0

# The painted layers and the objects on them are under the node "Уровень".
# The distance effect that keeps your placing. The layers themselves are stopped and
# their pictures are shifted here: each one is exactly where you put it when the camera
# is there (what is on the first screen - at the start of the level), and lags behind
# the ground as the camera moves on.
func _place_far() -> void:
	for name in DEPTH:
		var layer := get_node_or_null(NodePath(name)) as Node2D
		if layer == null:
			continue
		if layer is Parallax2D:      # plain Node2D groups need no stopping; old scenes may still use Parallax2D
			var parallax := layer as Parallax2D
			parallax.scroll_offset = parallax.position
			parallax.scroll_scale = Vector2.ONE
		var tint: Color = HAZE.get(name, Color.WHITE)
		if tint != Color.WHITE:      # sky and mountains keep the modulate set in the editor
			layer.modulate = tint
		var strip_anchor := 480.0
		if STRIPS.has(name):
			for child in layer.get_children():
				if child is Node2D:
					var sx: float = layer.position.x + (child as Node2D).position.x
					strip_anchor = 480.0 if sx < 960.0 else sx
					break
		for child in layer.get_children():
			if child is Node2D:
				var picture := child as Node2D
				var x: float = layer.position.x + picture.position.x
				var anchor: float = strip_anchor if STRIPS.has(name) else (480.0 if x < 960.0 else x)
				far.append([picture, picture.position, DEPTH[name], anchor])

func _process(_delta: float) -> void:
	for item in far:
		var picture: Node2D = item[0]
		var seen := Vector2(camera.position.x - item[3], camera.position.y - 270.0)
		var at: Vector2 = item[1] + Vector2(seen.x * (1.0 - item[2]), seen.y)
		if str(picture.name).begins_with("Кит"):      # the cloud whales drift and bob
			at += Vector2(sin(time * 0.05) * 160.0, sin(time * 0.6) * 8.0)
		picture.position = at

func _add_layout() -> void:
	# a group dragged as a whole: hand its shift down to the things in it
	for name in ["Уровень", "Декорации", "Враги"]:
		_flatten(get_node_or_null(NodePath(name)), Vector2.ZERO)
	var ground: TileMapLayer = get_node("Уровень/Земля")
	var used := ground.get_used_rect()
	var cell := ground.tile_set.tile_size
	length = maxf(length, used.end.x * cell.x)
	bottom = maxi(800, used.end.y * cell.y)  # tall painted levels: the camera really goes down there
	top = mini(0, used.position.y * cell.y)
	for node in get_node("Уровень").find_children("*", "", true, false):
		if node is TileMapLayer:
			map.add(node)
		elif node is StarShard:
			stars.append(node)
		elif node is Islet:
			islets.append(node)
		elif node is Obstacle:
			walls.append(node)
		elif node is Vine:
			vines.append(node)
		elif node is Checkpoint:
			lanterns.append(node)
		elif node is OwlPoint:
			owl_points.append(node)
		elif node is WoodSpikes:
			spikes.append(node)
		elif node is MushroomTrampoline:
			bouncers.append(node)
		elif node is Blot:
			node.limit_x = length - 30.0
			blots.append(node)
		elif node is Sprite2D and node.hframes > 1:
			waterfalls.append(node)
	owl_points.sort_custom(func(a, b): return a.position.x < b.position.x)

func _flatten(node: Node, shift: Vector2) -> void:
	if node == null:
		return
	var plain: bool = node.get_class() == "Node2D" and (node.get_script() == null or node.name == &"Уровень")
	if plain:
		shift += node.position
		node.position = Vector2.ZERO
		for child in node.get_children():
			_flatten(child, shift)
	elif node is Node2D:
		node.position += shift

# what goes into a save slot
func snapshot() -> Dictionary:
	var root := get_node("Уровень")
	var paths := func(things: Array, done: Callable) -> Array:
		return things.filter(done).map(func(n: Node) -> String: return str(root.get_path_to(n)))
	return {"level": LEVEL, "health": maxi(1, health), "stars": talents.stars, "talents": talents.open.keys(),
		"told": told.keys(), "taken": paths.call(stars, func(s): return s.taken),
		"beaten": paths.call(blots, func(b): return not b.alive()),
		"cleared": paths.call(walls, func(w): return w.gone)}

# a loaded save: the level from its start, with everything she had
func restore(data: Dictionary) -> void:
	var root := get_node("Уровень")
	talents.stars = int(data.get("stars", 0))
	for id in data.get("talents", []):
		if Talents.LIST.has(id):
			talents.open[id] = true
	if talents.has("heart") and hud.hearts.size() < max_health():
		hud.add_heart()
	health = clampi(int(data.get("health", MAX_HEALTH)), 1, max_health())
	for id in data.get("told", []):
		told[id] = true
	# (objects moved, added or deleted in the editor since the save are just skipped)
	for path in data.get("taken", []):
		var shard := root.get_node_or_null(NodePath(path)) as StarShard
		if shard:
			shard.take()
	for path in data.get("beaten", []):
		var enemy := root.get_node_or_null(NodePath(path)) as Blot
		if enemy:
			enemy.vanish()
			rewarded[enemy] = true
	for path in data.get("cleared", []):
		var wall := root.get_node_or_null(NodePath(path)) as Obstacle
		if wall:
			wall.gone = true
			wall.visible = false
	hud.set_health(health)
	hud.set_stars(talents.stars)
	_apply_talents()

# keys still held from the menu must not make her jump or strike
func _on_resume() -> void:
	for id in ["esc", "jump", "attack", "enter", "skill", "roll", "menu"]:
		keys_down[id] = true

func _apply_talents() -> void:
	hero.can_roll = talents.has("roll")
	hero.can_double = talents.has("double")
	hero.can_skill = talents.has("light") and light_wait <= 0.0
	skills.refresh()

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
	sound.play({"grab": "land", "pull": "jump", "slide": "roll"}.get(action, action))
	if action == "light":
		light_wait = LIGHT_COOLDOWN
		hero.can_skill = false
		_burst_light()

# The light reaches walls of darkness and blots around her.
func _burst_light() -> void:
	var reach := 280.0 if talents.has("glow") else 180.0
	light_id -= 1
	for wall in walls:
		if wall.kind == "дым" and absf(wall.position.x - hero.position.x) < reach:
			wall.dispel()
	for enemy in blots:
		if enemy.position.distance_to(hero.position) < reach:
			_strike(enemy, light_id, 2 if talents.has("glow") else 1)

func _strike(enemy: Blot, id: int, power: int) -> void:
	if not enemy.hit(id, hero.position.x, power):
		return
	sound.play("blot_hit" if enemy.alive() else "blot_pop")
	if not enemy.alive() and not rewarded.has(enemy):
		rewarded[enemy] = true
		_gain_star()

# A hint from a point dragged in the editor: the owl appears exactly at the marker.
func _point_lesson() -> Dictionary:
	for point in owl_points:
		if not point.active or told.has(point.lesson_id):
			continue
		if absf(hero.position.x - point.position.x) > point.trigger_radius \
				or absf(hero.position.y - point.position.y) > 240.0:
			continue
		var words: Array = point.hint_lines()
		if words.is_empty():
			continue
		if Talents.LIST.has(point.skill_hint) and not talents.has(point.skill_hint):
			var skill: String = point.skill_hint
			var cost: int = Talents.LIST[skill].cost
			var reminder := "Нажми I и открой «%s» — это %d осколка." % [Talents.LIST[skill].name, cost]
			if talents.stars < cost:
				reminder += " Осколков пока мало. Поищи их позади."
			words.insert(words.size() - 1 if words.size() > 1 else 1, reminder)
		return {"id": point.lesson_id, "lines": words, "at": point.position + point.owl_offset}
	return {}

# What the owl wants to say here: {id, lines, limit} (or "at" for a point), or nothing.
func _lesson() -> Dictionary:
	if not owl_points.is_empty():
		return _point_lesson()
	var x := hero.position.x
	if not told.has("start"):
		return {"id": "start", "lines": [
			"Ух-ху! Проснулась, Луми? Землетрясение перевернуло весь остров.",
			"A и D — идти, Пробел — прыжок. Собирай осколки звёзд — ими растёт Древо.",
			"Глубже в лесу Древо научит тебя второму прыжку. Ух-ху!"]}
	if not told.has("blot"):
		for enemy in blots:
			var ahead := enemy.position.x - x
			if enemy.alive() and ahead > 0.0 and ahead < 250.0:
				return {"id": "blot", "limit": enemy.position.x - 70.0, "lines": [
					"Клякса забвения! Ударь её хвостом: J или клик. Трёх раз хватит."]}
	for wall in walls:
		var id: String = wall.kind
		if told.has(id) or wall.gone or x > wall.position.x or wall.position.x - x > 300.0:
			continue
		var skill := "roll" if id == "колючки" else "light"
		var cost: int = Talents.LIST[skill].cost
		var lines: Array = ["Колючие лозы! Пешком не пройти, но внизу есть лаз."] if id == "колючки" \
			else ["Дым забвения. Хвост его не берёт, ему страшен только свет."]
		if not talents.has(skill):
			lines.append("Нажми I и открой «%s» — это %d осколка." % [Talents.LIST[skill].name, cost])
			if talents.stars < cost:
				lines.append("Осколков пока мало. Поищи их позади.")
		lines.append("Shift — и кувырком вперёд! Так же пролезешь в низкие норы." if id == "колючки"
			else "Нажми E. Потом свет набирается заново — следи за жёлтой полоской.")
		return {"id": id, "limit": wall.position.x - wall.half_width - 40.0, "lines": lines}
	if not told.has("ledge"):
		for islet in islets:
			var ahead: float = islet.position.x - islet.half_width - x
			if islet.grab and ahead > 0.0 and ahead < 200.0:
				return {"id": "ledge", "limit": islet.position.x - islet.half_width - 30.0, "lines": [
					"Высоко! Прыгни у самого края, лицом к нему, — и зацепишься.",
					"Потом Пробел или W — подтянуться, S — отпустить."]}
	if not told.has("end") and x > length - 330.0:
		return {"id": "end", "lines": [
			"Умница! Здесь тропа пока обрывается.",
			"Лозы и новые таланты ждут тебя на следующем острове. Ух-ху!"]}
	return {}

func _teach() -> void:
	if hero.mode != "" or absf(hero.momentum) > 1.0:
		return
	if owl.busy() or hero.dead or fade.color.a > 0.1 or hero.position.y < hero.floor_y or hero.rolling:
		return
	var lesson := _lesson()
	if lesson.is_empty():
		return
	told[lesson.id] = true
	if lesson.has("at"):
		owl.appear(lesson["at"])
	else:
		var x := minf(hero.position.x + 150.0, lesson.get("limit", length - 100.0))
		x = maxf(x, hero.position.x + 60.0)
		var y := map.floor_at(x, hero.position.y, 80.0)
		owl.appear(Vector2(x, y if y < LevelMap.NOTHING else hero.position.y))
	hero.art.scale.x = 1.0
	lesson_lines = lesson.lines

func talking() -> bool:
	return owl.state in ["open", "out", "talk"]

func skip_talk() -> void:
	dialog.visible = false
	lesson_lines = []
	owl.leave()

# While the owl speaks the world waits: Lumi stands and listens.
func _listen(delta: float, next: bool) -> void:
	if owl.state == "talk" and not dialog.visible and not lesson_lines.is_empty():
		dialog.start(lesson_lines)
		lesson_lines = []
		sound.play("pop")
	elif dialog.visible and next:
		if dialog.advance():
			sound.play("pop")
		else:
			owl.leave()
	dialog.step(delta)
	owl.talking = dialog.typing()
	hero.step(delta, 0.0, false, false)

func _fireflies() -> CPUParticles2D:
	var motes := CPUParticles2D.new()
	motes.position = Vector2(length / 2, (top + bottom) / 2)
	motes.amount = 150
	motes.lifetime = 7.0
	motes.preprocess = 7.0
	motes.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	motes.emission_rect_extents = Vector2(length / 2, maxf(60.0, (bottom - top) / 2))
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
	var escape := _pressed_now("esc", Input.is_physical_key_pressed(KEY_ESCAPE) or Input.is_physical_key_pressed(KEY_P))
	if _pressed_now("menu", Input.is_physical_key_pressed(KEY_I)) or menu.visible and escape:
		toggle_menu()
		escape = false
	if menu.visible:
		# remember what is held, so closing the menu does not make her jump or strike
		_pressed_now("jump", Input.is_physical_key_pressed(KEY_SPACE))
		_pressed_now("attack", attack)
		return
	if not talking():
		if not hero.can_roll and (Input.is_physical_key_pressed(KEY_SHIFT) or Input.is_physical_key_pressed(KEY_K)):
			skills.nudge("roll")
		if not hero.can_skill and Input.is_physical_key_pressed(KEY_E):
			skills.nudge("light")
	elif escape:
		skip_talk()
		escape = false
	if escape:
		pause.open()
		return
	var enter := _pressed_now("enter", Input.is_physical_key_pressed(KEY_ENTER))
	var up := Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP)
	var down := Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN)
	tick(delta, float(right) - float(left),
		_pressed_now("jump", Input.is_physical_key_pressed(KEY_SPACE)),
		_pressed_now("skill", Input.is_physical_key_pressed(KEY_E)),
		_pressed_now("attack", attack),
		_pressed_now("roll", Input.is_physical_key_pressed(KEY_SHIFT) or Input.is_physical_key_pressed(KEY_K)),
		enter, float(down) - float(up))

func toggle_menu() -> void:
	if (hero.dead or talking()) and not menu.visible:
		return
	menu.toggle()
	hero.process_mode = Node.PROCESS_MODE_DISABLED if menu.visible else Node.PROCESS_MODE_INHERIT
	sound.play("pop")

func tick(delta: float, axis: float, jump: bool, skill: bool, attack: bool, roll := false, next := false, climb := 0.0) -> void:
	time += delta
	light_wait = maxf(0.0, light_wait - delta)
	hero.can_skill = talents.has("light") and light_wait <= 0.0
	hud.set_light(1.0 - light_wait / LIGHT_COOLDOWN, talents.has("light"))
	skills.slots.light.modulate = Color(0.55, 0.55, 0.65) if light_wait > 0.0 else Color.WHITE
	for water in waterfalls:
		water.frame = int(time * 12.0) % (water.hframes * water.vframes)
	skills.step(delta)
	owl.step(delta)
	for wall in walls:
		wall.step(delta)
	for shard in stars:
		shard.step(delta)
	for pad in bouncers:
		pad.step(delta)
	if down_time > 0.0:
		# darken over the last moment, then wake up at the start
		down_time -= delta
		fade.color.a = clampf(1.0 - down_time / 0.7, 0.0, 1.0)
		if down_time <= 0.0:
			_revive()
	else:
		fade.color.a = maxf(0.0, fade.color.a - delta * 1.5)
	if talking():
		_listen(delta, next or jump or attack)
		return
	if absf(knock) > 5.0:
		knock *= pow(0.004, delta)
	var before := hero.position.x
	if absf(knock) > 5.0:
		hero.move(knock * delta)
	if jump and not hero.can_double and hero.mode == "" and hero.position.y < hero.floor_y - 4.0:
		skills.nudge("double")          # she slaps the locked slot: open the talent in the Tree (I)
	hero.step(delta, axis, jump, skill, attack, roll, climb)
	for lantern in lanterns:
		if not lantern.lit and absf(hero.position.x - lantern.position.x) < 240.0 \
				and absf(hero.position.y - lantern.position.y) < 180.0:
			lantern.light_up()
			wake = lantern.position
			sound.play("star", -6.0, 0.7)
	for wall in walls:
		hero.position.x = wall.block(before, hero.position.x, hero.rolling, hero.facing())
	for shard in stars:
		if not shard.taken and not hero.dead and absf(shard.position.x - hero.position.x) < 30.0 \
				and absf(shard.position.y - (hero.position.y - 40.0)) < 48.0:
			shard.take()
			_gain_star()
	_bounce_pads()
	_teach()
	camera.position.x = clampf(hero.position.x, 480.0, length - 480.0)
	_watch_pits()
	_follow(delta)
	for enemy in blots:
		enemy.step(delta, map, Vector2.INF if hero.dead or talking() else hero.position)
		if hero.mode == "slide" and enemy.alive() and absf(enemy.position.x - hero.position.x) < 44.0 \
				and absf(enemy.position.y - hero.position.y) < 40.0:
			light_id -= 1
			_strike(enemy, light_id, 3)           # she sweeps it away as she slides
		if hero.is_hitting():
			var ahead := (enemy.position.x - hero.position.x) * hero.facing()
			if ahead > -18.0 and ahead < 100.0 and absf(hero.position.y - enemy.position.y + 10.0) < 60.0:
				_strike(enemy, hero.attack_id, 2 if talents.has("power") else 1)
	_touch_blots(delta)
	_touch_spikes()

# A blot that touches Lumi takes a heart. Rolling slips through.
func _touch_blots(delta: float) -> void:
	invulnerable = maxf(0.0, invulnerable - delta)
	hero.modulate.a = 0.35 if invulnerable > 0.0 and fmod(invulnerable, 0.16) < 0.08 else 1.0
	if invulnerable > 0.0 or hero.rolling or hero.dead:
		return
	for enemy in blots:
		if enemy.alive() and absf(enemy.position.x - hero.position.x) < 34.0 and absf(hero.position.y - enemy.position.y) < 36.0:
			hurt(enemy.position.x)
			return

# Landing on a mushroom cap (or walking into it) throws her up; she keeps the run.
func _bounce_pads() -> void:
	if hero.dead or hero.mode != "":
		return
	for pad in bouncers:
		if absf(hero.position.x - pad.position.x) > pad.half_width:
			continue
		if hero.position.y < pad.position.y - 14.0 or hero.position.y > pad.position.y + 115.0:
			continue
		if hero.fall_speed < -120.0:
			continue
		hero.fall_speed = -pad.bounce_speed
		hero.position.y = pad.position.y - 2.0
		hero.air_jumps = 0
		pad.bounce()
		sound.play("jump")
		return

# Wooden stakes on the ground: touching the tips costs a heart and pops her up.
func _touch_spikes() -> void:
	if invulnerable > 0.0 or hero.dead or hero.mode in ["climb", "hang", "pull"]:
		return
	for spike in spikes:
		if absf(hero.position.x - spike.position.x) < spike.half_width \
				and hero.position.y > spike.position.y - spike.damage_height \
				and hero.position.y <= spike.position.y + 8.0:
			hurt(spike.position.x)
			if not hero.dead:
				hero.fall_speed = minf(hero.fall_speed, -260.0)
				hero.position.y -= 6.0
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

# The camera follows her down into tunnels.
func _follow(delta: float) -> void:
	var want := clampf(hero.position.y - 180.0, top + 270.0, bottom - 270.0)
	camera.position.y = lerpf(camera.position.y, want, minf(1.0, delta * 6.0))

# Falling into the water costs a heart and puts her back on firm ground.
func _watch_pits() -> void:
	var y := hero.position.y
	var wet := map.is_water(hero.position + Vector2(0, -28))
	if not hero.dead and hero.mode == "" and y >= hero.floor_y and absf(y - map.floor_at(hero.position.x, y)) < 1.0 \
			and absf(map.floor_at(hero.position.x - 40.0, y) - y) < 4.0 \
			and absf(map.floor_at(hero.position.x + 40.0, y) - y) < 4.0:
		safe = hero.position
	if not wet and y < bottom + 60.0:
		return
	sound.play("hurt")
	knock = 0.0
	if hero.dead:
		hero.position = safe
		return
	health -= 1
	hud.set_health(health)
	if health <= 0:
		hero.position = safe
		health = 1
		hurt(safe.x)
		return
	hero.position = safe
	hero.fall_speed = 0.0
	hero.momentum = 0.0
	invulnerable = 1.4
	fade.color.a = 0.8

func _revive() -> void:
	health = max_health()
	hud.set_health(health)
	knock = 0.0
	invulnerable = 1.4
	hero.position = wake
	safe = wake
	hero.revive()
	camera.position.y = clampf(wake.y - 180.0, top + 270.0, bottom - 270.0)
	camera.position.x = clampf(hero.position.x, 480.0, length - 480.0)
	sound.play("revive")
	sound.tune("music_island")
