# Saplings, upyr monks and the training dummy. The boss extends this class.
extends Node2D

const Level = preload("res://scripts/level.gd")
const Pivots = preload("res://scripts/pivots.gd")

var game: Node2D
var kind := "sapling"          # sapling | upyr | dummy | boss
var home := 0.0
var patrol := 60.0
var hp := 60.0
var max_hp := 60.0
var dir := -1.0
var state := "walk"
var t := 0.0
var flash := 0.0
var poise := 0
var hit_done := false
var training := false
var wobble := 0.0
var hold := 0.0

func setup(g: Node2D, k: String, x: float, range_: float, health: float) -> void:
	game = g
	kind = k
	position = Vector2(x, Level.FLOOR)
	home = x
	patrol = range_
	hp = health
	max_hp = health

func reach() -> float:
	return 62.0 if kind == "boss" else 16.0

func tall() -> float:
	if kind == "boss":
		return 170.0
	return 96.0 if kind != "sapling" else 70.0

func _walk(v: float, dt: float) -> void:
	var nx := position.x + v * dt
	if not Level.in_pit(nx + signf(v) * 22):
		position.x = nx

func tick(dt: float) -> void:
	queue_redraw()
	flash = maxf(0.0, flash - dt)
	if kind == "dummy":
		wobble *= pow(0.04, dt)
		return
	var upyr := kind == "upyr"
	var p: Node2D = game.player
	t -= dt
	var dx := p.position.x - position.x
	var dist := absf(dx)
	var sees: bool = dist < 190 and absf(p.position.y - position.y) < 70 and p.state != "dead"
	match state:
		"walk":
			if sees:
				dir = signf(dx) if dx != 0.0 else 1.0
				if dist > (66.0 if upyr else 52.0):
					_walk(dir * (34.0 if upyr else 48.0), dt)
				elif t <= 0.0:
					state = "wind"
					t = 0.75 if upyr else 0.55
			else:
				if absf(position.x - home) > patrol:
					dir = signf(home - position.x)
				_walk(dir * 22, dt)
		"wind":
			if t <= 0.0:
				state = "bite"
				t = 0.28
				hit_done = false
				game.sound.play("swing")
		"bite":
			_walk(dir * (130.0 if upyr else 190.0), dt)
			if not hit_done and absf(p.position.x - position.x) < (58.0 if upyr else 40.0) and absf(p.position.y - position.y) < 60:
				var dmg := 6.0 if training else (22.0 if upyr else 16.0)
				var r: String = p.hurt(dmg, position.x, true, self)
				if r != "miss":
					hit_done = true
				if r == "parried" and state == "bite":
					state = "recoil"
					t = 0.9
			if state == "bite" and t <= 0.0:
				state = "walk"
				t = 0.9
		"recoil", "stagger":
			if t <= 0.0:
				state = "walk"
				t = 0.5

func picture() -> String:
	return "sapling" if kind == "sapling" else "upyr_idle"

func _draw() -> void:
	if game == null:
		return
	if kind == "dummy":
		var d: Texture2D = game.tex.dummy
		draw_set_transform(Vector2(0, 2), wobble * sin(game.time * 24) * 0.5 + wobble * 0.2)
		draw_texture(d, Vector2(-d.get_width() / 2.0, -d.get_height()))
		draw_set_transform(Vector2.ZERO)
		return
	var boss := kind == "boss"
	var upyr := kind == "upyr"
	if boss and state == "gone":
		return
	var pic := picture()
	var sprite: Texture2D = game.tex[pic]
	var piv: Vector2 = game.pivot(pic)
	# a little puppet motion on top of the drawn poses
	var time: float = game.time
	var rot := 0.0
	var sx := 1.0
	var sy := 1.0 + sin(time * (2.0 if boss else 4.0) + position.x * 0.01) * 0.012
	var off := Vector2.ZERO
	match state:
		"walk":
			var f := 4.0 if boss else 8.0
			rot = sin(time * f) * 0.03
			off.y = -absf(sin(time * f)) * (4.0 if boss else 2.0)
		"wind":
			rot = -0.16
			off.x = -6
			sy *= 1.04
		"bite":
			rot = 0.26
			off.x = 10
			sx = 1.08
			sy *= 0.93
		"clawWind", "intro":
			off.x = sin(time * 47) * 2
		"rootWind":
			sy *= 1.06
			off.x = sin(time * 60) * 2
		"leapWind":
			sy *= 0.86
			sx = 1.08
		"stagger":
			sy *= 0.9
			rot = 0.06 + sin(time * 5) * 0.02
		"recoil":
			rot = -0.2
	var wide := 130.0 if boss else (34.0 if upyr else 40.0)
	if position.y >= Level.FLOOR:
		draw_rect(Rect2(-wide / 2, Level.FLOOR - 2 - position.y, wide, 4), Color(0, 0, 0, 0.5))
	var alpha := 1.0
	if state == "sleep":
		alpha = 0.6
	if state == "dying":
		alpha = maxf(0.0, t / 3.4)
	# the leshy is painted facing left, the upyr facing right
	var face := dir if upyr else -dir
	draw_set_transform(Vector2(off.x * dir, off.y + (5.0 if boss else 2.0)).round(), (rot if upyr else -rot) * face, Vector2(face * sx, sy))
	draw_texture(sprite, -piv, Color(1, 1, 1, alpha))
	if flash > 0.0:
		draw_texture(game.white[pic], -piv, Color(1, 1, 1, 0.7))
	draw_set_transform(Vector2.ZERO)
	if upyr and state == "bite":
		game.crescent(self, Vector2(0, -50), dir, 52, -1.7, 1.1, 0.7)
	if state == "wind" or state == "clawWind":     # a glint: this blow can be parried
		var g := Vector2(dir * (72.0 if boss else (16.0 if upyr else 24.0)), -(128.0 if boss else (84.0 if upyr else 52.0)))
		var r := 4.0 + sin(time * 30) * 2
		draw_rect(Rect2(g.x - 1, g.y - r, 2, r * 2), Color.WHITE)
		draw_rect(Rect2(g.x - r, g.y - 1, r * 2, 2), Color.WHITE)
	var top := -190.0 if boss else (-108.0 if upyr else -float(sprite.get_height()) - 6)
	if state == "stagger":
		for i in 4:
			draw_rect(Rect2(cos(time * 5 + i * 1.57) * 22, top + sin(time * 5 + i * 1.57) * 5, 3, 3), Color("ffe39a"))
	elif not boss and hp < max_hp and hp > 0:
		draw_rect(Rect2(-17, top, 34, 4), Color.BLACK)
		draw_rect(Rect2(-16, top + 1, roundf(32 * hp / max_hp), 2), Color("a4201f"))
