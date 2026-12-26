# Used by CI: plays every animation of the hero, drives the first level with the
# hero's own movement code and saves a screenshot.
extends Node

const ANIMS := ["idle", "run", "attack", "jump", "fall", "skill", "roll"]
var failures: Array = []

func expect(ok: bool, what: String) -> void:
	print("CHECK %s %s" % ["ok" if ok else "FAIL", what])
	if not ok:
		failures.append(what)
		print("::error title=check::FAIL %s" % what)   # surfaces in the CI annotations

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
	var show: Node2D = load("res://tools/check_level_fixture.tscn").instantiate()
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
	for id in ["blot", "колючки", "дым", "ledge", "end"]:
		show.told[id] = true
	var run := func(frames: int, axis := 0.0, jump := false, roll := false, climb := 0.0) -> void:
		for n in frames:
			await get_tree().process_frame
			show.tick(1.0 / 60, axis, jump and n == 0, false, false, roll and n == 0, false, climb)
	var shot := func(id: String) -> void:
		if DisplayServer.get_name() != "headless":
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var picture := get_viewport().get_texture().get_image()
			picture.resize(480, 270, Image.INTERPOLATE_NEAREST)
			picture.save_jpg("user://shot_%s.jpg" % id, 0.3)
	var put := func(x: float, y := 450.0) -> void:
		hero.revive()
		show.sink_time = 0.0
		show.sink_speed = 0.0
		hero.z_index = 1
		hero.modulate = Color.WHITE
		hero.position = Vector2(x, y)
		hero.floor_y = y
		show.camera.position = Vector2(clampf(x, 480.0, show.length - 480.0), clampf(y - 180.0, 270.0, 1100.0))
		show.knock = 0.0

	expect(show.length == 10016.0 and show.blots.size() == 8 and show.stars.size() == 29, "the level is built")
	expect(show.vines.is_empty() and show.walls.size() == 2 and show.waterfalls.size() == 1, "no vines on level 1")
	var layer: TileMapLayer = show.get_node("Уровень/Земля")
	expect(show.length == 10016.0 and show.map.columns.size() >= 290 and show.map.water_cells() > 100, "the painted tiles are read")
	expect(layer.get_cell_tile_data(Vector2i(10, 14)) != null and layer.get_cell_tile_data(Vector2i(10, 14)).terrain == 0, "ground tiles belong to the terrain")
	# autotiling: paint a block in the empty sky and see that Godot picks the right pieces
	var trial := TileMapLayer.new()
	trial.tile_set = layer.tile_set
	add_child(trial)
	var painted: Array[Vector2i] = []
	for cx in 4:
		for cy in 4:
			painted.append(Vector2i(cx, cy))
	trial.set_cells_terrain_connect(painted, 0, 0)
	var corner := trial.get_cell_tile_data(Vector2i(0, 0))
	var middle := trial.get_cell_tile_data(Vector2i(1, 1))
	var side := func(data: TileData, bit: int) -> bool: return data.get_terrain_peering_bit(bit) == 0
	expect(not side.call(corner, TileSet.CELL_NEIGHBOR_TOP_SIDE) and not side.call(corner, TileSet.CELL_NEIGHBOR_LEFT_SIDE) \
			and side.call(corner, TileSet.CELL_NEIGHBOR_RIGHT_SIDE), "autotiling picks a corner")
	expect(side.call(middle, TileSet.CELL_NEIGHBOR_TOP_SIDE) and side.call(middle, TileSet.CELL_NEIGHBOR_BOTTOM_RIGHT_CORNER), "and a middle")
	trial.queue_free()
	# the cave backdrop layer never becomes solid, whatever is painted on it
	var backdrop := TileMapLayer.new()
	backdrop.name = "Фон"
	backdrop.tile_set = layer.tile_set
	add_child(backdrop)
	backdrop.set_cell(Vector2i(3, 3), 0, Vector2i(0, 0))   # a solid ground tile
	var backdrop_map := LevelMap.new()
	backdrop_map.add(backdrop)
	expect(backdrop_map.columns.is_empty() and backdrop_map.floor_at(112.0, 128.0) == LevelMap.NOTHING, \
		"tiles on the Фон layer stay walk-through, never an invisible wall")
	backdrop.queue_free()
	var ground_only := TileMapLayer.new()
	ground_only.tile_set = layer.tile_set
	add_child(ground_only)
	ground_only.set_cell(Vector2i(3, 3), 0, Vector2i(0, 0))
	var ground_map := LevelMap.new()
	ground_map.add(ground_only)
	expect(ground_map.floor_at(112.0, 96.0) == 96.0, "the same tile on a ground layer is solid")
	ground_only.queue_free()
	# the other two brushes, and plain pictures that need no shader
	var pool: TileMapLayer = show.get_node("Уровень/Вода")
	var source: TileSetAtlasSource = layer.tile_set.get_source(1)
	expect(source.get_tile_animation_frames_count(Vector2i(0, 0)) == 8 and pool.get_used_cells().size() > 100, "the water is animated")
	expect(layer.material == null and layer.tile_set.get_terrain_sets_count() == 5, "no shader, five brushes")
	var temple_source: TileSetAtlasSource = layer.tile_set.get_source(3)
	expect(temple_source != null and temple_source.get_tiles_count() >= 47, "the temple sandstone set is complete")
	var cave_source: TileSetAtlasSource = layer.tile_set.get_source(4)
	expect(cave_source != null and cave_source.get_tiles_count() >= 47, "the solid cave set is complete")
	var bg_source: TileSetAtlasSource = layer.tile_set.get_source(5)
	expect(bg_source != null and bg_source.get_tiles_count() == 9, "background walls are their own source")
	var ground_source: TileSetAtlasSource = layer.tile_set.get_source(0)
	expect(ground_source.has_tile(Vector2i(4, 8)) and ground_source.has_tile(Vector2i(7, 9)), "second variants fill the old holes")
	var slope_source: TileSetAtlasSource = layer.tile_set.get_source(2)
	var shallow := false
	var slippery := 0
	for tile_index in slope_source.get_tiles_count():
		var data := slope_source.get_tile_data(slope_source.get_tile_id(tile_index), 0)
		if data != null and data.get_custom_data("left") == 0.0 and data.get_custom_data("right") == 8.0:
			shallow = true
		if data != null and data.get_custom_data("slide"):
			slippery += 1
	expect(slope_source.get_tiles_count() >= 34 and shallow and slippery >= 16, "quarter, ice, rock and summer slopes are painted")
	# no invisible solids in the set: every solid slope tile has a visible picture
	var slope_image := slope_source.texture.get_image()
	var invisible_solids := 0
	for tile_index in slope_source.get_tiles_count():
		var region: Rect2i = slope_source.get_tile_texture_region(slope_source.get_tile_id(tile_index))
		var seen := false
		for py in range(region.position.y, region.position.y + region.size.y):
			for px in range(region.position.x, region.position.x + region.size.x):
				if slope_image.get_pixel(px, py).a > 0.05:
					seen = true
					break
			if seen:
				break
		if not seen:
			invisible_solids += 1
	expect(invisible_solids == 0, "no invisible solid slope tiles to paint by accident")
	expect(show.owl_points.size() >= 6, "the owl points are in the scene")
	var custom := OwlPoint.new()
	custom.lesson_id = "custom_test"
	custom.lines = "Первая строка.\nВторая строка."
	custom.position = hero.position + Vector2(40, 0)
	custom.trigger_radius = 100.0
	show.owl_points.append(custom)
	var lesson: Dictionary = show._lesson()
	var words: Array = lesson.get("lines", [])
	expect(lesson.get("id") == "custom_test" and lesson.get("at") == custom.position \
		and words.size() == 2 and str(words[0]) == "Первая строка." and str(words[1]) == "Вторая строка.", "a moved owl point speaks exactly what is written, nothing added")
	show.owl_points.erase(custom)
	custom.free()
	# the slimes on their own for twenty seconds: none leaves the ground or gets stuck
	var moved := {}
	for n in 1200:
		for enemy in show.blots:
			var was: float = enemy.position.x
			enemy.step(1.0 / 60, show.map, Vector2.INF)
			if absf(enemy.position.x - was) > 0.1:
				moved[enemy] = moved.get(enemy, 0) + 1
	var sound_places: bool = show.blots.all(func(e): return absf(e.position.y - show.map.floor_at(e.position.x, e.position.y)) < 2.0 and not show.map.is_water(e.position))
	expect(sound_places, "slimes stay on dry ground")
	expect(show.blots.all(func(e): return moved.get(e, 0) > 600), "and keep walking")
	for enemy in show.blots:
		enemy.speed = 0.0
		enemy.position = enemy.home
	show.invulnerable = 9999.0

	var x := hero.position.x
	await run.call(30, 1.0)
	expect(hero.position.x > x + 90 and hero.player.current_animation == "run", "Lumi runs")
	await run.call(60, 0.0, true)
	expect(hero.position.y == 450.0, "she jumps and lands")
	# a second press while she is in the air
	var ground_y := hero.position.y
	show.tick(1.0 / 60, 0.0, true, false, false)
	var first_top := ground_y
	for n in 18:
		show.tick(1.0 / 60, 0.0, false, false, false)
		first_top = minf(first_top, hero.position.y)
	show.tick(1.0 / 60, 0.0, true, false, false)
	var denied_top := first_top
	for n in 18:
		show.tick(1.0 / 60, 0.0, false, false, false)
		denied_top = minf(denied_top, hero.position.y)
	expect(denied_top >= first_top - 6.0 and not hero.can_double, "the second jump waits in the talent tree")
	show.talents.stars = 9
	show.toggle_menu()
	show.menu.buttons.double.pressed.emit()
	show.toggle_menu()
	expect(hero.can_double, "the tree teaches the second jump")
	for n in 90:
		show.tick(1.0 / 60, 0.0, false, false, false)
	expect(hero.position.y == ground_y, "and comes down again")
	show.tick(1.0 / 60, 0.0, true, false, false)
	var again_top := ground_y
	for n in 18:
		show.tick(1.0 / 60, 0.0, false, false, false)
		again_top = minf(again_top, hero.position.y)
	show.tick(1.0 / 60, 0.0, true, false, false)
	var second_top := again_top
	for n in 18:
		show.tick(1.0 / 60, 0.0, false, false, false)
		second_top = minf(second_top, hero.position.y)
	expect(second_top < again_top - 40.0, "she jumps once more in the air")
	for n in 90:
		show.tick(1.0 / 60, 0.0, false, false, false)

	# a hill: up its side and down again, feet on the ground all the way
	put.call(880.0)
	await run.call(40, 1.0)
	expect(hero.position.x > 992.0 and hero.position.y == 418.0, "she walks up a hill")
	await run.call(70, 1.0)
	expect(hero.position.x > 1300.0 and hero.position.y > 430.0, "and down again")

	# a step is a wall until she jumps
	put.call(3900.0)
	await run.call(30, 1.0)
	expect(hero.position.x < 3936.0 and hero.position.y == 450.0, "a step stops her")
	await run.call(50, 1.0, true)
	expect(hero.position.x > 3960.0 and hero.position.y == 386.0, "she jumps up the step")

	put.call(2300.0)
	show.tick(1.0 / 60, 0.0, false, false, false)
	await shot.call("water")
	# swipes and the blot
	var blot: Blot = show.blots[0]
	for swipe in 3:
		put.call(blot.position.x - 60.0)
		hero.art.scale.x = 1.0
		blot.knock = 0.0
		show.tick(1.0 / 60, 0.0, false, false, true)
		await run.call(40)
	expect(not blot.alive(), "three swipes burst a blot")

	# thorns, then the talent tree, then through
	var thorns: Obstacle = show.walls[0]
	put.call(thorns.position.x - 150.0)
	await run.call(60, 1.0)
	expect(hero.position.x <= thorns.position.x - thorns.half_width + 0.1, "thorns block the way")
	show.talents.stars = 7
	show.toggle_menu()
	show.menu.buttons.roll.pressed.emit()
	show.menu.buttons.light.pressed.emit()
	show.menu.buttons.power.pressed.emit()
	show.toggle_menu()
	expect(hero.can_roll and hero.can_skill and not show.talents.has("power"), "roll and light are learned, the rest waits")
	hero.art.scale.x = 1.0
	await run.call(2, 0.0, false, true)
	await run.call(40)
	expect(hero.position.x > thorns.position.x + thorns.half_width - 0.1, "a roll takes her through the thorns")

	# the low burrow: walking stops, one roll carries her all the way through
	put.call(3330.0)
	await run.call(30, 1.0)
	expect(hero.position.x < 3392.0, "the burrow is too low to walk into")
	await run.call(2, 1.0, false, true)
	await run.call(90)
	expect(hero.position.x > 3744.0 and not hero.rolling, "she rolls through the whole burrow")

	# the slide into the tunnel
	put.call(4440.0, 322.0)
	var seen := {}
	for n in 150:
		await get_tree().process_frame
		show.tick(1.0 / 60, 1.0 if n < 20 else 0.0, false, false, false)
		seen[hero.mode] = true
		if n == 40:
			await shot.call("slide")
	expect(seen.has("slide") and hero.position.y == 642.0 and hero.position.x > 5200.0, "she slides down into the tunnel")
	expect(show.camera.position.y > 420.0, "the camera follows her down")
	await run.call(20, 1.0)
	await shot.call("tunnel")
	put.call(5450.0, 642.0)
	await run.call(10, 0.0, true)
	expect(hero.position.y >= 482.0 + Hero.STAND - 0.1, "her head meets the roof")
	await run.call(50)
	expect(hero.position.y == 642.0, "and she lands again")
	put.call(6200.0, 642.0)
	for step in 3:
		await run.call(45, 1.0, true)
	expect(hero.position.y == 450.0 and hero.position.x > 6550.0, "three jumps lead out of the tunnel")

	# the high ledge by the waterfall
	var high: Islet = show.islets.filter(func(i): return i.position.x == 6850.0)[0]
	put.call(high.position.x - high.half_width - 14.0)
	hero.art.scale.x = 1.0
	await run.call(60, 0.0, true)
	expect(hero.mode == "hang", "she catches the high edge")
	await shot.call("ledge")
	await run.call(2, 0.0, false, false, -1.0)
	await run.call(40)
	expect(hero.mode == "" and hero.position.y == high.position.y, "and pulls herself up")

	# a pit costs a heart and gives the ground back
	put.call(7440.0)
	await run.call(45, 1.0)
	await run.call(110, 0.0)
	expect(show.sound.played.get("splash", 0) >= 1, "falling into water splashes first")
	expect(show.health == 2 and hero.position.x < 7500.0 and hero.position.y == 450.0 and show.sink_time == 0.0, "a fall into water returns her to the bank")
	put.call(7460.0)
	await run.call(38, 1.0, true)
	expect(hero.position.x > 7560.0, "the plank helps to cross")

	# the smoke gives way only to the light
	var smoke: Obstacle = show.walls[1]
	put.call(smoke.position.x - 90.0)
	await run.call(40, 1.0)
	expect(hero.position.x <= smoke.position.x - smoke.half_width + 0.1, "the smoke blocks the way")
	show.tick(1.0 / 60, 0.0, false, true, false)
	await run.call(70)
	await run.call(50, 1.0)
	expect(smoke.gone and hero.position.x > smoke.position.x + 40.0, "the light clears the smoke")
	expect(show.light_wait > 0.0 and not hero.can_skill, "and then needs time")
	await run.call(380)
	expect(hero.can_skill, "until it is ready again")

	# hearts, fainting and the invisible checkpoints
	show.health = 3
	show.invulnerable = 0.0
	put.call(8780.0)
	await run.call(2)
	for i in 3:
		show.invulnerable = 0.0
		show.hurt(8900.0)
	expect(hero.dead, "with no hearts left she faints")
	await run.call(200)
	expect(not hero.dead and show.health == 3 and hero.position.x == 8736.0, "and wakes at the last checkpoint")
	await shot.call("level")
	# the pause menu and the three save slots
	SaveGame.folder = "user://check_"
	for slot in [1, 2, 3]:
		DirAccess.remove_absolute(SaveGame.path(slot))
	show.pause.open()
	expect(get_tree().paused and show.pause.visible and show.pause.buttons.size() == 4, "the pause menu stops the game")
	await shot.call("pause")
	show.pause.show_page("load")
	expect(show.pause.buttons[0].disabled, "empty slots cannot be loaded")
	show.talents.stars = 6
	show.health = 2
	show.pause.show_page("save")
	show.pause.buttons[1].pressed.emit()
	var kept: Dictionary = SaveGame.read(2)
	expect(int(kept.get("stars", 0)) == 6 and int(kept.health) == 2 and int(kept.level) == 1 and "light" in kept.talents \
			and kept.beaten.size() >= 1 and kept.cleared.size() >= 1, "slot 2 keeps level, health and items")
	await shot.call("slots")
	show.pause.show_page("options")
	Settings.music = 0.5
	Settings.apply()
	expect(absf(AudioServer.get_bus_volume_db(AudioServer.get_bus_index("Music")) - linear_to_db(0.5)) < 0.01 \
			and show.sound.music.bus == &"Music", "music volume works")
	Settings.music = 1.0
	Settings.apply()
	expect(Screen.mode == 0 and int(ProjectSettings.get_setting("display/window/size/window_width_override")) == 1280 \
		and str(ProjectSettings.get_setting("display/window/stretch/scale_mode")) == "fractional", "the old window is back, without the integer frame")
	show.pause.back()
	show.pause.back()
	expect(not get_tree().paused and not show.pause.visible, "and it closes")
	var again: Node2D = load("res://tools/check_level_fixture.tscn").instantiate()
	Engine.set_meta("load", kept)
	show.hide()
	add_child(again)
	again.set_physics_process(false)
	expect(again.health == 2 and again.talents.stars == 6 and again.talents.has("light") and again.hero.can_roll, "a loaded game has her things")
	expect(again.stars.filter(func(s): return s.taken).size() == kept.taken.size() \
			and again.blots.filter(func(b): return not b.alive()).size() == kept.beaten.size() \
			and again.walls.filter(func(w): return w.gone).size() == kept.cleared.size(), "and nothing comes back")
	expect(again.hero.position == again.get_node("Старт").position, "from the start of the level")
	again.queue_free()

	# whatever is moved in the editor is there in the game
	var moved_scene: Node2D = load("res://tools/check_level_fixture.tscn").instantiate()
	moved_scene.get_node("Острова/ОстровЛевый").position = Vector2(1234, 222)
	moved_scene.get_node("Уровень/Уступы").position = Vector2(0, -32)
	var first_islet: Vector2 = moved_scene.get_node("Уровень/Уступы").get_child(0).position
	moved_scene.get_node("Старт").position = Vector2(600, 450)
	add_child(moved_scene)
	moved_scene.set_physics_process(false)
	moved_scene.camera.position = Vector2(1234, 270)
	moved_scene.camera.force_update_scroll()
	for n in 3:
		await get_tree().process_frame
	expect(moved_scene.get_node("Острова/ОстровЛевый").global_position == Vector2(1234, 222), "a far island is where it is put when the camera gets there")
	moved_scene.camera.position.x += 500.0
	await get_tree().process_frame
	await get_tree().process_frame
	expect(absf(moved_scene.get_node("Острова/ОстровЛевый").global_position.x - 1234.0 - 350.0) < 0.1, "and it lags behind like a far thing")
	expect(not (moved_scene.get_node("Горы") is Parallax2D), "mountains are a plain editable group")
	expect(absf(moved_scene.get_node("Горы/Картинка2").position.x - moved_scene.get_node("Горы/Картинка").position.x - 1920.0) < 0.1, "the mountain strip keeps its spacing")
	var stump_node: Node2D = moved_scene.get_node("Уровень/Уступы/stump_4")
	expect(not stump_node.z_as_relative and stump_node.z_index == 1, "the stump layer can be changed in the Inspector")
	moved_scene.camera.position = Vector2(480, 270)
	await get_tree().process_frame
	await get_tree().process_frame
	expect(moved_scene.get_node("Древо/ДревоЭха").global_position == Vector2(735, 548), "the great tree starts where it stands in the editor")
	expect(moved_scene.islets[0].global_position == first_islet + Vector2(0, -32) and moved_scene.islets[0].position == moved_scene.islets[0].global_position, "a moved group keeps its physics")
	expect(moved_scene.hero.position == Vector2(600, 450), "she starts where the start marker is")
	moved_scene.queue_free()

	# the new things, built by hand on the clean scene: the bridge is walkable, the
	# mushroom launches her, the horizontal vine carries her and the spikes really hurt
	var gear: Node2D = load("res://levels/level1/level1.tscn").instantiate()
	gear.length = 25280.0          # the hand-built tests play far to the right of the clean start
	var ledges: Node = gear.get_node("Уровень/Уступы")
	var bridge := Sprite2D.new()
	bridge.name = "МостТест"
	bridge.set_script(load("res://levels/level1/world/wood_bridge.gd"))
	bridge.texture = load("res://levels/level1/world/wood_bridge.png")
	bridge.centered = false
	bridge.offset = Vector2(-320, -3)
	bridge.scale = Vector2(1, 1)
	bridge.position = Vector2(11792, 450)
	bridge.set("half_width", 272.0)
	bridge.set("grab", false)
	ledges.add_child(bridge)
	var pad := Sprite2D.new()
	pad.name = "ГрибТест"
	pad.set_script(load("res://levels/level1/world/mushroom_trampoline.gd"))
	pad.texture = load("res://levels/level1/world/mushroom_trampoline.png")
	pad.centered = false
	pad.offset = Vector2(-58, -10)
	pad.position = Vector2(10992, 364)
	pad.set("half_width", 50.0)
	ledges.add_child(pad)
	var hvine := Sprite2D.new()
	hvine.name = "ЛианаТест"
	hvine.set_script(load("res://levels/level1/world/horizontal_vine.gd"))
	hvine.texture = load("res://levels/level1/world/horizontal_vine.png")
	hvine.centered = false
	hvine.offset = Vector2(-256, -14)
	hvine.scale = Vector2(0.44, 0.44)
	hvine.position = Vector2(13840, 446)
	hvine.set("half_width", 100.0)
	hvine.set("grab", false)
	ledges.add_child(hvine)
	var shaft := Sprite2D.new()
	shaft.name = "ЛианаВертикальТест"
	shaft.set_script(load("res://levels/level1/world/vine.gd"))
	shaft.texture = load("res://levels/level1/world/vine.png")
	shaft.centered = false
	shaft.offset = Vector2(-20, 0)
	shaft.position = Vector2(12368, 194)
	shaft.set("length", 256.0)
	ledges.add_child(shaft)
	var spike_pad := Sprite2D.new()
	spike_pad.name = "ШипыТест"
	spike_pad.set_script(load("res://levels/level1/world/wood_spikes.gd"))
	spike_pad.texture = load("res://levels/level1/world/wood_spikes.png")
	spike_pad.centered = false
	spike_pad.offset = Vector2(-88, -46)
	spike_pad.position = Vector2(13008, 450)
	spike_pad.set("half_width", 78.0)
	gear.get_node("Уровень/Преграды").add_child(spike_pad)
	var beam := Sprite2D.new()
	beam.name = "БалкаТест"
	beam.set_script(load("res://levels/level1/world/wood_beam.gd"))
	beam.texture = load("res://levels/level1/world/wood_beam.png")
	beam.centered = false
	beam.offset = Vector2(-120, -5)
	beam.position = Vector2(14500, 380)
	beam.set("half_width", 112.0)
	beam.set("grab", true)
	gear.get_node("Декорации").add_child(beam)   # even in the decor group she must stand on it
	var platform := Sprite2D.new()
	platform.name = "ПлатформаТест"
	platform.set_script(load("res://levels/level1/training/platform.gd"))
	platform.texture = load("res://levels/level1/training/platform.png")
	platform.centered = false
	platform.offset = Vector2(-68, 0)
	platform.position = Vector2(15200, 360)
	platform.set("half_width", 62.0)
	platform.set("grab", true)
	gear.get_node("Острова").add_child(platform)   # even in a background group she must stand on it
	var stump := Sprite2D.new()
	stump.name = "ПеньТест"
	stump.set_script(load("res://levels/level1/training/platform.gd"))
	stump.texture = load("res://levels/level1/world/stump.png")
	stump.centered = false
	stump.offset = Vector2(-56, 0)
	stump.position = Vector2(15800, 420)
	stump.set("half_width", 34.0)
	gear.add_child(stump)   # even directly under the root
	var plain_beam := Sprite2D.new()
	plain_beam.name = "БалкаБезСкрипта"
	plain_beam.texture = load("res://levels/level1/world/wood_beam.png")
	plain_beam.centered = false
	plain_beam.offset = Vector2(-120, -5)
	plain_beam.position = Vector2(16500, 360)
	gear.add_child(plain_beam)   # a beam picture with no script at all
	var body := StaticBody2D.new()
	body.name = "ТелоТест"
	body.position = Vector2(17200, 400)
	var shape_node := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(200, 20)
	shape_node.shape = rect
	shape_node.position = Vector2(0, 10)
	body.add_child(shape_node)
	gear.add_child(body)   # a bare physics platform, no picture at all
	var steps_body := StaticBody2D.new()
	steps_body.name = "СтупениТест"
	steps_body.position = Vector2(17500, 450)
	for spec in [[-75.0, 30.0], [-15.0, 18.0], [45.0, 6.0]]:
		var sh := CollisionShape2D.new()
		var r := RectangleShape2D.new()
		r.size = Vector2(60, 12)
		sh.shape = r
		sh.position = Vector2(spec[0], spec[1])
		steps_body.add_child(sh)
	gear.add_child(steps_body)   # stepped body: she walks up its CollisionShapes
	var far_owl := Marker2D.new()
	far_owl.name = "СовунТест"
	far_owl.set_script(load("res://levels/level1/owl_point.gd"))
	far_owl.position = Vector2(-5000, 450)
	far_owl.set("lesson_id", "gear_test")
	gear.get_node("Уровень/ТочкиСовуна").add_child(far_owl)
	add_child(gear)
	gear.set_physics_process(false)
	expect(gear.bouncers.size() == 1 and gear.spikes.size() == 1 and gear.vines.size() == 1 \
		and gear.islets.size() >= 125, "the new things are collected by the level (the sprite road surfaces included)")
	var gear_hero: Node2D = gear.hero
	gear_hero.position = Vector2(bridge.position.x - 120.0, bridge.position.y)
	gear_hero.fall_speed = 0.0
	gear_hero.mode = ""
	gear.tick(1.0 / 60, 1.0, false, false, false)
	expect(gear_hero.position.x > bridge.position.x - 120.0 and gear_hero.position.y == bridge.position.y, "the wooden bridge carries her")
	gear_hero.position = Vector2(pad.position.x, pad.position.y + 30.0)
	gear_hero.fall_speed = 200.0
	gear_hero.mode = ""
	gear.tick(1.0 / 60, 0.0, false, false, false)
	expect(gear_hero.fall_speed < 0.0, "the mushroom trampoline launches her")
	for n in 30:
		gear.tick(1.0 / 60, 0.0, false, false, false)
	expect(gear_hero.position.y < pad.position.y - 200.0, "and high enough for the terraces")
	gear_hero.position = Vector2(hvine.position.x, hvine.position.y)
	gear_hero.fall_speed = 0.0
	gear_hero.mode = ""
	for n in 12:
		gear.tick(1.0 / 60, 1.0, false, false, false)
	expect(gear_hero.position.y == hvine.position.y and gear_hero.position.x > hvine.position.x, "the horizontal vine carries her")
	# the stepped bridge carries her up from the lowest tread to the flat top
	gear_hero.position = Vector2(bridge.position.x - 260.0, bridge.position.y + 87.0)
	gear_hero.fall_speed = 0.0
	gear_hero.mode = ""
	gear_hero.hurt_time = 0.0
	gear.knock = 0.0
	for n in 60:
		gear.tick(1.0 / 60, 1.0, false, false, false)
	expect(gear_hero.position.y == bridge.position.y and gear_hero.position.x > bridge.position.x - 190.0, "the bridge steps carry her up")
	# the beam: she lands on it, catches its edge and pulls herself up
	gear_hero.position = Vector2(beam.position.x, beam.position.y - 80.0)
	gear_hero.fall_speed = 300.0
	gear_hero.mode = ""
	gear_hero.grab_wait = 0.0
	for n in 20:
		gear.tick(1.0 / 60, 0.0, false, false, false)
	expect(gear_hero.position.y == beam.position.y, "the beam holds her")
	gear_hero.position = Vector2(beam.position.x - beam.get("half_width") - 14.0, beam.position.y + 90.0)
	gear_hero.fall_speed = 50.0
	gear_hero.mode = ""
	gear_hero.grab_wait = 0.0
	gear.tick(1.0 / 60, 1.0, false, false, false)
	expect(gear_hero.mode == "hang", "she catches the beam edge")
	gear.tick(1.0 / 60, 0.0, false, false, false, false, false, -1.0)
	for n in 35:
		gear.tick(1.0 / 60, 0.0, false, false, false)
	expect(gear_hero.mode == "" and gear_hero.position.y == beam.position.y, "and climbs onto the beam")
	# platform and stump hold her too, wherever they were dropped
	gear_hero.position = Vector2(platform.position.x, platform.position.y - 70.0)
	gear_hero.fall_speed = 300.0
	gear_hero.mode = ""
	gear_hero.hurt_time = 0.0
	gear.knock = 0.0
	for n in 20:
		gear.tick(1.0 / 60, 0.0, false, false, false)
	expect(gear_hero.position.y == platform.position.y, "the platform holds her")
	gear_hero.position = Vector2(stump.position.x, stump.position.y)
	gear_hero.fall_speed = 0.0
	gear_hero.mode = ""
	gear.tick(1.0 / 60, 1.0, false, false, false)
	expect(gear_hero.position.y == stump.position.y, "the stump holds her")
	# a beam picture without its script, and a bare StaticBody platform, hold her too
	gear_hero.position = Vector2(plain_beam.position.x, plain_beam.position.y - 70.0)
	gear_hero.fall_speed = 300.0
	gear_hero.mode = ""
	for n in 20:
		gear.tick(1.0 / 60, 0.0, false, false, false)
	expect(gear_hero.position.y == plain_beam.position.y, "a beam picture without the script still holds her")
	gear_hero.position = Vector2(body.position.x, 320.0)
	gear_hero.fall_speed = 300.0
	gear_hero.mode = ""
	for n in 20:
		gear.tick(1.0 / 60, 0.0, false, false, false)
	expect(gear_hero.position.y == 400.0, "a StaticBody platform holds her")
	# and she walks up a staircase made of nothing but CollisionShapes
	gear_hero.position = Vector2(17420.0, 474.0)
	gear_hero.fall_speed = 0.0
	gear_hero.mode = ""
	for n in 30:
		gear.tick(1.0 / 60, 1.0, false, false, false)
	expect(gear_hero.position.y == 450.0 and gear_hero.position.x > 17500.0, "she walks up body steps")
	var health_before: int = gear.health
	gear_hero.position = Vector2(spike_pad.position.x, spike_pad.position.y - 10.0)
	gear_hero.fall_speed = 0.0
	gear_hero.mode = ""
	gear.tick(1.0 / 60, 0.0, false, false, false)
	expect(gear.health < health_before, "the wooden spikes hurt")
	# a placed blot prefab hurts on touch (its body shape, not its centre)
	var blot_prefab := (load("res://levels/level1/prefabs/blot.tscn") as PackedScene).instantiate() as Blot
	gear_hero.position = Vector2(shaft.position.x, 400.0)
	gear_hero.fall_speed = 0.0
	blot_prefab.position = gear_hero.position
	gear.add_child(blot_prefab)
	gear.blots.append(blot_prefab)
	gear_hero.mode = ""
	gear_hero.rolling = false
	gear_hero.dead = false
	gear.invulnerable = 0.0
	gear.knock = 0.0
	var health_before_blot: int = gear.health
	gear.tick(1.0 / 60, 0.0, false, false, false)
	expect(gear.health < health_before_blot, "a blot touch costs a heart")
	gear_hero.position = Vector2(shaft.position.x, 400.0)
	gear_hero.fall_speed = 0.0
	gear_hero.mode = ""
	gear_hero.grab_wait = 0.0
	gear_hero.hurt_time = 0.0
	gear.knock = 0.0
	gear.tick(1.0 / 60, 0.0, false, false, false, false, false, -1.0)
	expect(gear_hero.mode == "climb", "a vertical vine lifts her to the canopy")
	gear.queue_free()
	# the working scene itself: the painted sprite road, graphics assigned
	var clean: Node2D = load("res://levels/level1/level1.tscn").instantiate()
	add_child(clean)
	clean.set_physics_process(false)
	var clean_ground: TileMapLayer = clean.get_node("Уровень/Земля")
	var clean_water: TileMapLayer = clean.get_node("Уровень/Вода")
	expect(clean_ground.tile_set == null and clean_ground.get_used_cells().is_empty() \
			and clean_water.get_used_cells().size() == 24 \
			and clean.get_node("Уровень/Фон").tile_set == null \
		and clean.stars.is_empty() and clean.blots.is_empty() and clean.islets.size() > 50 \
		and clean.owl_points.size() == 1, "the working scene holds the sprite road (tiles only in the pond) and one template owl point")
	for sample in [[262.0, 450.0], [3400.0, 330.0], [7000.0, 450.0], [7600.0, 330.0]]:
		var road_top := 4000.0
		for isl in clean.islets:
			if absf(sample[0] - isl.position.x) <= isl.half_width:
				road_top = minf(road_top, isl.position.y)
		expect(road_top == sample[1], "the sprite road surface is walkable at x=%s" % sample[0])
	var road_map := LevelMap.new()
	road_map.add(clean_water)
	expect(road_map.is_water(Vector2(5200.0, 530.0)), "the road dips through a pond")
	var sky: Sprite2D = clean.get_node("Небо/Картинка")
	expect(sky.texture != null and clean.get_node_or_null("Палитра") == null \
			and not clean.find_children("*", "StaticBody2D", true, false).is_empty(), \
			"and its graphics are assigned: parallax pictures and the physical sprite road, no palette")
	# ready-made prefabs, one per asset: each must load as a usable instance
	var prefab_names := ["mushroom_trampoline", "vine_vertical", "vine_horizontal", "spikes_wood", \
		"spikes_stone", "spikes_crystal", "bridge", "beam", "platform", "stump", "star_shard", \
		"checkpoint", "brambles", "smoke", "blot", "torch", "butterfly_orange", "butterfly_blue", \
		"waterfall", "grass", "grass_tall", "flowers", "tree", "bush", "ruin", "mushrooms", "boulder", "log", "road_flat_a", "road_flat_b", "road_flat_c", \
		"road_slope_down", "road_slope_up", "road_cap_l", "road_cap_r"]
	var prefabs_ok := true
	for prefab_name in prefab_names:
		var packed: PackedScene = load("res://levels/level1/prefabs/" + prefab_name + ".tscn")
		if packed == null:
			prefabs_ok = false
			continue
		var instance: Node = packed.instantiate()
		prefabs_ok = prefabs_ok and instance != null
		instance.free()
	expect(prefabs_ok, "every asset has a ready prefab that loads")
	var shroom_root: Node = (load("res://levels/level1/prefabs/mushroom_trampoline.tscn") as PackedScene).instantiate()
	var shroom := shroom_root.get_node_or_null("Картинка") as MushroomTrampoline
	expect(shroom != null and shroom.half_width == 46.0 \
			and shroom.find_children("*", "CollisionShape2D", true, false).size() == 1, \
			"the mushroom prefab is a root with its scripted picture and cap shape")
	shroom_root.free()
	var blot_enemy := (load("res://levels/level1/prefabs/blot.tscn") as PackedScene).instantiate() as Blot
	expect(blot_enemy != null and blot_enemy.get_node_or_null("Картинка") is Sprite2D \
			and blot_enemy.find_children("*", "CollisionShape2D", true, false).size() == 1 \
			and blot_enemy.body_rect().size == Vector2(48, 44), \
			"the blot prefab is script root + picture + damage shape")
	blot_enemy.free()
	var torch := (load("res://levels/level1/prefabs/torch.tscn") as PackedScene).instantiate() as AnimatedSprite2D
	expect(torch != null and torch.sprite_frames != null and torch.autoplay == "default", "the torch prefab animates on its own")
	torch.free()
	var beam_prefab: Node = (load("res://levels/level1/prefabs/beam.tscn") as PackedScene).instantiate()
	expect(beam_prefab is StaticBody2D and beam_prefab.get_script() == null \
			and beam_prefab.find_children("*", "CollisionShape2D", true, false).size() == 1 \
			and beam_prefab.find_children("*", "Sprite2D", true, false).size() == 1, \
			"platform prefabs are StaticBody2D + CollisionShape2D + Sprite2D, no Islet script")
	beam_prefab.free()
	var bridge_prefab: Node = (load("res://levels/level1/prefabs/bridge.tscn") as PackedScene).instantiate()
	expect(bridge_prefab is StaticBody2D \
			and bridge_prefab.find_children("*", "CollisionShape2D", true, false).size() == 7, \
			"the bridge prefab carries its flat top and six step shapes")
	bridge_prefab.free()
	clean.queue_free()
	print("CHECK done, failures: %d" % failures.size())
	get_tree().quit(1 if failures else 0)
