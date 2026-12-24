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
	expect(done[0] and phases.has("talk") and phases.has("leave"), "the cutscene plays to the end")
	expect(intro.sound.played.has("quake") and intro.sound.played.has("pop"), "the cutscene has its sounds")
	intro.queue_free()
	await get_tree().process_frame

	Engine.set_meta("from_intro", true)
	var show: Node2D = load("res://levels/level1/level1.tscn").instantiate()
	add_child(show)
	show.set_physics_process(false)
	var hero: Node2D = show.hero
	for n in 60:
		show.tick(1.0 / 60, 0.0, false, false, false)
	expect(show.fade.color.a == 0.0 and hero.position.x == show.get_node("Старт").position.x, "the level fades in with Lumi outside her house")
	# the owl steps out of a portal, speaks, and leaves
	expect(show.talking(), "the owl appears at the start")
	for n in 90:
		await get_tree().process_frame
		show.tick(1.0 / 60, 1.0, false, false, false)
	expect(show.owl.state == "talk" and show.dialog.visible and hero.position.x == show.get_node("Старт").position.x, "Lumi listens to the owl")
	if DisplayServer.get_name() != "headless":
		for n in 90:
			show.tick(1.0 / 60, 0.0, false, false, false)
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var talk := get_viewport().get_texture().get_image()
		talk.resize(480, 270, Image.INTERPOLATE_NEAREST)
		talk.save_jpg("user://shot_owl.jpg", 0.5)
	for n in 6:
		show.tick(1.0 / 60, 0.0, true, false, false)
		show.tick(1.0 / 60, 0.0, false, false, false)
	for n in 120:
		await get_tree().process_frame
		show.tick(1.0 / 60, 0.0, false, false, false)
	expect(not show.owl.busy() and not show.dialog.visible, "the owl goes back through the portal")
	# the other lessons are tried one by one below
	for id in ["blot", "колючки", "дым", "end"]:
		show.told[id] = true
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

	# training: at first only running, jumping and the tail
	expect(not show.talents.has("roll") and not show.talents.has("light"), "roll and light are locked at the start")
	hero.position.x = 300.0
	show.tick(1.0 / 60, 0.0, false, true, false, true)
	expect(not hero.rolling and not hero.using_skill, "locked skills do nothing")
	expect(show.skills.is_locked("roll") and show.skills.is_locked("light") and not show.skills.is_locked("tail"), "the HUD shows which skills are locked")
	expect(show.stars.size() == 18 and show.islets.size() == 18 and show.walls.size() == 2, "the training objects are in the level")
	show.toggle_menu()
	expect(show.menu.visible and not show.talents.learn("roll"), "the talent tree opens; no stars, no talent")
	show.toggle_menu()

	# stars are picked up, and an islet can be jumped onto
	hero.position.x = 415.0
	show.tick(1.0 / 60, 0.0, false, false, false)
	expect(show.talents.stars == 1, "Lumi picks up a star shard")
	hero.position.x = 540.0
	for n in 80:
		await get_tree().process_frame
		show.tick(1.0 / 60, 0.0, n == 0, false, false)
	expect(hero.position.y == show.islets[0].position.y, "Lumi lands on an islet")
	for n in 80:
		await get_tree().process_frame
		show.tick(1.0 / 60, -1.0 if n < 30 else 0.0, false, false, false)
	expect(hero.position.y == show.ground_y, "she drops off its edge")

	# thorns stop her until she can roll
	var thorns: Obstacle = show.walls[0]
	show.told.erase("колючки")
	hero.position.x = thorns.position.x - 250.0
	show.tick(1.0 / 60, 0.0, false, false, false)
	expect(show.talking() and show.told.has("колючки"), "the owl explains the thorns")
	show.skip_talk()
	for n in 90:
		await get_tree().process_frame
		show.tick(1.0 / 60, 0.0, false, false, false)
	hero.position.x = thorns.position.x - 80.0
	for n in 40:
		show.tick(1.0 / 60, 1.0, false, false, false)
	expect(hero.position.x <= thorns.position.x - thorns.half_width + 0.1, "thorns block the way")
	show.talents.stars = 7
	show.toggle_menu()
	show.menu.buttons.roll.pressed.emit()
	if DisplayServer.get_name() != "headless":
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var tree := get_viewport().get_texture().get_image()
		tree.resize(480, 270, Image.INTERPOLATE_NEAREST)
		tree.save_jpg("user://shot_menu.jpg", 0.5)
	show.menu.buttons.light.pressed.emit()
	show.menu.buttons.power.pressed.emit()
	show.toggle_menu()
	expect(not show.talents.has("power"), "later talents wait for later levels")
	expect(hero.can_roll and hero.can_skill and show.talents.stars == 0, "both skills are learned for 7 shards")
	hero.art.scale.x = 1.0
	show.tick(1.0 / 60, 0.0, false, false, false, true)
	for n in 40:
		await get_tree().process_frame
		show.tick(1.0 / 60, 0.0, false, false, false)
	expect(hero.position.x > thorns.position.x + thorns.half_width - 0.1, "a roll takes her through the thorns")

	# the dark smoke gives way only to the light
	var veil: Obstacle = show.walls[1]
	hero.position.x = veil.position.x - 70.0
	for n in 30:
		show.tick(1.0 / 60, 1.0, false, false, false)
	expect(hero.position.x <= veil.position.x - veil.half_width + 0.1, "the smoke blocks the way")
	show.tick(1.0 / 60, 0.0, false, true, false)
	for n in 70:
		await get_tree().process_frame
		show.tick(1.0 / 60, 0.0, false, false, false)
	for n in 50:
		show.tick(1.0 / 60, 1.0, false, false, false)
	expect(veil.gone and hero.position.x > veil.position.x + 40.0, "the light clears the smoke")

	# three swipes destroy the blot, one health point each
	expect(show.blots.size() == 6, "six blots are placed in the level")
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

	# the light needs time to gather again
	hero.position.x = 300.0
	show.tick(1.0 / 60, 0.0, false, false, false)
	expect(show.light_wait > 0.0 and not hero.can_skill and show.hud.light_box.visible and show.hud.light_fill.size.x < Hud.LIGHT_WIDTH, "the light has a cooldown and a yellow bar")
	show.tick(1.0 / 60, 0.0, false, true, false)
	expect(not hero.using_skill, "it cannot be cast again at once")
	for n in 430:
		show.tick(1.0 / 60, 0.0, false, false, false)
	expect(hero.can_skill and show.hud.light_fill.size.x == Hud.LIGHT_WIDTH, "after a while it is ready")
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
	for n in 200:
		show.tick(1.0 / 60, 0.0, false, false, false)
	expect(not blot.alive(), "a burst blot stays gone")
	for id in ["jump", "land", "attack", "roll", "light", "blot_hit", "blot_pop", "star", "learn"]:
		expect(show.sound.played.has(id), "the sound %s is played" % id)
	expect(show.sound.music.stream != null and show.sound.music.playing, "the island music plays")

	show.invulnerable = 0.0
	hero.position.x = 700.0
	show.hurt(760.0)
	expect(show.health == 2 and show.hud.hearts[2].texture == Hud.EMPTY, "a touch costs one heart")
	expect(hero.player.current_animation == "hit" and show.sound.played.has("hurt"), "Lumi flinches")
	var at := hero.position.x
	for n in 40:
		await get_tree().process_frame
		show.tick(1.0 / 60, 0.0, false, false, false)
	expect(hero.position.x < at - 20 and hero.player.current_animation == "idle", "she is knocked back and recovers")
	show.hurt(760.0)
	show.hurt(760.0)
	expect(hero.dead and show.health == 0 and hero.player.current_animation == "death", "with no hearts left she faints")
	at = hero.position.x
	for n in 90:
		await get_tree().process_frame
		show.tick(1.0 / 60, 1.0, n == 0, false, false)
		if n == 75 and DisplayServer.get_name() != "headless":
			await RenderingServer.frame_post_draw
			var lying := get_viewport().get_texture().get_image()
			lying.resize(480, 270, Image.INTERPOLATE_NEAREST)
			lying.save_jpg("user://shot_level.jpg", 0.5)
	expect(hero.dead and hero.position.x <= at and hero.position.y == hero.floor_y, "she cannot move while fainted")
	for n in 100:
		await get_tree().process_frame
		show.tick(1.0 / 60, 0.0, false, false, false)
	expect(not hero.dead and show.health == 3 and hero.position.x == show.get_node("Старт").position.x, "then she wakes up at the start")
	# the second stretch: ledges, vines, the cave and lanterns
	expect(show.length == 6400.0 and show.camera.limit_right == 6400 and show.vines.size() == 3, "the level is long now")
	expect(show.waterfalls.size() == 1 and show.lanterns.size() == 3, "there is a waterfall and lanterns")
	for id in ["ledge", "vine", "end"]:
		show.told[id] = true
	show.skip_talk()
	for n in 90:
		show.tick(1.0 / 60, 0.0, false, false, false)
	for enemy in show.blots:
		enemy.position.x = -500.0
		enemy.home = -500.0

	var high: Islet = show.islets.filter(func(i): return i.position.x == 3660.0)[0]
	hero.position = Vector2(high.position.x - high.half_width - 14.0, show.ground_y)
	hero.art.scale.x = 1.0
	for n in 60:
		await get_tree().process_frame
		show.tick(1.0 / 60, 0.0, n == 0, false, false)
	expect(hero.mode == "hang" and hero.player.current_animation == "hang", "Lumi catches a high edge")
	if DisplayServer.get_name() != "headless":
		show.tick(1.0 / 60, 0.0, false, false, false)
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var hang := get_viewport().get_texture().get_image()
		hang.resize(480, 270, Image.INTERPOLATE_NEAREST)
		hang.save_jpg("user://shot_ledge.jpg", 0.5)
	show.tick(1.0 / 60, 0.0, false, false, false, false, false, -1.0)
	for n in 40:
		await get_tree().process_frame
		show.tick(1.0 / 60, 0.0, false, false, false)
	expect(hero.mode == "" and hero.position.y == high.position.y, "and pulls herself up")

	var vine: Vine = show.vines[0]
	hero.position = Vector2(vine.position.x, show.ground_y)
	hero.fall_speed = 0.0
	for n in 30:
		await get_tree().process_frame
		show.tick(1.0 / 60, 0.0, false, false, false, false, false, -1.0)
	expect(hero.mode == "climb" and hero.position.y < show.ground_y - 30.0 and hero.player.current_animation == "climb", "she climbs a vine")
	if DisplayServer.get_name() != "headless":
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var cave := get_viewport().get_texture().get_image()
		cave.resize(480, 270, Image.INTERPOLATE_NEAREST)
		cave.save_jpg("user://shot_cave.jpg", 0.5)
	for n in 120:
		await get_tree().process_frame
		show.tick(1.0 / 60, 0.0, false, false, false, false, false, -1.0)
	expect(hero.mode == "" and hero.position.y == vine.position.y, "the vine leads onto the platform")
	for n in 30:
		show.tick(1.0 / 60, 0.0, false, false, false, false, false, 1.0)
	expect(hero.mode == "climb" and hero.position.y > vine.position.y, "and back down")
	show.tick(1.0 / 60, 1.0, true, false, false)
	for n in 60:
		show.tick(1.0 / 60, 0.0, false, false, false)
	expect(hero.mode == "" and hero.position.y == show.ground_y, "she can jump off the vine")

	hero.position.x = 4300.0
	show.tick(1.0 / 60, 0.0, false, false, false)
	for i in 3:
		show.invulnerable = 0.0
		show.hurt(4400.0)
	for n in 200:
		await get_tree().process_frame
		show.tick(1.0 / 60, 0.0, false, false, false)
	expect(hero.position.x == 4230.0, "after fainting she wakes at the last lantern")
	print("CHECK done, failures: %d" % failures.size())
	get_tree().quit(1 if failures else 0)
