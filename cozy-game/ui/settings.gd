# Volume of music and sounds. Kept in user://settings.cfg between runs.
class_name Settings
extends RefCounted

const FILE := "user://settings.cfg"

static var music := 1.0          # 0 .. 1
static var sfx := 1.0
static var screen := 0            # which way the window is sized
const SCREEN_VERSION := 2             # bump when the saved screen meaning changes
static var loaded := false

static func setup() -> void:
	for name in ["Music", "Sfx"]:
		if AudioServer.get_bus_index(name) < 0:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, name)
	if not loaded:
		loaded = true
		var file := ConfigFile.new()
		if file.load(FILE) == OK:
			music = file.get_value("sound", "music", 1.0)
			sfx = file.get_value("sound", "sfx", 1.0)
		# builds with integer scaling saved fullscreen by default; return to the old window once
		screen = clampi(int(file.get_value("display", "screen", 0)), 0, 2) \
			if int(file.get_value("display", "screen_version", 1)) >= SCREEN_VERSION else 0
		Screen.mode = screen
	apply()

static func apply() -> void:
	for pair in [["Music", music], ["Sfx", sfx]]:
		var bus := AudioServer.get_bus_index(pair[0])
		AudioServer.set_bus_volume_db(bus, linear_to_db(maxf(pair[1], 0.001)))
		AudioServer.set_bus_mute(bus, pair[1] <= 0.0)

static func save() -> void:
	var file := ConfigFile.new()
	file.set_value("sound", "music", music)
	file.set_value("sound", "sfx", sfx)
	file.set_value("display", "screen", Screen.mode)
	file.set_value("display", "screen_version", SCREEN_VERSION)
	file.save(FILE)
