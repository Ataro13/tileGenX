extends EditorInspectorPlugin

const LINES_EDITOR: Script = preload("res://addons/owl_inspector/owl_lines_property.gd")

func _can_handle(object: Object) -> bool:
	var scr: Script = object.get_script() as Script
	return scr != null and scr.resource_path.ends_with("owl_point.gd")

func _parse_property(object: Object, type: int, name: String, hint_string: String, hint: int, usage_flags: int) -> bool:
	if name == "lines":
		add_property_editor(name, LINES_EDITOR.new())
		return true
	return false
