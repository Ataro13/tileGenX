# The vityaz: movement, three-hit combo, parry, dodge, flask, prayer, execution and the firebird.
extends Node2D

const Level = preload("res://scripts/level.gd")
const Pivots = preload("res://scripts/pivots.gd")

# wind-up, end of the active part, total time, damage, lunge speed, picture
const SWINGS := [
	{"wind": 0.13, "hit": 0.24, "end": 0.40, "dmg": 22.0, "lunge": 90.0, "art": "strike"},
	{"wind": 0.10, "hit": 0.21, "end": 0.38, "dmg": 24.0, "lunge": 90.0, "art": "upslash"},
	{"wind": 0.24, "hit": 0.36, "end": 0.62, "dmg": 42.0, "lunge": 170.0, "art": "strike"}]

var game: Node2D
var vx := 0.0
var vy := 0.0
var dir := 1.0
var ground := true
var air := 1
var coyote := 0.0
var hp := 100.0
var fervour := 0.0
var flasks := 3
var state := "move"
var t := 0.0
var anim := "idle"
var clock := 0.0
var combo := 0
var queued := false
var struck: Array = []
var inv := 1.0
var safe_x := 0.0
var trail: Array = []
var done := false
var prey: Node2D
var dodge_from := 0.0

func go(new_state: String, new_anim := "") -> void:
	state = new_state
	t = 0.0
	if new_anim != "":
		anim = new_anim

func swing(n: int) -> void:
	go("attack", "windup")
	combo = n
	queued = false
	struck = []
	game.sound.play("swing")

# returns "miss", "blocked", "parried" or "hit"
func hurt(dmg: float, from_x: float, parry := false, attacker: Node2D = null, fell := false) -> String:
	if state == "dead" or state == "execute":
		return "miss"
	if not fell and (inv > 0.0 or (state == "dodge" and t < 0.36)):
		return "miss"
	var side := signf(from_x - position.x)
	if side == 0.0:
		side = 1.0
	var facing := side == dir
	if parry and facing and state == "parry" and t < 0.24:
		game.sound.play("parry")
		game.stop = 0.14
		game.shake = 0.2
		inv = 0.5
		fervour = minf(100.0, fervour + 25.0)
		game.fx.spray(position.x + dir * 22, position.y - 66, game.fx.SPARK, 34, dir, 260)
		if attacker != null:
			var is_boss: bool = attacker.kind == "boss"
			attacker.poise += 1 if is_boss else 3
			if attacker.poise >= (3 if is_boss else 2):
				game.stagger(attacker)
		go("parry", "parry")
		t = 0.3
		return "parried"
	if not fell and facing and state == "parry" and t < 0.5:
		dmg = ceilf(dmg * 0.35)
		game.sound.play("block")
		game.fx.spray(position.x + dir * 20, position.y - 60, game.fx.SPARK, 10, -dir)
		vx = -dir * 110
	else:
		game.sound.play("hurt")
		game.fx.spray(position.x, position.y - 60, game.fx.BLOOD, 26, -side, 190, true)
		if not fell:
			go("hurt", "parry")
			vx = -side * 150
			vy = -150
			ground = false
	hp -= dmg
	if game.lesson < Level.LESSONS.size():
		hp = maxf(10.0, hp)      # the training cannot kill
	game.shake = 0.25
	game.stop = 0.07
	inv = 0.9
	if hp <= 0.0:
		hp = 0.0
		go("dead", "kneel")
		game.deaths += 1
		game.sound.play("death")
	elif fell:
		position = Vector2(safe_x, Level.FLOOR - 30)
		vx = 0.0
		vy = 0.0
		go("move", "idle")
		game.fade = 1.0
	return "hit"

func _start_actions(axis: float) -> void:
	var free := state == "move"
	if free and game.take("attack"):
		var target: Node2D = null
		for e in game.targets():
			if e.state == "stagger" and absf(e.position.x - position.x) < e.reach() + 66 and absf(e.position.y - position.y) < 40:
				target = e
				break
		if target != null:
			go("execute", "windup")
			prey = target
			dir = signf(target.position.x - position.x)
			if dir == 0.0:
				dir = 1.0
			done = false
			game.zoom = 1.0
			game.sound.play("swing")
		elif not ground and game.held("down"):
			go("plunge", "follow")
			vx = 0.0
			vy = 420.0
			struck = []
		else:
			if axis != 0.0:
				dir = signf(axis)
			swing(0)
	elif state == "attack" and game.buffer.attack > 0.0 and t > SWINGS[combo].wind:
		game.buffer.attack = 0.0
		queued = true
	var cancel: bool = free or (state == "attack" and t > SWINGS[combo].hit)
	if cancel and ground and game.take("dodge"):
		if axis != 0.0:
			dir = signf(axis)
		go("dodge", "dodge")
		dodge_from = position.x
		game.sound.play("dodge")
	elif cancel and ground and game.take("parry"):
		if axis != 0.0:
			dir = signf(axis)
		go("parry", "parry")
		vx = 0.0
	elif free and ground and flasks > 0 and hp < 100.0 and game.take("heal"):
		go("heal", "kneel")
		done = false
		vx = 0.0
	elif free and ground and absf(position.x - Level.IDOL) < 40 and game.take("pray"):
		go("pray", "kneel")
		vx = 0.0
		hp = 100.0
		flasks = 3
		game.save_checkpoint(Level.IDOL)
		game.sound.play("heal")
		game.sound.play("toll")
		game.announce("Сохранено", 2.0)
	elif free and ground and fervour >= 50.0 and game.take("fire"):
		fervour -= 50.0
		go("cast", "kneel")
		done = false
		vx = 0.0
		inv = 1.2
		game.dim = 1.9
		game.sound.play("toll")
		game.sound.play("heal")
		if game.lesson == 7:
			game.fired = 0.01
	if (free or cancel) and (ground or coyote > 0.0 or air > 0) and game.take("jump"):
		if not ground and coyote <= 0.0:
			air -= 1
			game.fx.spray(position.x, position.y - 4, game.fx.PUFF, 12, 0, 90)
		vy = -340.0
		ground = false
		coyote = 0.0
		go("move")
		game.sound.play("jump")

func tick(dt: float) -> void:
	var axis: float = (1.0 if game.held("move_right") else 0.0) - (1.0 if game.held("move_left") else 0.0)
	t += dt
	inv = maxf(0.0, inv - dt)
	if state != "dead" and state != "execute":
		_start_actions(axis)

	match state:
		"move":
			if axis != 0.0:
				dir = signf(axis)
			vx += (axis * 150 - vx) * minf(1.0, dt * (14.0 if ground else 8.0))
		"attack":
			var s: Dictionary = SWINGS[combo]
			var active: bool = t > s.wind and t < s.hit
			vx = dir * s.lunge if active else vx * pow(0.001, dt)
			if t < s.wind:
				anim = "follow" if combo == 1 else "windup"
			elif combo != 1 and t > s.hit + 0.04:
				anim = "follow"
			else:
				anim = s.art
			if active:
				for e in game.targets():
					var dx: float = (e.position.x - position.x) * dir
					if not struck.has(e) and dx > -e.reach() and dx < 82 + e.reach() and position.y > e.position.y - e.tall() and position.y - 90 < e.position.y:
						struck.append(e)
						game.strike(e, s.dmg, dir)
			if queued and t > s.hit + 0.03 and combo < 2:
				if axis != 0.0:
					dir = signf(axis)
				swing(combo + 1)
			elif t > s.end:
				go("move")
		"dodge":
			vx = dir * (330.0 if t < 0.34 else 90.0)
			if randf() < 0.7:
				game.fx.spray(position.x - dir * 20, position.y - 2, game.fx.DUST, 1, -dir, 60)
			if t > 0.46:
				go("move")
		"parry":
			vx *= pow(0.001, dt)
			if t > 0.5:
				go("move")
		"cast":
			vx = 0.0
			if not done:             # gather light, then loose the bird
				if randf() < 0.9:
					game.fx.gather(position + Vector2(0, -55))
				if t > 0.42:
					done = true
					anim = "upslash"
					game.cast_firebird()
			elif t > 0.85:
				go("move")
		"hurt":
			vx *= pow(0.05, dt)
			if t > 0.35:
				go("move")
		"heal":
			if not done and t > 0.55:
				done = true
				game.healed = true
				flasks -= 1
				hp = minf(100.0, hp + 45.0)
				game.sound.play("heal")
				game.fx.spray(position.x, position.y - 50, game.fx.LIFE, 20, 0, 90)
			if t > 0.9:
				go("move")
		"pray":
			if t > 1.4:
				go("move")
		"execute":
			vx = 0.0
			position.x += (prey.position.x - dir * (prey.reach() + 44) - position.x) * minf(1.0, dt * 12)
			if not done and t > 0.5:
				done = true
				anim = "strike"
				var is_boss: bool = prey.kind == "boss"
				game.strike(prey, 180.0 if is_boss else 999.0, dir)
				game.fx.spray(prey.position.x - dir * 10, prey.position.y - (110 if is_boss else 40), game.fx.BLOOD, 90, dir, 320, true)
				game.stop = 0.22
				game.shake = 0.45
				game.slow = 0.5
				if is_boss and prey.hp > 0:
					prey.state = "walk"
					prey.t = 1.2
			if t > 0.95:
				go("move")
				inv = 0.6
		"dead":
			vx *= pow(0.01, dt)
			if t > 1.8 and game.mode == "play":
				game.mode = "dead"
	_physics(dt)
	_pick_picture(dt)
	queue_redraw()

func _physics(dt: float) -> void:
	var was_ground := ground
	var holding: bool = game.held("jump")
	if state != "plunge":
		var g := 2200.0 if (vy < 0.0 and not holding and state == "move") else Level.GRAV
		vy = minf(520.0, vy + g * dt)
	var ny := position.y + vy * dt
	var left := 30.0
	var right := Level.END - 30
	if game.arena:
		left = Level.ARENA + 24
		right = Level.ARENA + Level.W - 24
	elif game.lesson < Level.LESSONS.size():
		right = Level.LESSONS[game.lesson].gate - 14
	position.x = clampf(position.x + vx * dt, left, right)
	ground = false
	if vy >= 0.0:
		for l in Level.LEDGES:
			if not game.held("down") and position.x > l.x - 8 and position.x < l.x + l.z + 8 and position.y <= l.y + 1 and ny >= l.y:
				ny = l.y
				ground = true
		if ny >= Level.FLOOR and not Level.in_pit(position.x) and position.y <= Level.FLOOR + 6:
			ny = Level.FLOOR
			ground = true
	position.y = ny
	if ground:
		vy = 0.0
		air = 1
		coyote = 0.1
		if not was_ground:
			game.sound.play("land")
			game.fx.spray(position.x, position.y, game.fx.DUST, 8, 0, 80)
		if position.y == Level.FLOOR and not Level.in_pit(position.x - 40) and not Level.in_pit(position.x + 40):
			safe_x = position.x
	else:
		coyote -= dt
	if state == "plunge":
		for e in game.targets():
			if not struck.has(e) and absf(e.position.x - position.x) < e.reach() + 26 and position.y > e.position.y - e.tall() - 10:
				struck.append(e)
				game.strike(e, 34.0, dir)
		if ground:
			go("attack", "follow")
			combo = 2
			t = SWINGS[2].hit
			game.shake = 0.25
			game.sound.play("root")
			game.fx.spray(position.x, position.y, game.fx.WOOD, 24, 0, 190)
	if position.y > Level.H + 90 and state != "dead":
		hurt(20.0, position.x, false, null, true)

func _pick_picture(dt: float) -> void:
	if state == "move":
		if not ground:
			anim = "jump"
		elif absf(vx) > 30:
			var before := int(clock / Level.STRIDE * 2)
			clock += dt * absf(vx)
			anim = "run%d" % (int(clock / Level.STRIDE * 8) % 8)
			if int(clock / Level.STRIDE * 2) != before:
				game.sound.play("step")
		else:
			anim = "idle"
			clock = 0.0
	if state == "dodge" or (state == "attack" and combo == 2 and t > 0.2):
		trail.append({"pos": position, "anim": anim, "dir": dir, "t": 0.22})
	for g in trail:
		g.t -= dt
	trail = trail.filter(func(g): return g.t > 0.0)

# a sprite with its hips on x and feet on y; idle breathes by lifting the upper body
func _sprite(a: String, at: Vector2, face: float, alpha := 1.0, white := false) -> void:
	var tex: Texture2D = game.white["hero_" + a] if white else game.tex["hero_" + a]
	var piv: Vector2 = Pivots.DATA[a]
	var col := Color(1, 1, 1, alpha)
	draw_set_transform((at - position).round(), 0.0, Vector2(face, 1))
	if a == "idle":
		var lift := 1.0 if sin(game.time * 2.4) > 0.2 else 0.0
		var cut := 62.0
		var w := tex.get_width()
		var h := tex.get_height()
		draw_texture_rect_region(tex, Rect2(-piv.x, -piv.y - lift, w, cut), Rect2(0, 0, w, cut), col)
		draw_texture_rect_region(tex, Rect2(-piv.x, -piv.y + cut - 1, w, h - cut + 1), Rect2(0, cut - 1, w, h - cut + 1), col)
	else:
		draw_texture(tex, -piv, col)
	draw_set_transform(Vector2.ZERO)

func _draw() -> void:
	for g in trail:
		_sprite(g.anim, g.pos, g.dir, g.t * 1.4, true)
	if ground:
		draw_rect(Rect2(-22, -1, 44, 3), Color(0, 0, 0, 0.45))
	var blink := inv > 0.0 and state == "move" and int(inv * 16) % 2 == 1
	_sprite(anim, position, dir, 0.4 if blink else 1.0)
	if state == "hurt" and t < 0.09:
		_sprite(anim, position, dir, 0.9, true)
	var c := Vector2(0, -56)
	if state == "attack":
		var s: Dictionary = SWINGS[combo]
		var k: float = (t - s.wind) / (s.hit - s.wind + 0.06)
		if k > 0.0 and k < 1.0:
			if combo == 1:
				game.crescent(self, c, dir, 82, 1.5, -1.3, 1.0 - k * 0.7)
			else:
				game.crescent(self, c, dir, 112 if combo == 2 else 92, -2.1, 0.7, 1.0 - k * 0.7)
	if state == "parry" and t < 0.24:
		draw_rect(Rect2(dir * 30 - 1, -96, 2, 10), Color.WHITE)
		draw_rect(Rect2(dir * 30 - 5, -92, 10, 2), Color.WHITE)
