extends Node
## Loads design data tables (res://data/*.json, produced by the design tools) into dictionaries.
## A table is either {"rows": [{"id": ...}, ...]} or a plain dictionary keyed by id.

var tables: Dictionary = {}

func _ready() -> void:
	reload()

func reload() -> void:
	tables.clear()
	var dir := DirAccess.open("res://data")
	if dir == null:
		return
	for f in dir.get_files():
		if f.ends_with(".json"):
			tables[f.get_basename()] = _load_json("res://data/" + f)

func _load_json(path: String) -> Variant:
	var txt := FileAccess.get_file_as_string(path)
	var v: Variant = JSON.parse_string(txt)
	if v == null:
		push_error("Data: cannot parse %s" % path)
		return {}
	if v is Dictionary and v.has("rows"):
		var by_id := {}
		for r in v["rows"]:
			by_id[str(r["id"])] = r
		return by_id
	return v

func table(name: String) -> Dictionary:
	return tables.get(name, {})

func row(table_name: String, id: String) -> Dictionary:
	return table(table_name).get(id, {})

func value(table_name: String, id: String, key: String, default: Variant = null) -> Variant:
	return row(table_name, id).get(key, default)

func load_json(path: String) -> Variant:
	return _load_json(path)

## Project settings (data/project.json, written by godot_new from projects/<p>/project.json): genre, UI kit, music.
func project() -> Dictionary:
	var p: Variant = tables.get("project", {})
	return p if p is Dictionary else {}

## Path of a file in the project's UI kit, e.g. Data.ui("panel.png") -> res://assets/<ui_kit>/panel.png
func ui(file: String) -> String:
	var kit := str(project().get("ui_kit", "ember_ui"))
	return "res://assets/%s/%s" % [kit, file]

func theme() -> Theme:
	var kit := str(project().get("ui_kit", "ember_ui"))
	return load(ui("%s_theme.tres" % kit))
