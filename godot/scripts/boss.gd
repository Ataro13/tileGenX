# Леший, хозяин мёртвого бора: claw charge, root lines, leap, and a second phase.
extends "res://scripts/foe.gd"

var phase := 1
var last := ""
var vx := 0.0
var vy := 0.0

func setup_boss(g: Node2D) -> void:
	setup(g, "boss", Level.ARENA + 620, 0, 900)
	state = "sleep"

func picture() -> String:
	if state in ["intro", "clawWind", "rootWind", "leapWind", "leap"]:
		return "leshy_wind"
	if state == "claw" or state == "stagger" or hold > 0.0:
		return "leshy_claw"
	return "leshy_idle"

func _next_move() -> void:
	var p: Node2D = game.player
	var near := absf(p.position.x - position.x) < 150
	var options: Array = ["claw", "claw", "roots", "leap"] if near else ["roots", "leap", "walk"]
	var pick: String = options[randi() % options.size()]
	if pick == last:
		pick = options[(options.find(pick) + 1) % options.size()]
	last = pick
	hit_done = false
	var side := signf(p.position.x - position.x)
	if side != 0.0:
		dir = side
	var fast := 0.75 if phase == 2 else 1.0
	match pick:
		"claw":
			state = "clawWind"
			t = 0.75 * fast
			game.sound.play("roar")
		"roots":
			state = "rootWind"
			t = 0.8 * fast
		"leap":
			state = "leapWind"
			t = 0.65 * fast
		_:
			state = "walk"
			t = 0.9

func _clamp() -> void:
	position.x = clampf(position.x, Level.ARENA + 80, Level.ARENA + Level.W - 80)

func _touch(range_: float, dmg: float, parry: bool) -> void:
	var p: Node2D = game.player
	if hit_done:
		return
	var dx := (p.position.x - position.x) * dir
	if dx > -50 and dx < range_ and p.position.y > Level.FLOOR - 110:
		if p.hurt(dmg, position.x, parry, self) != "miss":
			hit_done = true

func tick(dt: float) -> void:
	queue_redraw()
	var p: Node2D = game.player
	t -= dt
	flash = maxf(0.0, flash - dt)
	hold = maxf(0.0, hold - dt)
	if state == "sleep":
		if p.position.x > Level.ARENA + 130:
			game.arena = true
			state = "intro"
			t = 2.4
			game.sound.play("roar")
			game.sound.play("toll")
			game.announce("Леший", 2.4)
			game.shake = 0.6
		return
	if state == "dying":
		if randf() < 0.8:
			game.fx.spray(position.x + randf_range(-70, 70), position.y - randf() * 160, game.fx.ASHFIRE, 4, 0, 120)
		if t <= 0.0:
			state = "gone"
			game.victory()
		return
	if state == "gone" or p.state == "dead":
		return
	if phase == 1 and hp < max_hp / 2 and state != "stagger":
		phase = 2
		state = "intro"
		t = 1.6
		game.sound.play("roar")
		game.shake = 0.7
		game.announce("Бор пробуждается", 1.6)
		game.summon_saplings()
	var speed := 1.3 if phase == 2 else 1.0
	match state:
		"intro":
			if t <= 0.0:
				state = "walk"
				t = 0.5
		"walk":
			var side := signf(p.position.x - position.x)
			dir = side if side != 0.0 else 1.0
			if absf(p.position.x - position.x) > 110:
				position.x += dir * 55 * speed * dt
				_clamp()
			if t <= 0.0:
				_next_move()
		"clawWind":
			if t <= 0.0:
				state = "claw"
				t = 0.3
				game.sound.play("swing")
		"claw":
			position.x += dir * 210 * speed * dt
			_clamp()
			_touch(170, 26, true)
			if t <= 0.0 and state == "claw":
				state = "rest"
				t = 0.55 if phase == 2 else 0.95
				hold = 0.45
		"rootWind":
			if t <= 0.0:
				game.sound.play("root")
				game.shake = 0.35
				var lines: Array = [dir, -dir] if phase == 2 else [dir]
				for d in lines:
					for i in 9:
						var x: float = position.x + d * (80 + i * 58)
						if x > Level.ARENA and x < Level.ARENA + Level.W:
							game.fx.add_root(x, 0.35 + i * 0.11)
				state = "rest"
				t = 1.5
		"leapWind":
			if t <= 0.0:
				state = "leap"
				vy = -430.0
				vx = (clampf(p.position.x, Level.ARENA + 90, Level.ARENA + Level.W - 90) - position.x) / 0.96
		"leap":
			vy += Level.GRAV * dt
			position += Vector2(vx, vy) * dt
			_clamp()
			if position.y >= Level.FLOOR and vy > 0.0:
				position.y = Level.FLOOR
				game.sound.play("root")
				game.shake = 0.6
				game.fx.spray(position.x, Level.FLOOR, game.fx.WOOD, 40, 0, 260)
				if absf(p.position.x - position.x) < 100 and p.position.y > Level.FLOOR - 30:
					p.hurt(30.0, position.x)
				game.fx.add_root(position.x - 100, 0.3)
				game.fx.add_root(position.x + 100, 0.3)
				state = "rest"
				t = 0.7 if phase == 2 else 1.2
		"rest", "stagger":
			if t <= 0.0:
				state = "walk"
				t = 0.2 if phase == 2 else 0.6
