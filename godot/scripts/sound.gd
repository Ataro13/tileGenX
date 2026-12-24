# Effects and music. The WAV files are rendered by tools/make_audio.py.
extends Node

const FX := ["swing", "hit", "parry", "block", "hurt", "jump", "land", "step", "dodge", "roar", "root", "toll", "heal", "fire", "death"]

var streams := {}
var voices_pool: Array[AudioStreamPlayer] = []
var next_voice := 0
var music_player: AudioStreamPlayer
var music_name := ""
var muted := false

func _ready() -> void:
	for n in FX:
		streams[n] = load("res://assets/audio/%s.wav" % n)
	for i in 10:
		var p := AudioStreamPlayer.new()
		add_child(p)
		voices_pool.append(p)
	music_player = AudioStreamPlayer.new()
	music_player.volume_db = -4.0
	add_child(music_player)
	music_player.finished.connect(func(): music_player.play())   # loop

func play(n: String) -> void:
	if muted:
		return
	var p := voices_pool[next_voice]
	next_voice = (next_voice + 1) % voices_pool.size()
	p.stream = streams[n]
	p.play()

func music(n: String) -> void:
	if n == music_name:
		return
	music_name = n
	music_player.stop()
	if n != "":
		music_player.stream = load("res://assets/audio/%s.wav" % n)
		music_player.play()

func toggle() -> void:
	muted = not muted
	AudioServer.set_bus_mute(0, muted)
