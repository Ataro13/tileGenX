@tool
# The replica editor for an OwlPoint: a tall multiline field instead of the
# cramped one-line inspector string, plus a preview of exactly how the owl
# will say it (blank lines are skipped in the game, so they are skipped here).
extends EditorProperty

var target: Object        # the OwlPoint being edited (handed over by the inspector plugin)
var _edit: TextEdit
var _preview: Label
var _syncing := false

func _init() -> void:
	var box := VBoxContainer.new()
	add_child(box)
	_edit = TextEdit.new()
	_edit.custom_minimum_size = Vector2(180, 84)
	_edit.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	_edit.placeholder_text = "Реплика Совы: каждая фраза с новой строки…"
	_edit.text_changed.connect(_on_text_changed)
	box.add_child(_edit)
	var row := HBoxContainer.new()
	var example_btn := Button.new()
	example_btn.text = "Пример реплики"
	example_btn.pressed.connect(_on_example)
	row.add_child(example_btn)
	var clear_btn := Button.new()
	clear_btn.text = "Очистить"
	clear_btn.pressed.connect(_on_clear)
	row.add_child(clear_btn)
	box.add_child(row)
	_preview = Label.new()
	_preview.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_preview.add_theme_color_override("font_color", Color(0.75, 0.82, 1.0))
	box.add_child(_preview)

func update_property() -> void:
	if target == null:
		return
	var value: String = target.get("lines")
	if _edit.text != value and not _edit.has_focus():
		_syncing = true
		_edit.text = value
		_syncing = false
	_edit.editable = not read_only
	_refresh_preview()

func _on_text_changed() -> void:
	if _syncing:
		return
	_refresh_preview()
	_commit()

func _commit() -> void:
	emit_changed("lines", _edit.text, "", true)

func _on_example() -> void:
	_edit.text = "Ух-ху! Видишь это место, Луми?\nЗапомни его — здесь спрятано кое-что интересное."
	_refresh_preview()
	_commit()

func _on_clear() -> void:
	_edit.text = ""
	_refresh_preview()
	_commit()

func _refresh_preview() -> void:
	var out: Array[String] = []
	var n := 0
	for line in _edit.text.split("\n"):
		var t := line.strip_edges()
		if t.is_empty():
			continue
		n += 1
		out.append("%d. %s" % [n, t])
	_preview.text = "Как скажет Сова:\n" + ("\n".join(out) if not out.is_empty() else "— пусто —")
