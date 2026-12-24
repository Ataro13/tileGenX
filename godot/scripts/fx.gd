# Particles, blood stains, root spikes and the firebird spell.
extends Node2D

const Level = preload("res://scripts/level.gd")

const BLOOD := [Color("7a1418"), Color("a4201f"), Color("4d0b10")]
const SPARK := [Color("ffffff"), Color("ffe39a"), Color("ffad42")]
const WOOD := [Color("2b2430"), Color("4a3b34"), Color("b56a32")]
const DUST := [Color("6d6a72"), Color("b3ada0")]
const PUFF := [Color("c9c4b6"), Color("8b8f9e")]
const LIFE := [Color("9be8c8"), Color("ffffff")]
const STRAW := [Color("c9a85a"), Color("8a6d38"), Color("e3cc85")]
const ASHFIRE := [Color("ffad42"), Color("ffe39a"), Color("3a2c30")]
const EMBER := [Color("fff6c8"), Color("ffd35a"), Color("ff8a2a"), Color("d8401f")]

var game: Node2D
var bits: Array = []
var stains: Array = []
var roots: Array = []
var birds: Array = []
var flames: Array = []
var rings: Array = []

func clear() -> void:
	bits = []
	stains = []
	roots = []
	birds = []
	flames = []
	rings = []

func spray(x: float, y: float, colors: Array, n: int, side := 0.0, force := 160.0, stain := false) -> void:
	for i in n:
		bits.append({"p": Vector2(x, y), "v": Vector2((randf() - 0.5) * force + side * force * randf(), -randf() * force + 30),
			"t": 0.4 + randf() * 0.7, "c": colors[i % colors.size()], "s": 1 + int(randf() * 2.4), "g": 520.0, "stain": stain, "glow": false})

func gather(at: Vector2) -> void:
	var a := randf() * TAU
	var d := Vector2(cos(a), sin(a))
	bits.append({"p": at + d * 70, "v": -d * 200, "t": 0.3, "c": SPARK[randi() % 3], "s": 3, "g": 0.0, "stain": false, "glow": true})

func ember(x: float, y: float, n: int, spread: float, lift := 60.0) -> void:
	for i in n:
		bits.append({"p": Vector2(x + (randf() - 0.5) * spread, y + (randf() - 0.5) * spread), "v": Vector2((randf() - 0.5) * 60, -randf() * lift),
			"t": 0.3 + randf() * 0.8, "c": EMBER[randi() % 4], "s": 1 + randi() % 3, "g": -30.0, "stain": false, "glow": true})

func add_root(x: float, delay: float) -> void:
	roots.append({"x": x, "delay": delay, "t": 0.0, "hit": false})

func add_bird(x: float, y: float, side: float) -> void:
	birds.append({"p": Vector2(x, y), "dir": side, "t": 0.0, "struck": [], "last": -1})

func add_ring(x: float, y: float, t := 0.0) -> void:
	rings.append({"p": Vector2(x, y), "t": t})

func tick(dt: float) -> void:
	for b in birds:
		b.t += dt
		b.p.x += b.dir * (180 + minf(1.0, b.t * 2) * 260) * dt
		b.p.y += (Level.FLOOR - 92 + sin(b.t * 9) * 12 - b.p.y) * minf(1.0, dt * 5)
		ember(b.p.x - b.dir * 50, b.p.y + 6, 7, 40)
		ember(b.p.x, b.p.y, 2, 60)
		var cell := int(b.p.x / 22)
		if cell != b.last and not Level.in_pit(b.p.x):
			b.last = cell
			flames.append({"x": b.p.x, "t": 0.0, "tick": 0.2 + randf() * 0.2})
		for e in game.targets():
			if not b.struck.has(e) and absf(e.position.x - b.p.x) < e.reach() + 40:
				b.struck.append(e)
				game.burn(e, 90.0 if e.kind == "boss" else 70.0)
				game.stop = 0.09
				game.shake = 0.4
				game.sound.play("hit")
				add_ring(e.position.x, e.position.y - 60)
		if b.t > 1.5:
			ember(b.p.x, b.p.y, 80, 70, 160)
			add_ring(b.p.x, b.p.y)
			game.sound.play("fire")
	birds = birds.filter(func(b): return b.t <= 1.5)
	for f in flames:
		f.t += dt
		f.tick -= dt
		if randf() < 0.15:
			ember(f.x, Level.FLOOR - 16, 1, 14, 90)
		if f.tick <= 0.0:
			f.tick = 0.5
			for e in game.targets():
				if absf(e.position.x - f.x) < 12 and e.position.y > Level.FLOOR - 40:
					game.burn(e, 4.0)
	flames = flames.filter(func(f): return f.t < 1.4)
	for r in rings:
		r.t += dt
	rings = rings.filter(func(r): return r.t < 0.5)
	var p: Node2D = game.player
	for r in roots:
		if r.delay > 0.0:
			r.delay -= dt
			if randf() < 0.4:
				spray(r.x, Level.FLOOR, [Color("4a3b34"), Color("8a7a68")], 1, 0, 70)
			if r.delay <= 0.0:
				game.sound.play("root")
				spray(r.x, Level.FLOOR, WOOD, 10, 0, 150)
			continue
		r.t += dt
		if not r.hit and r.t < 0.3 and absf(p.position.x - r.x) < 20 and p.position.y > Level.FLOOR - 60:
			r.hit = p.hurt(20.0, r.x) != "miss"
	roots = roots.filter(func(r): return r.t < 0.7)
	for q in bits:
		q.t -= dt
		q.v.y += q.g * dt
		q.p += q.v * dt
		if q.stain and q.p.y >= Level.FLOOR and q.v.y > 0 and not Level.in_pit(q.p.x):
			q.t = 0.0
			if stains.size() < 260:
				stains.append(Vector3(q.p.x, Level.FLOOR + randi() % 7, q.s + 1))
	bits = bits.filter(func(q): return q.t > 0.0)
	queue_redraw()

func _draw() -> void:
	if game == null:
		return
	for r in roots:
		if r.delay > 0.0:
			draw_rect(Rect2(r.x - 14, Level.FLOOR - 2, 28, 2), Color("c2442a") if int(game.time * 14) % 2 == 1 else Color("6e1c1a"))
			continue
		var height: float = minf(1.0, r.t / 0.08) * (1.0 - (r.t - 0.45) / 0.25 if r.t > 0.45 else 1.0) * 66
		for spike in [Vector3(-9, 0.65, -1), Vector3(0, 1.0, 0.5), Vector3(9, 0.55, 1)]:
			var top: float = height * spike.y
			var k := 0.0
			while k < top:
				var w: float = maxf(1.0, roundf(8 * (1 - k / top)))
				var x: float = r.x + spike.x + spike.z * pow(k / 10.0, 1.5)
				draw_rect(Rect2(x - w / 2 - 1, Level.FLOOR - k, w + 2, 1), Color("07050a"))
				draw_rect(Rect2(x - w / 2, Level.FLOOR - k, w, 1), Color("6a4a38") if int(k) % 9 < 2 else Color("2b2029"))
				k += 1.0
	for q in bits:
		if not q.glow:
			draw_rect(Rect2(q.p.round(), Vector2(q.s, q.s)), q.c)
