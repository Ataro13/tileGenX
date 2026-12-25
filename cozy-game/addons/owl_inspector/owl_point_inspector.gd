@tool
extends EditorInspectorPlugin

const LINES_EDITOR: Script = preload("res://addons/owl_inspector/owl_lines_property.gd")

func _can_handle(object: Object) -> bool:
	var scr: Script = object.get_script() as Script
	return scr != null and scr.resource_path.ends_with("owl_point.gd")

func _parse_property(object, type, name, hint, hint_string, usage_flags, wide) -> bool:
	if name == "lines":
		var editor: EditorProperty = LINES_EDITOR.new()
		editor.set("target", object)
		add_property_editor(name, editor)
		return true
	return false
