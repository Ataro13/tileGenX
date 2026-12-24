# Used by CI: plays every animation of the hero, drives the first level with the
# hero's own movement code and saves a screenshot.
extends Node

const ANIMS := ["idle", "run", "attack", "jump", "fall", "skill", "roll"]
var failures: Array = []

func expect(ok: bool, what: String) -> void:
	print("CHECK %s %s" % ["ok" if ok else "FAIL", what])
	if not ok:
		failures.append(what)

func _ready() -> void:
	var stage := Node2D.new()
	add_child(stage)
	var back := ColorRect.new()
	back.color = Color("27344e")
	back.size = Vector2(960, 540)
	stage.add_child(back)
	var scene: PackedScene = load("res://characters/lumi/lumi.tscn")
	for i in ANIMS.size():
		var art: Node2D = scene.instantiate()
		art.position = Vector2(130 + (i % 3) * 300, 200 + (i / 3) * 220)
		stage.add_child(art)
		var player: AnimationPlayer = art.get_node("AnimationPlayer")
		expect(player.has_animation(ANIMS[i]), "Lumi has %s" % ANIMS[i])
		player.play(ANIMS[i])
		player.seek(player.current_animation_length * [0.3, 0.3, 0.5, 0.5, 0.5, 0.1, 0.4][i], true)
		player.pause()
		expect(art.get_node("Sprite").texture != null, "Lumi has a sprite sheet")
	if DisplayServer.get_name() != "headless":
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("user://shot_heroes.png")
	stage.queue_free()

	# the cutscene from start to finish, with a picture of the first line
	var intro: Node2D = load("res://levels/intro/intro.tscn").instantiate()
	add_child(intro)
	intro.set_physics_process(false)
	var done := [false]
	intro.finished.connect(func(): done[0] = true)
	var phases := {}
	var pictured := false
	for n in 1500:
		intro.tick(1.0 / 60, false, false)
		phases[intro.phase] = true
		if not pictured and intro.phase == "talk" and intro.line_time > 2.0:
			pictured = true
			if DisplayServer.get_name() != "headless":
				await get_tree().process_frame
				await RenderingServer.frame_post_draw
				var still := get_viewport().get_texture().get_image()
				still.resize(480, 270, Image.INTERPOLATE_NEAREST)
				still.save_jpg("user://shot_intro.jpg", 0.25)
		if n % 4 == 0:
			await get_tree().process_frame
		if done[0]:
			break
	expect(done[0] and phases.has("talk") and phases.has("run") and phases.has("leave"), "the cutscene plays to the end")
	intro.queue_free()
	await get_tree().process_frame

	Engine.set_meta("from_intro", true)
	var show: Node2D = load("res://levels/level1/level1.tscn").instantiate()
	add_child(show)
	show.set_physics_process(false)
	var hero: Node2D = show.hero
	var door := hero.position.x
	for n in 90:
		show.tick(1.0 / 60, 0.0, false, false, false)
	expect(show.walk_to == 0.0 and hero.position.x > door + 80, "Lumi walks out of her house")
	show.invulnerable = 999.0
	var x := hero.position.x
	for n in 30:
		show.tick(1.0 / 60, 1.0, false, false, false)
	expect(hero.position.x > x + 90 and hero.player.current_animation == "run", "Lumi runs")
	var seen := {}
	var top := hero.position.y
	for n in 80:
		show.tick(1.0 / 60, 0.0, n == 0, false, false)
		seen[hero.player.current_animation] = true
		top = minf(top, hero.position.y)
	expect(seen.has("jump") and seen.has("fall") and top < hero.floor_y - 60 and hero.position.y == hero.floor_y, "Lumi jumps and lands")

	# three swipes destroy the blot, one health point each
	expect(show.blots.size() == 3, "three blots are placed in the scene")
	for node in ["Декорации/ДомЛуми", "Древо/ДревоЭха", "ДальниеДомики/Домик1", "Старт"]:
		expect(show.has_node(node), "the scene has %s" % node)
	var blot: Node2D = show.blot
	blot.speed = 0.0
	for swipe in 3:
		hero.position.x = 300.0
		hero.art.scale.x = 1.0
		blot.position.x = 360.0
		blot.knock = 0.0
		var before: int = blot.health
		var shot_taken := false
		show.tick(1.0 / 60, 0.0, false, false, true)
		for n in 40:
			await get_tree().process_frame
			show.tick(1.0 / 60, 0.0, false, false, false)
			if not shot_taken and hero.is_hitting() and DisplayServer.get_name() != "headless":
				shot_taken = true
		expect(blot.health == before - 1, "swipe %d takes one health point" % (swipe + 1))
		expect(not hero.attacking, "swipe %d ends" % (swipe + 1))
	expect(not blot.alive(), "the blot bursts after three swipes")

	hero.position.x = 300.0
	hero.art.scale.x = 1.0
	show.tick(1.0 / 60, 0.0, false, false, false, true)
	expect(hero.rolling and hero.player.current_animation == "roll", "Lumi starts the roll")
	for n in 40:
		await get_tree().process_frame
		show.tick(1.0 / 60, 0.0, false, false, false)
	expect(not hero.rolling and hero.position.x > 420.0, "Lumi rolls forward and stops")

	hero.step(1.0 / 60, 0.0, false, true)
	expect(hero.using_skill, "Lumi starts the skill")
	for n in 90:
		await get_tree().process_frame
		hero.step(1.0 / 60, 0.0, false, false)
	expect(not hero.using_skill, "Lumi finishes the skill")
	# walk to the far end and take a picture there
	hero.position.x = 1500.0
	for n in 20:
		show.tick(1.0 / 60, 1.0, false, false, false)
		await get_tree().process_frame
	expect(hero.position.x > 1550.0 and show.camera.position.x > 1500.0, "the camera follows Lumi")
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		var picture := get_viewport().get_texture().get_image()
		picture.resize(480, 270, Image.INTERPOLATE_NEAREST)
		picture.save_jpg("user://shot_level.jpg", 0.6)
	expect(not blot.alive() or blot.health == 3, "the blot comes back whole")
	show.invulnerable = 0.0
	hero.position.x = 700.0
	show.hurt(760.0)
	expect(show.health == 2 and show.hud.hearts[2].texture == Hud.EMPTY, "a touch costs one heart")
	show.hurt(760.0)
	show.hurt(760.0)
	expect(show.health == 3 and hero.position.x == show.get_node("Старт").position.x, "with no hearts left she starts again")
	print("CHECK done, failures: %d" % failures.size())
	get_tree().quit(1 if failures else 0)
