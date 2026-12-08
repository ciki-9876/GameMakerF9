extends Node2D
## Title screen (SYS-UI): backdrop (scenes/title_backdrop.gd, per genre), game name, menu (start / altar / settings / quit).
## Any capture/review args (room=, bot, talk=, altar…) skip straight into the game.

var menu: Menu
var t := 0.0
var name_l: Label

func _ready() -> void:
	if not OS.get_cmdline_user_args().is_empty() and not "title" in OS.get_cmdline_user_args():
		Game.change_scene.call_deferred("res://scenes/main.tscn")
		return
	for a in OS.get_cmdline_user_args():
		if a.begins_with("lang="):
			Settings.set_value("lang", a.substr(5), false)
	Audio.play_music(str(Data.project().get("music", {}).get("title", "music_title")))
	var theme_res: Theme = Data.theme()
	load("res://scenes/title_backdrop.gd").build(self)   # genre/project art behind the menu
	var ui := CanvasLayer.new()
	add_child(ui)
	var root := Control.new()
	root.theme = theme_res
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(root)
	name_l = Label.new()
	name_l.text = tr("title.name")
	name_l.position = Vector2(0, 10)
	name_l.size = Vector2(320, 12)
	name_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	name_l.scale = Vector2(2, 2)
	name_l.pivot_offset = Vector2(160, 0)
	name_l.add_theme_color_override("font_color", Color(1.0, 0.78, 0.35))
	name_l.add_theme_color_override("font_shadow_color", Color(0.45, 0.12, 0.1))
	name_l.add_theme_constant_override("shadow_offset_x", 1)
	name_l.add_theme_constant_override("shadow_offset_y", 1)
	root.add_child(name_l)
	var tag := Label.new()
	tag.text = tr("title.tagline")
	tag.position = Vector2(0, 35)
	tag.size = Vector2(320, 12)
	tag.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tag.modulate = Color(1, 1, 1, 0.6)
	root.add_child(tag)
	Settings.changed.connect(func():
		name_l.text = tr("title.name")
		tag.text = tr("title.tagline"))
	_main_menu()

func _main_menu() -> void:
	var entries: Array = [{"key": "menu.start", "do": start}]
	if has_altar():
		entries.append({"key": "menu.altar", "do": altar})
	entries += [{"key": "menu.settings", "do": settings}, {"key": "menu.quit", "do": func(): get_tree().quit()}]
	menu = Menu.new().setup("", entries, 96)
	menu.dim = false
	menu.cancel_closes = false
	menu.show_hint = false
	menu.show_panel = false
	menu.top = 46
	add_child(menu)

## Shared settings entries (title and pause menus).
static func settings_entries() -> Array:
	return [
		{"key": "set.music", "setting": "music", "kind": "level"},
		{"key": "set.sfx", "setting": "sfx", "kind": "level"},
		{"key": "set.shake", "setting": "shake", "kind": "toggle"},
		{"key": "set.fullscreen", "setting": "fullscreen", "kind": "toggle"},
		{"key": "set.language", "setting": "lang", "kind": "choice", "choices": Settings.LANGS},
	]

func settings() -> void:
	menu.queue_free()
	var e := settings_entries()
	var m: Menu
	e.append({"key": "menu.back", "do": func(): m.close()})
	m = Menu.new().setup("menu.settings", e, 170)
	m.closed.connect(_main_menu)
	add_child(m)

func start() -> void:
	Game.new_run(randi())
	Game.change_scene("res://scenes/main.tscn")

## The altar (SYS-META) only exists in genres that ship ui/meta_screen.gd and a meta table.
static func has_altar() -> bool:
	return ResourceLoader.exists("res://ui/meta_screen.gd") and not Data.table("meta").is_empty()

func altar() -> void:
	menu.queue_free()
	var a: Node = load("res://ui/meta_screen.gd").new()
	add_child(a)
	a.start_run.connect(start)

func _process(delta: float) -> void:
	t += delta
	if name_l:
		name_l.position.y = 10 + sin(t * 1.6) * 1.0
