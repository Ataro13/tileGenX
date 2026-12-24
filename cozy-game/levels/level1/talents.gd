# The talent tree: what can be learned, what it costs and what is already open.
class_name Talents
extends RefCounted

const LIST := {
	"tail":  {"name": "Удар хвостом", "cost": 0, "needs": "", "text": "J или клик. Уже открыт."},
	"roll":  {"name": "Кувырок", "cost": 3, "needs": "tail", "text": "Shift. Проскакивает сквозь колючки и кляксы."},
	"light": {"name": "Свет", "cost": 4, "needs": "tail", "text": "E. Разгоняет тьму и жжёт кляксы рядом."},
	"power": {"name": "Сильный хвост", "cost": 2, "needs": "tail", "text": "Один удар хвостом бьёт как два."},
	"heart": {"name": "Крепкое сердце", "cost": 3, "needs": "roll", "text": "Ещё одно сердечко."},
	"glow":  {"name": "Широкий свет", "cost": 3, "needs": "light", "text": "Свет достаёт дальше и жжёт сильнее."},
}

var stars := 0
var open := {"tail": true}

func has(id: String) -> bool:
	return open.has(id)

# "" if the talent can be learned now, otherwise the reason why not
func refusal(id: String) -> String:
	var talent: Dictionary = LIST[id]
	if has(id):
		return "Уже открыт"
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
