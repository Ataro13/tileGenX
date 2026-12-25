# The talent tree: what can be learned, what it costs and what is already open.
class_name Talents
extends RefCounted

# "level" is the level on which the Tree lets Lumi learn the talent.
const LIST := {
	"tail":  {"name": "Удар хвостом", "cost": 0, "needs": "", "level": 1, "text": "J или клик. Уже открыт."},
	"roll":  {"name": "Кувырок", "cost": 3, "needs": "tail", "level": 1, "text": "Shift. Проскакивает под колючками и сквозь клякс."},
	"double": {"name": "Двойной прыжок", "cost": 2, "needs": "tail", "level": 1, "text": "Пробел в воздухе — ещё раз. Второй прыжок выше первого."},
	"light": {"name": "Свет", "cost": 4, "needs": "roll", "level": 1, "text": "E. Разгоняет тёмный дым и жжёт кляксы рядом."},
	"power": {"name": "Сильный хвост", "cost": 3, "needs": "tail", "level": 2, "text": "Один удар хвостом бьёт как два."},
	"heart": {"name": "Крепкое сердце", "cost": 4, "needs": "roll", "level": 2, "text": "Ещё одно сердечко."},
	"glow":  {"name": "Широкий свет", "cost": 5, "needs": "light", "level": 3, "text": "Свет достаёт дальше и жжёт сильнее."},
}

var level := 1
var stars := 0
var open := {"tail": true}

func has(id: String) -> bool:
	return open.has(id)

# "" if the talent can be learned now, otherwise the reason why not
func refusal(id: String) -> String:
	var talent: Dictionary = LIST[id]
	if has(id):
		return "Уже открыт"
	if talent.level > level:
		return "Откроется на уровне %d" % talent.level
	if talent.needs != "" and not has(talent.needs):
		return "Сначала: %s" % LIST[talent.needs].name
	if stars < talent.cost:
		return "Нужно осколков: %d" % talent.cost
	return ""

func learn(id: String) -> bool:
	if refusal(id) != "":
		return false
	stars -= LIST[id].cost
	open[id] = true
	return true
