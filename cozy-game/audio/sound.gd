# Plays the game's sounds and music. Each scene has one of these; "M" mutes.
class_name Sound
extends Node

var music := AudioStreamPlayer.new()
var played := {}            # how often each sound was asked for (the check scene reads it)
var cache := {}

func _init() -> void:
	Settings.setup()
	process_mode = Node.PROCESS_MODE_ALWAYS    # plays on in the pause menu
	music.bus = "Music"
	music.volume_db = -9.0
	add_child(music)

func play(id: String, volume_db := 0.0, pitch := 1.0) -> void:
	played[id] = played.get(id, 0) + 1
	if not cache.has(id):
		cache[id] = load("res://audio/%s.wav" % id)
	var one := AudioStreamPlayer.new()
	one.stream = cache[id]
	one.bus = "Sfx"
	one.volume_db = volume_db
	one.pitch_scale = pitch
	one.finished.connect(one.queue_free)
	add_child(one)
	if is_inside_tree():
		one.play()

# Starts a looping tune, fading in.
func tune(id: String) -> void:
	var stream: AudioStreamOggVorbis = load("res://audio/%s.ogg" % id)
	stream.loop = true
	music.stream = stream
	music.volume_db = -30.0
	music.play()
	create_tween().tween_property(music, "volume_db", -9.0, 1.5)

func fade_music(seconds: float) -> void:
	create_tween().tween_property(music, "volume_db", -50.0, seconds)

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_M:
		AudioServer.set_bus_mute(0, not AudioServer.is_bus_mute(0))
