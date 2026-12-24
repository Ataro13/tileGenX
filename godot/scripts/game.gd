# «Перо Жар-птицы. Мёртвый бор»: game state, training, combat rules, cut-scene and drawing.
extends Node2D

const Level = preload("res://scripts/level.gd")
const Pivots = preload("res://scripts/pivots.gd")
const Player = preload("res://scripts/player.gd")
const Foe = preload("res://scripts/foe.gd")
const Boss = preload("res://scripts/boss.gd")
const Fx = preload("res://scripts/fx.gd")
const Sound = preload("res://scripts/sound.gd")
const Ui = preload("res://scripts/ui.gd")

const SAVE_PATH := "user://save.cfg"
const HERO_ART := ["idle", "jump", "windup", "strike", "follow", "parry", "dodge", "kneel", "upslash", "run0", "run1", "run2", "run3", "run4", "run5", "run6", "run7"]
const FOE_ART := ["leshy_idle", "leshy_wind", "leshy_claw", "upyr_idle"]
const PROP_ART := ["idol", "bell", "bell2", "cross", "cross2", "ground", "sky", "mid", "dummy", "bird_up", "bird_down"]
const BUFFERED := ["jump", "attack", "dodge", "parry", "heal", "pray", "fire"]

const SLIDES := [
	{"art": "cut1", "from": Vector3(1.18, 0, 0), "to": Vector3(1.0, 0.5, 0.5), "text": "В царском саду горела Жар-птица. И пока сияло её перо, ночь не смела ступить на Русь."},
	{"art": "cut2", "from": Vector3(1.0, 0.5, 0.5), "to": Vector3(1.22, 0.75, 0.2), "text": "Но Кощей Бессмертный послал свою нежить. Перо было вырвано из крыла, и Жар-птица пала."},
	{"art": "cut3", "from": Vector3(1.22, 0, 1), "to": Vector3(1.15, 1, 0), "text": "Настали сумерки без рассвета. Мёртвые поднялись из могил, а Леший стал хозяином чёрного бора."},
	{"art": "cut4", "from": Vector3(1.0, 0.5, 0.5), "to": Vector3(1.3, 0.55, 0.25), "text": "Из всей царской дружины уцелел один витязь. В его ладони тлела последняя искра пера."},
	{"art": "title", "from": Vector3(1.15, 0.3, 0.3), "to": Vector3(1.0, 0.5, 0.5), "text": "Вставай, витязь. Вспомни, как держать меч, и верни Руси рассвет."}]

var tex := {}
var white := {}
var sapling_pivot := Vector2.ZERO

var mode := "menu"             # menu | cutscene | play | pause | dead | win
var time := 0.0
var shake := 0.0
var stop := 0.0
var slow := 0.0
var zoom := 0.0
var fade := 0.0
var dim := 0.0
var flash := 0.0
var banner := ""
var banner_t := 0.0
var arena := false
var deaths := 0
var start_time := 0.0
var win_time := 0.0
var cam := 0.0
var checkpoint := 80.0
var save_path := SAVE_PATH
var pause_on_focus_loss := true

var lesson := 0
var lesson_wait := 0.0
var got_spark := false
var did_combo := false
var slid := false
var healed := false
var fired := 0.0
var trainee: Node2D

var slide_n := 0
var slide_t := 0.0
var done_t := 0.0
var voice: AudioStreamPlayer
var clicked := 0               # mouse button pressed since the last tick

var buffer := {}
var foes: Array = []
var graveyard: Array = []
var boss: Node2D
var player: Node2D
var fx: Node2D
var sound: Node
var ui: CanvasLayer
var ash: Array = []

var world: Node2D
var foe_layer: Node2D
var canvases: Array[Node2D] = []
var glow_tex: GradientTexture2D
var vignette_tex: GradientTexture2D

func _ready() -> void:
	randomize()
	_load_art()
	for a in BUFFERED:
		buffer[a] = 0.0
	for i in 90:
		ash.append({"x": randf() * Level.W, "y": randf() * Level.H, "v": 6 + randf() * 18, "s": 2 if randf() < 0.15 else 1, "p": randf() * 7})
	sound = Sound.new()
	add_child(sound)
	voice = AudioStreamPlayer.new()
	add_child(voice)
	_build_scene()
	ui = Ui.new()
	ui.game = self
	add_child(ui)
	_load_save()
	reset()

func _load_art() -> void:
	var names: Array = FOE_ART + PROP_ART
	for n in HERO_ART:
		names.append("hero_" + n)
	for n in names:
		tex[n] = load("res://assets/sprites/%s.png" % n)
	for n in ["cut1", "cut2", "cut3", "cut4"]:
		tex[n] = load("res://assets/cutscene/%s.png" % n)
	tex["title"] = load("res://assets/cutscene/title.jpg")
	# the root saplings are a small copy of the leshy
	var small: Image = tex.leshy_idle.get_image()
	var k := 0.34
	small.resize(roundi(small.get_width() * k), roundi(small.get_height() * k), Image.INTERPOLATE_NEAREST)
	tex["sapling"] = ImageTexture.create_from_image(small)
	sapling_pivot = (Pivots.DATA.leshy_idle * k).round()
	# white silhouettes for hit flashes
	var lit: Array = FOE_ART + ["sapling"]
	for n in HERO_ART:
		lit.append("hero_" + n)
	for n in lit:
		var im: Image = tex[n].get_image()
		im.convert(Image.FORMAT_RGBA8)
		var data := im.get_data()
		for i in range(0, data.size(), 4):
			data[i] = 255
			data[i + 1] = 255
			data[i + 2] = 255
		white[n] = ImageTexture.create_from_image(Image.create_from_data(im.get_width(), im.get_height(), false, Image.FORMAT_RGBA8, data))
	glow_tex = _radial([0.0, 1.0], [Color(1, 1, 1, 1), Color(1, 1, 1, 0)], 0.5)
	vignette_tex = _radial([0.0, 0.36, 1.0], [Color(0, 0, 0, 0), Color(0, 0, 0, 0), Color(0, 0, 0, 1)], 420.0 / 640.0)

func _radial(offsets: Array, colors: Array, radius: float) -> GradientTexture2D:
	var g := Gradient.new()
	g.offsets = PackedFloat32Array(offsets)
	g.colors = PackedColorArray(colors)
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(0.5 + radius, 0.5)
	t.width = 256
	t.height = 256
	return t

func _canvas(parent: Node, painter: Callable, additive := false) -> Node2D:
	var n := Node2D.new()
	if additive:
		var m := CanvasItemMaterial.new()
		m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		n.material = m
	n.draw.connect(painter.bind(n))
	parent.add_child(n)
	canvases.append(n)
	return n

# draw order: scenery, foes, training props, hero, effects, light, then the screen layers
func _build_scene() -> void:
	world = Node2D.new()
	add_child(world)
	_canvas(world, _draw_scenery)
	foe_layer = Node2D.new()
	world.add_child(foe_layer)
	_canvas(world, _draw_training)
	player = Player.new()
	player.game = self
	world.add_child(player)
	fx = Fx.new()
	fx.game = self
	world.add_child(fx)
	_canvas(world, _draw_dim)
	_canvas(world, _draw_glows, true)
	_canvas(world, _draw_fire)
	_canvas(world, _draw_shine, true)
	_canvas(self, _draw_screen)

# ---------- saving ----------
func _load_save() -> void:
	var c := ConfigFile.new()
	if c.load(save_path) == OK:
		checkpoint = float(c.get_value("save", "checkpoint", 80.0))

func save_checkpoint(x: float) -> void:
	checkpoint = x
	var c := ConfigFile.new()
	c.set_value("save", "checkpoint", x)
	c.save(save_path)

# ---------- world setup ----------
func _add_foe(kind: String, x: float, range_: float, health: float) -> Node2D:
	var e := Foe.new()
	e.setup(self, kind, x, range_, health)
	foe_layer.add_child(e)
	foes.append(e)
	if boss != null and boss.get_parent() == foe_layer:
		foe_layer.move_child(boss, -1)
	return e

# Dead foes leave the scene but stay in memory until the next reset: the hero,
# the training and a flying firebird may still hold a reference to them.
func _discard(e: Node2D) -> void:
	foes.erase(e)
	foe_layer.remove_child(e)
	graveyard.append(e)

func _clear_foes() -> void:
	for e in foes.duplicate():
		_discard(e)

func _empty_graveyard() -> void:
	for e in graveyard:
		e.free()
	graveyard = []

func _exit_tree() -> void:
	_empty_graveyard()

func reset() -> void:
	_clear_foes()
	if boss != null:
		boss.queue_free()
		boss = null
	player.position = Vector2(checkpoint, Level.FLOOR)
	player.safe_x = checkpoint
	player.vx = 0.0
	player.vy = 0.0
	player.dir = 1.0
	player.ground = true
	player.air = 1
	player.coyote = 0.0
	player.hp = 100.0
	player.fervour = 0.0
	player.flasks = 3
	player.go("move", "idle")
	player.clock = 0.0
	player.combo = 0
	player.queued = false
	player.struck = []
	player.inv = 1.0
	player.trail = []
	player.prey = null
	trainee = null
	fx.clear()
	_empty_graveyard()
	for e in Level.ENEMIES:
		if e[0] > checkpoint + 150:
			_add_foe(e[2], e[0], e[1], 90.0 if e[2] == "upyr" else 60.0)
	boss = Boss.new()
	boss.setup_boss(self)
	foe_layer.add_child(boss)
	lesson = Level.LESSONS.size() if checkpoint >= Level.IDOL else 0
	lesson_wait = 0.0
	got_spark = false
	did_combo = false
	slid = false
	healed = false
	fired = 0.0
	trainee = null
	dim = 0.0
	flash = 0.0
	arena = false
	stop = 0.0
	slow = 0.0
	zoom = 0.0
	if checkpoint < Level.IDOL:
		_add_foe("dummy", 890, 0, 1e9).state = "idle"
	cam = maxf(0.0, player.position.x - Level.W / 3)

func announce(text: String, t := 2.6) -> void:
	banner = text
	banner_t = t

# ---------- training ----------
func _set_lesson(n: int) -> void:
	lesson = n
	if n == 4:
		trainee = _add_foe("upyr", 1420, 30, 90)
		trainee.t = 1.5
		trainee.training = true
	if n == 6:
		player.hp = minf(player.hp, 45.0)
		player.flasks = 3
	if n == 7:
		player.fervour = 100.0
		for x in [1720, 1780]:
			_add_foe("sapling", x, 20, 50).t = 2.0

func _lesson_done() -> bool:
	match lesson:
		0: return player.position.x > 340
		1: return got_spark
		2: return did_combo
		3: return slid
		4: return trainee != null and foes.has(trainee) and trainee.state == "stagger"
		5: return not foes.has(trainee)
		6: return healed
		_: return fired > 1.2

func _update_training(dt: float) -> void:
	if lesson >= Level.LESSONS.size():
		return
	var p := player
	if lesson == 1 and not got_spark and absf(p.position.x - Level.SPARK_AT.x) < 26 and absf(p.position.y - 55 - Level.SPARK_AT.y) < 30:
		got_spark = true
		fx.spray(Level.SPARK_AT.x, Level.SPARK_AT.y, Fx.SPARK, 30, 0, 180)
	if lesson == 3:
		if p.state == "dodge" and p.position.x > Level.THORNS + 30 and p.dodge_from < Level.THORNS - 20:
			slid = true
		if absf(p.position.x - Level.THORNS) < 40 and p.state != "dodge" and p.inv <= 0.0 and fmod(time, 1.6) < 1.1:
			p.hurt(8.0, Level.THORNS + 1)
	if lesson == 7:
		if fired > 0.0:
			fired += dt
		else:
			p.fervour = maxf(p.fervour, 100.0)
	if lesson_wait > 0.0:
		lesson_wait -= dt
		if lesson_wait <= 0.0:
			_set_lesson(lesson + 1)
	elif _lesson_done():
		lesson_wait = 0.8
		sound.play("heal")
		announce("Ступайте в бор" if lesson == Level.LESSONS.size() - 1 else "Урок пройден", 1.3)

func skip_training() -> void:
	if lesson >= Level.LESSONS.size():
		return
	lesson = Level.LESSONS.size()
	for e in foes.duplicate():
		if e.position.x <= Level.IDOL:
			_discard(e)
	player.position = Vector2(Level.IDOL - 30, Level.FLOOR)
	player.vx = 0.0
	player.vy = 0.0
	player.hp = 100.0
	player.flasks = 3
	player.go("move", "idle")
	save_checkpoint(Level.IDOL)
	fade = 1.0

# ---------- combat ----------
func targets() -> Array:
	if boss != null and boss.state != "sleep" and boss.hp > 0:
		return foes + [boss]
	return foes.duplicate()

func stagger(e: Node2D) -> void:
	e.state = "stagger"
	e.t = 3.2 if e.kind == "boss" else 2.4
	e.poise = 0
	sound.play("roar")
	if e.kind == "boss":
		announce("Добей!", 1.4)

func strike(e: Node2D, dmg: float, dir: float) -> void:
	if e.kind != "boss" and not foes.has(e):
		return
	e.hp -= dmg
	e.flash = 0.09
	if e.training and e.state != "stagger":
		e.hp = maxf(e.hp, 40.0)
	if e.kind == "dummy":
		e.hp = e.max_hp
		e.wobble = 0.5 * dir
		sound.play("block")
		stop = 0.06
		fx.spray(e.position.x, e.position.y - 55, Fx.STRAW, 22, dir, 170)
		if player.state == "attack" and player.combo == 2:
			did_combo = true
		player.fervour = minf(100.0, player.fervour + 8.0)
		return
	sound.play("hit")
	stop = maxf(stop, 0.11 if dmg > 30 else 0.06)
	shake = maxf(shake, 0.2 if dmg > 30 else 0.09)
	var y: float = e.position.y - (90 if e.kind == "boss" else (62 if e.kind == "upyr" else 40))
	var x: float = e.position.x - dir * (30 if e.kind == "boss" else 6)
	fx.spray(x, y, Fx.BLOOD, int(10 + minf(dmg, 200.0) / 3), dir, 200, true)
	fx.spray(x, y, Fx.WOOD, 8, dir, 150)
	player.fervour = minf(100.0, player.fervour + 8.0)
	if e.kind != "boss" and e.state != "stagger":
		e.position.x += dir * 7
		if dmg > 30:
			stagger(e)
		elif e.state == "walk" or e.state == "wind":
			e.state = "recoil"
			e.t = 0.25
	if e.hp <= 0:
		_kill(e)

func burn(e: Node2D, dmg: float) -> void:
	if e.kind == "dummy":
		e.wobble = 0.3
		e.flash = 0.1
		return
	if e.kind != "boss" and not foes.has(e):
		return
	e.hp -= dmg
	e.flash = 0.1
	fx.spray(e.position.x, e.position.y - 40, Fx.SPARK, 8, 0, 130)
	if e.training and e.state != "stagger":
		e.hp = maxf(e.hp, 40.0)
	if e.hp <= 0:
		_kill(e)

func _kill(e: Node2D) -> void:
	e.hp = 0
	if e.kind == "boss":
		if e.state == "dying" or e.state == "gone":
			return
		e.state = "dying"
		e.t = 3.4
		slow = 1.6
		shake = 0.8
		sound.play("roar")
		sound.play("toll")
		fx.roots = []
		_clear_foes()
	else:
		e.state = "dead"
		_discard(e)
		fx.spray(e.position.x, e.position.y - 30, Fx.WOOD, 36, 0, 190)
		fx.spray(e.position.x, e.position.y - 30, Fx.BLOOD, 24, 0, 190, true)
		player.fervour = minf(100.0, player.fervour + 12.0)

func cast_firebird() -> void:
	var p := player
	sound.play("fire")
	sound.play("roar")
	flash = 0.8
	shake = 0.6
	stop = 0.12
	fx.add_bird(p.position.x - p.dir * 30, p.position.y - 80, p.dir)
	fx.add_ring(p.position.x, p.position.y - 55)
	fx.add_ring(p.position.x, p.position.y - 55, -0.12)

func summon_saplings() -> void:
	_clear_foes()
	for x in [Level.ARENA + 60, Level.ARENA + Level.W - 60]:
		var e := _add_foe("sapling", x, 60, 30)
		e.dir = 1.0
		e.t = 1.5

func victory() -> void:
	mode = "win"
	win_time = time - start_time
	save_checkpoint(80.0)

func pivot(pic: String) -> Vector2:
	return sapling_pivot if pic == "sapling" else Pivots.DATA[pic]

# ---------- input ----------
func held(action: String) -> bool:
	return Input.is_action_pressed(action)

func take(action: String) -> bool:
	if buffer[action] <= 0.0:
		return false
	buffer[action] = 0.0
	return true

func _input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		clicked = event.button_index

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and mode == "play" and pause_on_focus_loss:
		mode = "pause"

func _read_input() -> void:
	var pressed := func(a: String) -> bool: return Input.is_action_just_pressed(a)
	var click := clicked > 0
	clicked = 0
	if pressed.call("mute"):
		sound.toggle()
	match mode:
		"cutscene":
			if pressed.call("confirm") or click:
				_slide(slide_n + 1)
			elif pressed.call("pause"):
				begin()
		"play":
			if pressed.call("skip"):
				skip_training()
			elif pressed.call("pause"):
				mode = "pause"
			else:
				for a in BUFFERED:
					if pressed.call(a):
						buffer[a] = 0.18 if a == "jump" or a == "attack" else 0.12
		"menu":
			if pressed.call("restart"):
				save_checkpoint(80.0)
				reset()
				confirm()
			elif pressed.call("confirm") or click:
				confirm()
		_:
			if pressed.call("confirm") or pressed.call("pause") or click:
				confirm()

# ---------- flow ----------
func confirm() -> void:
	match mode:
		"menu":
			if checkpoint >= Level.IDOL:
				begin()
			else:
				mode = "cutscene"
				_slide(0)
				sound.play("toll")
		"cutscene":
			_slide(slide_n + 1)
		"dead":
			reset()
			mode = "play"
			fade = 1.0
		"pause":
			mode = "play"
		"win":
			save_checkpoint(80.0)
			mode = "menu"
			deaths = 0
			reset()

func _slide(n: int) -> void:
	voice.stop()
	if n >= SLIDES.size():
		begin()
		return
	slide_n = n
	slide_t = 0.0
	done_t = 0.0
	voice.stream = load("res://assets/audio/voice%d.mp3" % (n + 1))
	voice.play()

func begin() -> void:
	voice.stop()
	reset()
	mode = "play"
	fade = 1.0
	start_time = time
	sound.play("toll")
	announce("Мёртвый бор")

func _update_cutscene(dt: float) -> void:
	slide_t += dt
	if (not voice.playing and slide_t > 7.0) or (not voice.playing and slide_t > voice.stream.get_length()) or slide_t > 14.0:
		done_t += dt
	if done_t > 0.8:
		_slide(slide_n + 1)

func _update(dt: float) -> void:
	time += dt
	if mode == "cutscene":
		_update_cutscene(dt)
		return
	if mode != "play":
		return
	banner_t -= dt
	fade = maxf(0.0, fade - dt * 1.5)
	dim = maxf(0.0, dim - dt)
	flash = maxf(0.0, flash - dt * 3)
	shake = maxf(0.0, shake - dt)
	if stop > 0.0:
		stop -= dt
		return
	if slow > 0.0:
		slow -= dt
		dt *= 0.35
	zoom = 1.0 if player.state == "execute" else maxf(0.0, zoom - dt * 3)
	for a in BUFFERED:
		buffer[a] = maxf(0.0, buffer[a] - dt)
	player.tick(dt)
	_update_training(dt)
	for e in foes.duplicate():
		if foes.has(e):
			e.tick(dt)
	boss.tick(dt)
	fx.tick(dt)
	var goal: float = Level.ARENA if arena else clampf(player.position.x - Level.W / 2 + player.dir * 60, 0.0, Level.END - Level.W)
	cam += (goal - cam) * minf(1.0, dt * 4)

func _physics_process(dt: float) -> void:
	_read_input()
	_update(dt)
	if mode == "play":
		sound.music("music_boss" if arena and boss.hp > 0 else "music_bor")
	elif mode == "cutscene":
		sound.music("music_bor")
	_place_world()
	world.visible = mode != "menu" and mode != "cutscene"
	for c in canvases:
		c.queue_redraw()
	ui.refresh()

func _place_world() -> void:
	var t := Transform2D(0.0, Vector2(-roundf(cam), 0))
	if shake > 0.0:
		t.origin += Vector2((randf() - 0.5) * shake * 16, (randf() - 0.5) * shake * 10).round()
	if zoom > 0.0:
		var z := 1.0 + 0.35 * zoom
		var focus := Vector2(player.position.x - cam + player.dir * 40, player.position.y - 70)
		t = Transform2D(0.0, Vector2(z, z), 0.0, focus - focus * z) * t
	world.transform = t

# ---------- drawing ----------
func rect(ci: CanvasItem, x: float, y: float, w: float, h: float, color: Color) -> void:
	ci.draw_rect(Rect2(roundf(x), roundf(y), w, h), color)

func glow(ci: CanvasItem, x: float, y: float, r: float, color: Color) -> void:
	ci.draw_texture_rect(glow_tex, Rect2(x - r, y - r, r * 2, r * 2), false, color)

func crescent(ci: CanvasItem, at: Vector2, dir: float, r: float, from: float, to: float, alpha: float) -> void:
	for k in 91:
		var t := k / 90.0
		var a := lerpf(from, to, t)
		var w := 3.0 + 17.0 * sin(t * PI)
		var d := 0
		while d < w:
			var c := Color8(255, 250, 230) if d < 5 else (Color8(205, 200, 190) if d < 11 else Color8(130, 135, 150))
			c.a = alpha * (0.15 + t * 0.45)
			ci.draw_rect(Rect2(at.x + cos(a) * (r - d) * dir, at.y + sin(a) * (r - d) * 0.8, 3, 3), c)
			d += 3

func _fog(ci: CanvasItem, y: float, speed: float, color: Color) -> void:
	for i in 9:
		var x := fposmod(i * 137 + time * speed - cam * 0.5, Level.W + 300) - 150 + cam
		for k in 4:
			rect(ci, x - 70 + k * 14, y + k * 5 + sin(i * 2 + time * 0.4) * 5, 160 - k * 20, 5, color)

func _place(ci: CanvasItem, art: String, x: float, bottom: float, flip := false) -> void:
	var t: Texture2D = tex[art]
	var w := t.get_width()
	if x - cam - w / 2.0 > Level.W + 40 or x - cam + w / 2.0 < -40:
		return
	ci.draw_texture_rect(t, Rect2(roundf(x - w / 2.0), roundf(bottom - t.get_height()), -w if flip else w, t.get_height()), false)

func _draw_scenery(ci: Node2D) -> void:
	var sky: Texture2D = tex.sky
	ci.draw_texture(sky, Vector2(roundf(cam - cam * (sky.get_width() - Level.W) / (Level.END - Level.W)), 0))
	_fog(ci, 250, 5, Color8(190, 196, 208, 23))
	var mid: Texture2D = tex.mid
	var x := -fposmod(cam * 0.3, mid.get_width())
	while x < Level.W:
		ci.draw_texture(mid, Vector2(roundf(cam + x), Level.FLOOR + 10 - mid.get_height()))
		x += mid.get_width()
	_fog(ci, 268, -9, Color8(170, 176, 192, 28))
	for c in [[140, "cross", false], [210, "cross2", false], [600, "cross2", true], [1030, "cross", false], [1280, "cross2", false], [1640, "cross", true], [2060, "cross2", false], [2110, "cross", false], [2890, "cross2", true], [3060, "cross", false], [3620, "cross2", false], [3820, "cross", false]]:
		_place(ci, c[1], c[0], Level.FLOOR + 6, c[2])
	for i in [250.0, 2720.0, Level.IDOL]:
		_place(ci, "idol", i, Level.FLOOR + 4)
	_place(ci, "idol", Level.ARENA - 20, Level.FLOOR + 4, true)
	for b in [[300, "bell", 14], [1000, "bell2", -6], [1560, "bell", 0], [2250, "bell2", 20], [2960, "bell", 0], [3480, "bell2", 14], [4100, "bell", -12], [4400, "bell2", 6]]:
		var bx: float = b[0] - cam
		if bx < -60 or bx > Level.W + 60:
			continue
		var bell: Texture2D = tex[b[1]]
		ci.draw_set_transform(Vector2(b[0], b[2] - 8), sin(time * 1.1 + b[0]) * 0.05)
		ci.draw_texture(bell, Vector2(-bell.get_width() / 2.0, 0))
		ci.draw_set_transform(Vector2.ZERO)
	_draw_idol_flame(ci)
	_draw_ground(ci)

# the flame at the idol marks the checkpoint
func _draw_idol_flame(ci: Node2D) -> void:
	var x := Level.IDOL + 26
	rect(ci, x - 7, Level.FLOOR - 8, 14, 8, Color("15101a"))
	rect(ci, x - 6, Level.FLOOR - 8, 12, 2, Color("7d6248"))
	for i in 12:
		var k := fposmod(time * (1.2 + (i % 3) * 0.3) + i * 0.31, 1.0)
		var s := 3 if k < 0.5 else 2
		rect(ci, x + sin(i * 2 + time * 4) * 5 * (1 - k), Level.FLOOR - 10 - k * (26 if checkpoint == Level.IDOL else 10), s, s,
			Color("fff0b0") if k < 0.3 else (Color("e98a32") if k < 0.65 else Color("8e2b22")))

func _draw_ground(ci: Node2D) -> void:
	var g: Texture2D = tex.ground
	var x := floorf(cam / g.get_width()) * g.get_width() - g.get_width()
	while x < cam + Level.W + 40:
		ci.draw_texture(g, Vector2(x, Level.FLOOR - 9))
		x += g.get_width()
	rect(ci, cam - 40, Level.FLOOR + 22, Level.W + 80, Level.H - Level.FLOOR - 2, Color("0d0a10"))
	for i in range(int(cam / 23), int((cam + Level.W) / 23) + 2):
		var h := (i * 7919) % 41
		rect(ci, i * 23, Level.FLOOR + 22 + h % 26, 3 + h % 7, 2, Color("1c171f") if h % 3 else Color("2a2228"))
	for p in Level.PITS:
		var width: float = p.y - p.x
		rect(ci, p.x, Level.FLOOR - 10, width, Level.H - Level.FLOOR + 20, Color("07050a"))
		rect(ci, p.x - 3, Level.FLOOR - 2, 3, 60, Color("2a2026"))
		rect(ci, p.y, Level.FLOOR - 2, 3, 60, Color("2a2026"))
		var i := 6
		while i < width - 4:
			for k in 24:
				rect(ci, p.x + i + sin(i + k * 0.3) * 2, Level.H - 4 - k - (i % 3) * 4, maxi(1, 4 - k / 7), 1, Color("8a7a6a") if k > 18 else Color("3a2c30"))
			i += 11
	for s in fx.stains:
		rect(ci, s.x, s.y, s.z + 1, 2, Color("4d0b10"))
	for l in Level.LEDGES:
		var lx: float = l.x
		var y: float = l.y
		var w: float = l.z
		# the same log paving as the floor, hung on chains
		for cx in [lx + 8, lx + w - 10]:
			var k := y - 6
			while k > 0:
				rect(ci, cx, k, 2, 5, Color("17121a"))
				rect(ci, cx, k, 1, 4, Color("4a434c"))
				k -= 7
		rect(ci, lx - 2, y - 2, w + 4, 17, Color("0d0a10"))
		ci.draw_texture_rect_region(g, Rect2(lx, y - 1, w, 14), Rect2(40, 7, w, 14))
		var i := 9
		while i < w:
			rect(ci, lx + i, y + 15, 2, 3 + i % 7, Color("17121a"))
			i += 19

func _thorns(ci: CanvasItem, x: float, height: float, width: float) -> void:
	for i in 5:
		var bx := x + (i - 2) * width / 4
		var h := height * (1 - absi(i - 2) * 0.16)
		var k := 0
		while k < h:
			var w := maxf(1.0, roundf(7 * (1 - k / h)))
			var px := bx + sin(k * 0.09 + i * 2) * 5
			rect(ci, px - w / 2 - 1, Level.FLOOR - k, w + 2, 1, Color("07050a"))
			rect(ci, px - w / 2, Level.FLOOR - k, w, 1, Color("7a4e38") if k % 11 < 2 else Color("2e222c"))
			if k % 17 == 8:
				rect(ci, px + (w / 2 if i % 2 else -w / 2 - 4), Level.FLOOR - k, 4, 1, Color("8a6a5a"))
			k += 1

func _spark_pos() -> Vector2:
	return Level.SPARK_AT + Vector2(0, sin(time * 3) * 4)

func _draw_training(ci: Node2D) -> void:
	var n := Level.LESSONS.size()
	for i in n:
		var gate: float = Level.LESSONS[i].gate
		if i < lesson - 1 or (i + 1 < n and Level.LESSONS[i + 1].gate == gate):
			continue
		var open := 1.0 if i < lesson else (1.0 - lesson_wait / 0.8 if i == lesson and lesson_wait > 0.0 else 0.0)
		if gate - cam > -30 and gate - cam < Level.W + 30 and open < 1.0:
			_thorns(ci, gate, 190 * (1 - open), 34)
	if lesson <= 1 and not got_spark:
		var at := _spark_pos()
		for k in 12:
			var w := roundf(sin(k / 12.0 * PI) * 3)
			rect(ci, at.x - w + (6 - k) * 0.6, at.y - 6 + k, w * 2 + 1, 1, Color("fff6c8") if k < 5 else Color("ff9a30"))
	if lesson == 3:
		_thorns(ci, Level.THORNS, 46 + sin(time * 40) * 2 if fmod(time, 1.6) < 1.1 else 8.0, 60)

# ---------- everything that gives off light is drawn over the darkened world ----------
func _draw_dim(ci: Node2D) -> void:
	if dim > 0.0:
		ci.draw_rect(Rect2(cam - 100, -40, Level.W + 200, Level.H + 80), Color(0.024, 0.008, 0.047, minf(1.0, dim * 2) * 0.55))

func _bird_look(b: Dictionary) -> Dictionary:
	return {"tex": tex.bird_down if int(b.t * 9) % 2 == 1 else tex.bird_up, "size": minf(1.25, 0.3 + b.t * 3.5), "fade": clampf((1.5 - b.t) * 4, 0.0, 1.0)}

func _draw_glows(ci: Node2D) -> void:
	if lesson <= 1 and not got_spark:
		var at := _spark_pos()
		glow(ci, at.x, at.y, 26, Color(1, 0.7, 0.24, 0.7))
	for f in fx.flames:
		var life: float = minf(1.0, f.t * 8) * maxf(0.0, 1 - f.t / 1.4)
		glow(ci, f.x, Level.FLOOR - 4, 30, Color(1, 0.47, 0.12, 0.25 * life))
	for b in fx.birds:
		var look := _bird_look(b)
		glow(ci, b.p.x, b.p.y, 150, Color(1, 0.51, 0.12, 0.4 * look.fade))
		glow(ci, b.p.x, Level.FLOOR, 90, Color(1, 0.59, 0.16, 0.3 * look.fade))
	if player.state == "cast" and not player.done:
		glow(ci, player.position.x, player.position.y - 55, 40 + player.t * 130, Color(1, 0.75, 0.27, 0.55))

func _draw_fire(ci: Node2D) -> void:
	for f in fx.flames:
		var life: float = minf(1.0, f.t * 8) * maxf(0.0, 1 - f.t / 1.4)
		for i in 5:
			var h: float = (10 + (int(i * 29 + f.x) % 26)) * life * (0.75 + sin(time * 17 + i * 2 + f.x) * 0.25)
			var k := 0.0
			while k < h:
				var w := maxf(1.0, 5 * (1 - k / h))
				rect(ci, f.x - 10 + i * 4 + sin(time * 11 + k * 0.2 + i) * 2 - w / 2, Level.FLOOR - k, w, 2,
					Color("b8651a") if k < h * 0.3 else (Color("9a3612") if k < h * 0.65 else Color("5a120c")))
				k += 2
	for b in fx.birds:
		var look := _bird_look(b)
		var t: Texture2D = look.tex
		var origin := Vector2(-t.get_width() * 0.6, -t.get_height() / 2.0)
		ci.draw_set_transform(b.p, 0.0, Vector2(b.dir * look.size, look.size))
		for n in [3, 2, 1]:
			ci.draw_texture(t, origin - Vector2(n * 26, 0), Color(1, 1, 1, look.fade * 0.16 * (4 - n)))
		ci.draw_texture(t, origin, Color(1, 1, 1, look.fade))
		ci.draw_set_transform(Vector2.ZERO)
	for q in fx.bits:
		if q.glow:
			rect(ci, q.p.x, q.p.y, q.s, q.s, q.c)
			if q.s > 2:
				rect(ci, q.p.x - 1, q.p.y - 1, q.s + 2, q.s + 2, Color(1, 0.43, 0.08, 0.25))
	for r in fx.rings:
		if r.t < 0.0:
			continue
		var rad: float = 14 + r.t * 420
		for k in 90:
			var a := k / 90.0 * TAU
			rect(ci, r.p.x + cos(a) * rad, r.p.y + sin(a) * rad * 0.62, 3, 3, Color8(255, 190 + (k % 3) * 25, 90, int(clampf(1 - r.t * 2, 0, 1) * 255)))

func _draw_shine(ci: Node2D) -> void:
	for b in fx.birds:
		var look := _bird_look(b)
		var t: Texture2D = look.tex
		ci.draw_set_transform(b.p, 0.0, Vector2(b.dir * look.size, look.size))
		ci.draw_texture(t, Vector2(-t.get_width() * 0.6, -t.get_height() / 2.0), Color(1, 1, 1, look.fade * (0.35 + sin(time * 30) * 0.15)))
		ci.draw_set_transform(Vector2.ZERO)

# ---------- screen layer: title, cut-scene, weather and HUD ----------
func _draw_screen(ci: Node2D) -> void:
	if mode == "menu":
		ci.draw_texture_rect(tex.title, Rect2(0, 0, Level.W, Level.H), false)
		return
	if mode == "cutscene":
		_draw_cutscene(ci)
		return
	if flash > 0.0:
		rect(ci, 0, 0, Level.W, Level.H, Color(1, 0.886, 0.667, minf(1.0, flash * 0.75)))
	_draw_weather(ci)
	_draw_hud(ci)
	if fade > 0.0:
		rect(ci, 0, 0, Level.W, Level.H, Color(0, 0, 0, fade))

func _draw_cutscene(ci: Node2D) -> void:
	var s: Dictionary = SLIDES[slide_n]
	var t: Texture2D = tex[s.art]
	var length := voice.stream.get_length() if voice.stream != null else 6.0
	var k := minf(1.0, slide_t / (length + 1))
	var m: Vector3 = s.from.lerp(s.to, k)
	var size := t.get_size()
	var view := size / m.x
	rect(ci, 0, 0, Level.W, Level.H, Color.BLACK)
	ci.draw_texture_rect_region(t, Rect2(0, 0, Level.W, Level.H), Rect2((size - view) * Vector2(m.y, m.z), view))
	for a in ash:
		rect(ci, fposmod(a.x + sin(time + a.p) * 24, Level.W), Level.H - fmod(a.y + time * a.v * 1.5, Level.H), a.s, a.s,
			Color(0.3, 0.34, 0.5, 0.7) if slide_n == 2 else Color(0.85, 0.4, 0.1, 0.6))
	rect(ci, 0, 0, Level.W, 22, Color.BLACK)
	rect(ci, 0, Level.H - 22, Level.W, 22, Color.BLACK)
	var edge := minf(1.0, minf(slide_t * 1.6, maxf(0.0, (0.8 - done_t) * 2.5)))
	if edge < 1.0:
		rect(ci, 0, 0, Level.W, Level.H, Color(0, 0, 0, 1 - edge))

func _draw_weather(ci: Node2D) -> void:
	for a in ash:
		rect(ci, fposmod(a.x + sin(time * 0.7 + a.p) * 20 - cam * 0.4, Level.W), fmod(a.y + time * a.v, Level.H), a.s, a.s,
			Color8(233, 138, 50, 170) if a.p > 6 else Color8(207, 200, 186, 119))
	# foreground roots pass faster than the world
	for i in 10:
		var x := i * 390 + 120 - cam * 1.35
		if x < -90 or x > Level.W + 90:
			continue
		for k in 44:
			rect(ci, x + sin(k * 0.19 + i) * 9 - 3, Level.H - k, maxi(1, 9 - k / 5), 1, Color("040306"))
			rect(ci, x + 26 + k * 0.7, Level.H - k * 0.6, maxi(1, 6 - k / 8), 2, Color("040306"))
	ci.draw_texture_rect(vignette_tex, Rect2(0, Level.H * 0.55 - Level.W / 2, Level.W, Level.W), false, Color(1, 1, 1, 0.82 if arena else 0.7))
	if boss.phase == 2 and boss.hp > 0:
		rect(ci, 0, 0, Level.W, Level.H, Color(0.47, 0.08, 0.08, 0.1))

func _frame(ci: CanvasItem, x: float, y: float, w: float, h: float) -> void:
	rect(ci, x - 2, y - 2, w + 4, h + 4, Color("0b080c"))
	rect(ci, x - 1, y - 1, w + 2, h + 2, Color("8b7348"))
	rect(ci, x, y, w, h, Color("1c1218"))

func _bar(ci: CanvasItem, x: float, y: float, w: float, h: float, k: float) -> void:
	_frame(ci, x, y, w, h)
	rect(ci, x, y, roundf(w * k), h, Color("8e1f22"))
	rect(ci, x, y, roundf(w * k), 2, Color("c9433c"))

func _draw_hud(ci: Node2D) -> void:
	for j in range(-15, 16):
		var w := 15 - absi(j)
		rect(ci, 24 - w - 1, 24 + j, w * 2 + 2, 1, Color("8b7348"))
		if w > 1:
			rect(ci, 24 - w + 1, 24 + j, w * 2 - 2, 1, Color("2a1a1c"))
	for k in 16:
		var w := roundf(sin(k / 16.0 * PI) * 4)
		rect(ci, 24 - w + (8 - k) * 0.6, 16 + k, w * 2 + 1, 1, Color("ffe39a") if k < 6 else Color("e98a32"))
	_bar(ci, 42, 16, 160, 7, player.hp / 100.0)
	_frame(ci, 42, 28, 110, 4)
	rect(ci, 42, 28, roundf(110 * player.fervour / 100.0), 4, Color("e0b45a") if player.fervour >= 50 else Color("7a6236"))
	rect(ci, 97, 27, 1, 6, Color("d9cfb8"))
	for i in 3:
		var x := 44 + i * 14
		var on: bool = i < player.flasks
		rect(ci, x + 2, 36, 4, 3, Color("8b7348"))
		rect(ci, x, 39, 8, 9, Color("0b080c"))
		rect(ci, x + 1, 40, 6, 7, Color("4fae93") if on else Color("2a242c"))
		if on:
			rect(ci, x + 2, 41, 2, 3, Color("c5f4e2"))
	if arena and boss.hp > 0 and boss.state != "sleep":
		_bar(ci, 120, 334, 400, 6, boss.hp / boss.max_hp)
		for i in 3:
			rect(ci, 526 + i * 9, 334, 6, 6, Color("ffe39a") if i < boss.poise else Color("3a3038"))
