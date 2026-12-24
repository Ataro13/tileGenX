# All on-screen text. It is rendered at window resolution, so it stays sharp.
extends CanvasLayer

const Level = preload("res://scripts/level.gd")

const INK := Color("d9cfb8")
const GOLD := Color("e0b45a")
const RED := Color("c0413a")
const KEYS := "A/D — идти · Пробел — прыжок · J / ЛКМ — меч · S+J в прыжке — удар вниз · Shift — скольжение\nK / ПКМ — парирование · Q — живая вода · E — молитва · I — пламя пера · P — пауза · M — звук"

var game: Node2D
var shade: TextureRect
var cover: ColorRect
var title: Label
var subtitle: Label
var body: Label
var keys: Label
var banner: Label
var tip_back: ColorRect
var tip_head: Label
var tip: Label
var boss_name: Label
var font: SystemFont

func _ready() -> void:
	font = SystemFont.new()
	font.font_names = PackedStringArray(["Palatino Linotype", "Book Antiqua", "Georgia", "DejaVu Serif", "serif"])
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.45, 0.85])
	g.colors = PackedColorArray([Color(0, 0, 0, 0), Color(0, 0, 0, 0.9)])
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.fill_from = Vector2(0, 0)
	gt.fill_to = Vector2(0, 1)
	shade = TextureRect.new()
	shade.texture = gt
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.size = Vector2(Level.W, Level.H)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)
	cover = _box(Rect2(0, 0, Level.W, Level.H), Color(0, 0, 0, 0.72))
	tip_back = _box(Rect2(50, 54, 540, 58), Color(0.027, 0.02, 0.04, 0.82))
	tip_head = _label(56, 14, 10, GOLD)
	tip = _label(72, 36, 11, INK)
	boss_name = _label(316, 14, 10, INK)
	boss_name.text = "ЛЕШИЙ, ХОЗЯИН МЁРТВОГО БОРА"
	banner = _label(116, 40, 24, Color("e8dcc0"))
	title = _label(0, 44, 32, Color("e8dcc0"))
	subtitle = _label(0, 20, 13, RED)
	body = _label(0, 40, 13, INK)
	keys = _label(0, 32, 9, Color("c4b9a5"))

func _box(r: Rect2, color: Color) -> ColorRect:
	var c := ColorRect.new()
	c.position = r.position
	c.size = r.size
	c.color = color
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(c)
	return c

func _label(y: float, height: float, size: int, color: Color) -> Label:
	var l := Label.new()
	l.add_theme_font_override("font", font)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_shadow_color", Color.BLACK)
	l.add_theme_constant_override("shadow_offset_y", 1)
	l.add_theme_constant_override("line_spacing", 0)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.position = Vector2(40, y)
	l.size = Vector2(Level.W - 80, height)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(l)
	return l

func _show_text(l: Label, text: String, y := -1.0) -> void:
	l.visible = text != ""
	l.text = text
	if y >= 0.0:
		l.position.y = y

func refresh() -> void:
	var mode: String = game.mode
	shade.visible = mode == "menu" or mode == "cutscene"
	cover.visible = mode == "pause" or mode == "dead" or mode == "win"
	var head := ""
	var sub := ""
	var text := ""
	var help := ""
	var y := [110.0, 160.0, 190.0, 240.0]
	title.add_theme_color_override("font_color", RED if mode == "dead" else Color("e8dcc0"))
	match mode:
		"menu":
			y = [224.0, 268.0, 290.0, 326.0]
			head = "ПЕРО ЖАР-ПТИЦЫ"
			sub = "МЁРТВЫЙ БОР"
			text = "Enter — продолжить у идола · N — сначала" if game.checkpoint >= Level.IDOL else "Нажмите Enter или щёлкните"
			help = KEYS
		"pause":
			head = "ПАУЗА"
			text = "Enter — продолжить"
		"dead":
			head = "ВИТЯЗЬ ПАЛ"
			text = "Enter — восстать"
		"win":
			head = "БОР СВОБОДЕН"
			text = "Леший рассыпался углями, и в пепле тлеет след Жар-птицы."
			help = "Время: %d:%02d · смертей: %d\nEnter — в меню" % [int(game.win_time) / 60, int(game.win_time) % 60, game.deaths]
		"cutscene":
			y = [0.0, 0.0, 278.0, 324.0]
			var line: String = game.SLIDES[game.slide_n].text
			text = line
			body.visible_characters = int(game.slide_t * 26)
			help = "Enter — дальше · Esc — пропустить"
	if mode != "cutscene":
		body.visible_characters = -1
	_show_text(title, head, y[0])
	_show_text(subtitle, sub, y[1])
	_show_text(body, text, y[2])
	_show_text(keys, help, y[3])
	var lesson_text := ""
	var lesson_head := ""
	var foot := ""
	if mode == "play":
		if game.lesson < Level.LESSONS.size():
			var l: Dictionary = Level.LESSONS[game.lesson]
			lesson_head = "УРОК %d ИЗ %d · %s" % [game.lesson + 1, Level.LESSONS.size(), l.name.to_upper()]
			lesson_text = l.text + "\nT — пропустить обучение"
		elif not game.arena:
			var x: float = game.player.position.x
			if absf(x - Level.IDOL - 40) < 70:
				lesson_text = "Обучение окончено. Впереди мёртвый бор — нежить не будет ждать."
			elif absf(x - Level.ARENA + 120) < 70:
				lesson_text = "Впереди ревёт Хозяин бора."
	_show_text(tip_head, lesson_head)
	_show_text(tip, lesson_text)
	tip_back.visible = lesson_text != ""
	boss_name.visible = (mode == "play" or mode == "pause") and game.arena and game.boss.hp > 0 and game.boss.state != "sleep"
	_show_text(banner, game.banner.to_upper() if mode == "play" and game.banner_t > 0.0 else "")
	banner.modulate.a = clampf(game.banner_t / 0.6, 0.0, 1.0)
