# Level layout and tuning. Everything is in pixels of the 640x360 game screen.
const W := 640.0
const H := 360.0
const FLOOR := 306.0
const IDOL := 1900.0
const ARENA := 3900.0
const END := 4660.0
const GRAV := 900.0
const STRIDE := 96.0          # ground covered by one run cycle

const PITS := [Vector2(470, 545), Vector2(2420, 2495), Vector2(3120, 3215)]
const LEDGES := [Vector3(2520, 250, 110), Vector3(2660, 200, 90), Vector3(3240, 248, 100), Vector3(3370, 196, 110)]  # x, y, width

# [x, patrol range, kind]
const ENEMIES := [[2150, 90, "sapling"], [2340, 60, "upyr"], [2600, 80, "upyr"], [2800, 90, "sapling"],
	[2980, 90, "upyr"], [3400, 90, "sapling"], [3560, 60, "upyr"], [3700, 50, "sapling"]]

const SPARK_AT := Vector2(650, 112)
const THORNS := 1120.0
const LESSONS := [
	{"gate": 390, "name": "Шаг", "text": "A / D или стрелки — идти. Дойдите до шипов."},
	{"gate": 740, "name": "Прыжок", "text": "Пробел — прыжок, в воздухе ещё раз. Перепрыгните яму и поймайте искру."},
	{"gate": 950, "name": "Удар", "text": "J или левая кнопка мыши. Ударьте чучело тремя ударами подряд."},
	{"gate": 1210, "name": "Скольжение", "text": "Shift — проскользните сквозь шипы из корней."},
	{"gate": 1500, "name": "Парирование", "text": "Дождитесь белого блика у упыря и нажмите K (или правую кнопку) в миг удара."},
	{"gate": 1500, "name": "Добивание", "text": "Упырь оглушён: подойдите и нажмите J. Если очнулся — парируйте снова."},
	{"gate": 1640, "name": "Живая вода", "text": "Вы ранены. Q — выпить живую воду."},
	{"gate": 1840, "name": "Жар-птица", "text": "Шкала рвения под здоровьем полна. I — выпустить Жар-птицу на нежить."}]

static func in_pit(x: float) -> bool:
	for p in PITS:
		if x > p.x and x < p.y:
			return true
	return false
