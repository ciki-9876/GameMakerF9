extends Node
## Player settings (SYS-UI): volumes, screen shake, fullscreen, language. Applied immediately, saved to user://settings.json.

signal changed

const DEFAULTS := {"music": 7, "sfx": 8, "shake": true, "fullscreen": false, "lang": "zh"}
const LANGS := ["zh", "en"]
var values := DEFAULTS.duplicate()
var slot := "settings"

func _ready() -> void:
	var d: Dictionary = Save.load_slot(slot)
	for k in DEFAULTS:
		if d.has(k) and typeof(d[k]) in [TYPE_INT, TYPE_FLOAT, TYPE_BOOL, TYPE_STRING]:
			values[k] = d[k]
	apply()

func get_value(key: String) -> Variant:
	return values.get(key, DEFAULTS.get(key))

func set_value(key: String, v: Variant, save := true) -> void:
	if key in ["music", "sfx"]:
		v = clampi(int(v), 0, 10)
	values[key] = v
	apply()
	if save:
		Save.save_slot(slot, values)
	changed.emit()

func apply() -> void:
	Audio.set_bus_level("Music", int(values["music"]) / 10.0)
	Audio.set_bus_level("SFX", int(values["sfx"]) / 10.0)
	if DisplayServer.get_name() != "headless":
		var want := DisplayServer.WINDOW_MODE_FULLSCREEN if values["fullscreen"] else DisplayServer.WINDOW_MODE_WINDOWED
		if DisplayServer.window_get_mode() != want:
			DisplayServer.window_set_mode(want)
	if is_instance_valid(get_node_or_null("/root/Loc")):
		Loc.set_lang(str(values["lang"]))
