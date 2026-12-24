# Automated playthrough used by CI:
#   godot --path godot --fixed-fps 60 res://tools/smoke.tscn
# A bot presses the real input actions. It is kept alive artificially, so this
# proves that the game can be finished, not that the difficulty is right.
# With a window (not --headless) it also saves screenshots to the user data folder.
extends Node

const Level = preload("res://scripts/level.gd")

var game: Node2D
var frame := 0
var holds := {}
var moving := 0
var stage := ""
var shots := {}
var died := false
var paused := false
var last_attack := 0

func _ready() -> void:
	process_physics_priority = -10
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://smoke.cfg"))
	game = load("res://scenes/main.tscn").instantiate()
	game.save_path = "user://smoke.cfg"
	game.pause_on_focus_loss = false
	add_child(game)

func tap(action: String, frames := 2) -> void:
	if holds.has(action):
		return
	Input.action_press(action)
	holds[action] = frames

func move(side: int) -> void:
	if side == moving:
		return
	moving = side
	Input.action_release("move_left")
	Input.action_release("move_right")
	if side != 0:
		Input.action_press("move_right" if side > 0 else "move_left")

func report(text: String) -> void:
	print("RESULT %6.1fs %s" % [frame / 60.0, text])

func shot(title: String) -> void:
	if shots.has(title) or DisplayServer.get_name() == "headless":
		return
	shots[title] = true
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	image.resize(384, 216, Image.INTERPOLATE_LANCZOS)
	image.save_jpg("user://shot_%s.jpg" % title, 0.65)

func finish(ok: bool, text: String) -> void:
	report(("PASS: " if ok else "FAIL: ") + text)
	set_physics_process(false)
	await get_tree().create_timer(0.5).timeout
	get_tree().quit(0 if ok else 1)

func _physics_process(_dt: float) -> void:
	frame += 1
	for a in holds.keys():
		holds[a] -= 1
		if holds[a] <= 0:
			Input.action_release(a)
			holds.erase(a)
	var p: Node2D = game.player
	if frame % 1200 == 0:
		report("at x=%d y=%d %s boss=%s %d" % [p.position.x, p.position.y, p.state, game.boss.state, game.boss.hp])
	var now := "%s/%d" % [game.mode, game.lesson]
	if game.mode == "cutscene":
		now = "cutscene/%d" % game.slide_n
	if now != stage:
		stage = now
		report("%s x=%d hp=%d" % [now, p.position.x, p.hp])
	if frame > 60 * 400:
		var around: Array = []
		for e in game.foes:
			around.append("%s@%d,%d %s %d" % [e.kind, e.position.x, e.position.y, e.state, e.hp])
		report("foes %s dir=%d moving=%d holds=%s buffer=%s ground=%s" % [around, p.dir, moving, holds, game.buffer, p.ground])
		finish(false, "timeout at %s x=%d y=%d state=%s boss=%s %d" % [now, p.position.x, p.position.y, p.state, game.boss.state, game.boss.hp])
		return
	match game.mode:
		"menu":
			move(0)
			if frame == 30:
				shot("1_menu")
			if frame == 60:
				tap("confirm")
		"cutscene":
			if game.slide_t > 3.5:
				if game.slide_n == 1:
					shot("2_cutscene")
				tap("confirm")
		"pause":
			if frame % 30 == 0:
				tap("confirm")
		"dead":
			move(0)
			if frame % 30 == 0:
				report("respawn from checkpoint %d" % game.checkpoint)
				tap("confirm")
		"win":
			shot("7_win")
			finish(died and paused, "boss defeated, deaths=%d, pause=%s, death=%s" % [game.deaths, paused, died])
		"play":
			_play(p)

func _play(p: Node2D) -> void:
	var x := p.position.x
	if game.lesson < Level.LESSONS.size():
		_train(p, x)
		return
	if not paused:
		paused = true
		tap("pause")
		return
	# die once to check the respawn, then stay alive
	if game.arena and not died and game.boss.state == "walk":
		died = true
		p.inv = 0.0
		p.hurt(999.0, x, false, null, true)
		return
	if p.state != "dead":
		p.hp = maxf(p.hp, 80.0)
		p.inv = maxf(p.inv, 0.2)    # no knockback: an upyr guarding a pit can loop the bot
	if game.checkpoint < Level.IDOL and absf(x - Level.IDOL) < 30:
		move(0)
		tap("pray")
		return
	var enemy: Node2D = null
	for e in game.targets():
		if absf(e.position.x - x) < e.reach() + 70:
			enemy = e
	if game.arena and game.boss.state not in ["gone", "dying"]:
		enemy = game.boss
	if x > 2500 and x < 3000:
		shot("5_forest")
	if game.arena and game.boss.state in ["rootWind", "clawWind"]:
		shot("6_boss")
	if enemy != null and not Level.in_pit(x):
		var side := 1 if enemy.position.x > x else -1
		if absf(enemy.position.x - x) > enemy.reach() + 55:
			move(side)
		else:
			move(0)
			if p.state == "move" and p.dir != side:
				move(side)
		if absf(enemy.position.x - x) < enemy.reach() + 70 and frame - last_attack > 9:
			last_attack = frame
			tap("fire" if p.fervour >= 100 else "attack")
		return
	move(1)
	for pit in Level.PITS:
		if x > pit.x - 34 and x < pit.x - 6 and p.ground:
			tap("jump", 30)
		elif not p.ground and x > pit.x and x < pit.y and p.vy > 40 and p.air > 0:
			tap("jump", 30)

func _train(p: Node2D, x: float) -> void:
	match game.lesson:
		0:
			move(1)
		1:
			var goal := Level.SPARK_AT.x
			move(1 if x < goal - 8 else (-1 if x > goal + 8 else 0))
			if p.ground and ((x > 436 and x < 466) or absf(x - goal) < 30):
				tap("jump", 30)
			elif not p.ground and p.vy > -30 and p.air > 0:
				tap("jump", 30)
		2:
			move(1 if x < 840 else (-1 if x > 870 else 0))
			if x >= 830 and x <= 880 and frame - last_attack > 10:
				last_attack = frame
				move(0)
				p.dir = 1.0
				tap("attack")
				if p.combo == 1:
					shot("3_training")
		3:
			if p.state == "dodge":
				return
			if x < 1045:
				move(1)
			elif x > 1075:
				move(-1)
			else:
				move(1)
				tap("dodge")
		4, 5:
			var e: Node2D = game.trainee
			if not game.foes.has(e):
				move(0)
				return
			var side := 1 if e.position.x > x else -1
			if e.state == "stagger":
				move(side if absf(e.position.x - x) > 60 else 0)
				if absf(e.position.x - x) <= 70:
					tap("attack")
			else:
				var away := absf(e.position.x - x)
				move(side if away > 56 else 0)
				p.dir = side
				if e.state == "wind" and e.t <= 0.07 and away < 80:
					shot("4_parry")
					tap("parry")
		6:
			move(0)
			if frame % 20 == 0:
				tap("heal")
		7:
			move(0)
			p.dir = 1.0
			if p.state == "move" and frame % 20 == 0:
				tap("fire")
			if not game.fx.birds.is_empty() and game.fx.birds[0].t > 0.25:
				shot("4_firebird")
