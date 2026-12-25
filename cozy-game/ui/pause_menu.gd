# The pause menu (Esc or P): continue, options, save and load. The game stands
# still while it is open.
class_name PauseMenu
extends CanvasLayer

signal closed

var snapshot: Callable           # asks the level what to save
var root := Control.new()
var box := VBoxContainer.new()
var title := Label.new()
var note := Label.new()
var screen_button: Button
var page := ""
var buttons: Array[Button] = []

func _init() -> void:
	layer = 10
	visible = false
	process_mode = Node.PROCESS_MODE_ALWAYS
	var shade := ColorRect.new()
	shade.color = Color(0.03, 0.02, 0.09, 0.72)
	shade.size = Vector2(960, 540)
	root.add_child(shade)
	var plank := Panel.new()
	plank.add_theme_stylebox_override("panel", _style(Color(0.2, 0.11, 0.12, 0.97), Color("c8843c")))
	plank.position = Vector2(260, 60)
	plank.size = Vector2(440, 420)
	root.add_child(plank)
	_style_label(title, 28)
	title.position = Vector2(260, 78)
	title.size = Vector2(440, 40)
	root.add_child(title)
	box.position = Vector2(300, 140)
	box.size = Vector2(360, 280)
	box.add_theme_constant_override("separation", 12)
	root.add_child(box)
	_style_label(note, 15)
	note.position = Vector2(260, 442)
	note.size = Vector2(440, 22)
	root.add_child(note)
	add_child(root)

func _style(fill: Color, edge: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = edge
	style.set_border_width_all(3)
	style.set_corner_radius_all(10)
	return style

func _style_label(label: Label, font: int) -> void:
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", font)
	label.add_theme_color_override("font_color", Color("fff4d6"))
	label.add_theme_color_override("font_outline_color", Color("24101c"))
	label.add_theme_constant_override("outline_size", 6)

func _button(text: String, action: Callable, height := 46.0) -> Button:
	var button := Button.new()
	button.text = text
	button.custom_minimum_size = Vector2(360, height)
	button.add_theme_font_size_override("font_size", 19 if height < 60 else 15)
	button.add_theme_color_override("font_color", Color("fff4d6"))
	button.add_theme_stylebox_override("normal", _style(Color("4a2c3a"), Color("7a4a34")))
	button.add_theme_stylebox_override("hover", _style(Color("6a4046"), Color("ffd054")))
	button.add_theme_stylebox_override("pressed", _style(Color("7a5040"), Color("ffd054")))
	button.add_theme_stylebox_override("disabled", _style(Color("32242e"), Color("4a3a40")))
	button.add_theme_stylebox_override("focus", _style(Color(0, 0, 0, 0), Color("ffd054")))
	button.pressed.connect(action)
	box.add_child(button)
	buttons.append(button)
	return button

func _slider(text: String, value: float, changed: Callable) -> HSlider:
	var label := Label.new()
	_style_label(label, 17)
	label.text = "%s: %d%%" % [text, roundi(value * 100.0)]
	box.add_child(label)
	var slider := HSlider.new()
	slider.max_value = 1.0
	slider.step = 0.05
	slider.value = value
	slider.custom_minimum_size = Vector2(360, 26)
	slider.value_changed.connect(func(v: float):
		label.text = "%s: %d%%" % [text, roundi(v * 100.0)]
		changed.call(v))
	box.add_child(slider)
	return slider

# "main", "options", "save" or "load"
func show_page(name: String) -> void:
	page = name
	note.text = ""
	buttons.clear()
	for child in box.get_children():
		box.remove_child(child)
		child.queue_free()
	var first: Control
	match name:
		"main":
			title.text = "Пауза"
			first = _button("Продолжить", close)
			_button("Опции", show_page.bind("options"))
			_button("Сохранить", show_page.bind("save"))
			_button("Загрузить", show_page.bind("load"))
		"options":
			title.text = "Опции"
			first = _slider("Громкость музыки", Settings.music, func(v: float):
				Settings.music = v
				Settings.apply())
			_slider("Громкость звуков", Settings.sfx, func(v: float):
				Settings.sfx = v
				Settings.apply())
			screen_button = _button("Экран: %s" % Screen.MODES[Screen.mode], _screen)
			_button("Назад", back)
		"save", "load":
			title.text = "Сохранить" if name == "save" else "Загрузить"
			for slot in range(1, SaveGame.SLOTS + 1):
				var button := _button(SaveGame.describe(slot), _save.bind(slot) if name == "save" else _load.bind(slot), 64.0)
				button.disabled = name == "load" and SaveGame.read(slot).is_empty()
				if first == null and not button.disabled:
					first = button
			var back_button := _button("Назад", back)
			if first == null:
				first = back_button
			note.text = "Запоминается уровень, здоровье и предметы"
	if first.is_inside_tree():
		first.grab_focus()

func open() -> void:
	visible = true
	get_tree().paused = true
	show_page("main")

func close() -> void:
	Settings.save()
	visible = false
	get_tree().paused = false
	closed.emit()

func _screen() -> void:
	Screen.mode = (Screen.mode + 1) % Screen.MODES.size()
	Screen.apply()
	Settings.save()
	screen_button.text = "Экран: %s" % Screen.MODES[Screen.mode]

func back() -> void:
	if page == "main":
		close()
	else:
		Settings.save()
		show_page("main")

func _save(slot: int) -> void:
	var done := SaveGame.write(slot, snapshot.call())
	show_page("save")
	note.text = "Сохранено в слот %d" % slot if done else "Не получилось сохранить"
	buttons[slot - 1].grab_focus()

func _load(slot: int) -> void:
	var data := SaveGame.read(slot)
	if data.is_empty():
		return
	visible = false
	get_tree().paused = false
	Engine.set_meta("load", data)
	get_tree().change_scene_to_file(SaveGame.LEVELS[int(data.level)])

func _input(event: InputEvent) -> void:
	if visible and event is InputEventKey and event.pressed and not event.echo \
			and event.physical_keycode in [KEY_ESCAPE, KEY_P]:
		get_viewport().set_input_as_handled()
		back()
