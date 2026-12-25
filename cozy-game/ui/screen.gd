# The window is chosen for the monitor the game is on. The game itself is always
# 960x540; the window is that picture a whole number of times over, so it stays
# sharp on a small laptop and fills a huge screen. Modes: 0 - an ordinary window,
# 1 - as large as the screen allows, 2 - fullscreen.
class_name Screen
extends RefCounted

const BASE := Vector2(960, 540)
const MODES := ["Оконный", "По размеру экрана", "Полный экран"]

static var mode := 2

static func apply() -> void:
	match mode:
		2:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
		1:
			fit()
		_:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
			DisplayServer.window_set_size(Vector2i(1280, 720))

# The biggest whole multiple of the game picture that still fits the monitor
static func fit() -> void:
	var screen: Vector2i = DisplayServer.screen_get_usable_rect(DisplayServer.window_get_current_screen()).size
	var scale := maxi(1, mini(int(screen.x / BASE.x), int(screen.y / BASE.y)))
	var size := Vector2i(BASE * scale)
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
	DisplayServer.window_set_size(size)
	DisplayServer.window_set_position((Vector2i(screen) - size) / 2)
