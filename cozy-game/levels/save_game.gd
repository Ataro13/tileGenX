# Three save slots. A save keeps the level (not the place in it), health, star
# shards, talents and what has already been picked up or beaten on that level.
class_name SaveGame
extends RefCounted

const SLOTS := 3
const LEVELS := {1: "res://levels/level1/level1.tscn"}

static var folder := "user://"

static func path(slot: int) -> String:
	return "%ssave%d.json" % [folder, slot]

static func write(slot: int, data: Dictionary) -> bool:
	var file := FileAccess.open(path(slot), FileAccess.WRITE)
	if file == null:
		return false
	data["saved"] = Time.get_datetime_string_from_system(false, true)
	file.store_string(JSON.stringify(data, "\t"))
	return true

# {} if the slot is empty or the file cannot be read
static func read(slot: int) -> Dictionary:
	if not FileAccess.file_exists(path(slot)):
		return {}
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path(slot)))
	if not data is Dictionary or not LEVELS.has(int(data.get("level", 0))):
		return {}
	return data

static func describe(slot: int) -> String:
	var data := read(slot)
	if data.is_empty():
		return "Слот %d — пусто" % slot
	return "Слот %d — Уровень %d · сердца %d · осколки %d\n%s" % [slot, int(data.level), int(data.health),
		int(data.stars), str(data.get("saved", "")).left(16)]
