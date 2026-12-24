# Used by CI: plays every animation of both heroes, drives the showcase with the
# hero's own movement code and saves a screenshot.
extends Node

const ANIMS := ["idle", "run", "jump", "fall", "skill"]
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
	back.size = Vector2(640, 360)
	stage.add_child(back)
	for h in 2:
		var scene: PackedScene = load(["res://characters/lumi/lumi.tscn", "res://characters/nix/nix.tscn"][h])
		for i in ANIMS.size():
			var art: Node2D = scene.instantiate()
			art.position = Vector2(70 + i * 125, 150 + h * 170)
			stage.add_child(art)
			var player: AnimationPlayer = art.get_node("AnimationPlayer")
			expect(player.has_animation(ANIMS[i]), "%s has %s" % [art.name, ANIMS[i]])
			player.play(ANIMS[i])
			player.seek(player.current_animation_length * [0.3, 0.25, 0.9, 0.5, 0.7][i], true)
			player.pause()
			for part in art.find_children("*", "Sprite2D"):
				expect(part.texture != null, "%s/%s has a texture" % [art.name, part.name])
	if DisplayServer.get_name() != "headless":
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("user://shot_heroes.png")
	stage.queue_free()

	var show: Node2D = load("res://levels/showcase.tscn").instantiate()
	add_child(show)
	show.set_physics_process(false)
	for h in 2:
		show.choose(h)
		var hero: Node2D = show.hero
		var x := hero.position.x
		for n in 30:
			hero.step(1.0 / 60, 1.0, false, false)
		expect(hero.position.x > x + 60 and hero.player.current_animation == "run", "hero %d runs" % h)
		var seen := {}
		var top := hero.position.y
		for n in 80:
			hero.step(1.0 / 60, 0.0, n == 0, false)
			seen[hero.player.current_animation] = true
			top = minf(top, hero.position.y)
		expect(seen.has("jump") and seen.has("fall") and top < hero.floor_y - 50 and hero.position.y == hero.floor_y, "hero %d jumps and lands" % h)
		hero.step(1.0 / 60, 0.0, false, true)
		expect(hero.using_skill, "hero %d starts the skill" % h)
		for n in 120:
			await get_tree().process_frame
			hero.step(1.0 / 60, 0.0, false, false)
		expect(not hero.using_skill, "hero %d finishes the skill" % h)
	print("CHECK done, failures: %d" % failures.size())
	get_tree().quit(1 if failures else 0)
