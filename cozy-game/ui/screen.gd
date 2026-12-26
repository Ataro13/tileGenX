# The window size. The game itself is always 960x540 and the stretch is fractional
# (see project.godot), so the picture fills the window instead of shrinking into a
# black frame. Modes: 0 - the old ordinary window, 1 - as large as the screen
# allows, 2 - fullscreen. The choice is kept by Settings.
class_name Screen
extends RefCounted

const BASE := Vector2(960, 540)
const WINDOW := Vector2i(1280, 720)
const MODES := ["Оконный", "По размеру экрана", "Полный экран"]

static var mode := 0

static func apply() -> void:
	match mode:
		2:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
		1:
			fit()
		_:
			windowed()

# the old 1280x720 window, shrunk fractionally only if the screen is smaller
static func windowed() -> void:
	var rect: Rect2i = DisplayServer.screen_get_usable_rect(DisplayServer.window_get_current_screen())
	if rect.size.x > 0 and rect.size.y > 0 and (WINDOW.x > rect.size.x or WINDOW.y > rect.size.y):
		fit()
		return
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
	DisplayServer.window_set_size(WINDOW)

# the largest 16:9 window that fits the usable screen, centred in it
static func fit() -> void:
	var rect: Rect2i = DisplayServer.screen_get_usable_rect(DisplayServer.window_get_current_screen())
	if rect.size.x <= 0 or rect.size.y <= 0:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
		DisplayServer.window_set_size(WINDOW)
		return
	var scale: float = minf(rect.size.x / BASE.x, rect.size.y / BASE.y)
	var size := Vector2i(mini(rect.size.x, maxi(1, int(BASE.x * scale))), mini(rect.size.y, maxi(1, int(BASE.y * scale))))
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
	DisplayServer.window_set_size(size)
	DisplayServer.window_set_position(rect.position + (rect.size - size) / 2)
