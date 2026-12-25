@tool
extends EditorPlugin

var _inspector: EditorInspectorPlugin

func _enter_tree() -> void:
	_inspector = load("res://addons/owl_inspector/owl_point_inspector.gd").new()
	add_inspector_plugin(_inspector)

func _exit_tree() -> void:
	if _inspector != null:
		remove_inspector_plugin(_inspector)
