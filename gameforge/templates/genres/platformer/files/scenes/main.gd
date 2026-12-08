extends Node2D
## Game flow (platformer genre): load level N from data/levels.json, HUD, dialogue, level-clear banner, results
## screen, pause menu. Review args after "--": level=N bot lang=en pause settings talk=<dialogue id>

var level: Level
var hud: CanvasLayer
var dialogue: CanvasLayer
var banner: Label
var pause_menu: Menu = null
var results_shown := false
var _next_at := -1.0

func _ready() -> void:
	hud = load("res://ui/hud.gd").new()
	add_child(hud)
	dialogue = load("res://ui/dialogue_box.gd").new()
	add_child(dialogue)
	var top := CanvasLayer.new()
	top.layer = 30
	add_child(top)
	banner = Label.new()
	banner.theme = Data.theme()
	banner.position = Vector2(0, 64)
	banner.size = Vector2(320, 40)
	banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner.add_theme_color_override("font_shadow_color", Color("181425"))
	banner.add_theme_constant_override("shadow_offset_x", 1)
	banner.add_theme_constant_override("shadow_offset_y", 1)
	banner.visible = false
	top.add_child(banner)
	Events.level_completed.connect(_on_level_completed)
	var demo_bot := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("level=") or a.begins_with("room="):
			Game.room_index = int(a.get_slice("=", 1))
		elif a == "pause":
			open_pause.call_deferred()
		elif a == "settings":
			(func(): open_pause(); _pause_settings()).call_deferred()
		elif a.begins_with("lang="):
			Settings.set_value("lang", a.substr(5), false)
		elif a == "bot":
			demo_bot = true
		elif a.begins_with("talk="):
			Events.dialogue_requested.emit.call_deferred(a.substr(5), null)
		elif a == "results":
			(func(): _results()).call_deferred()
	load_level(Game.room_index)
	if demo_bot:
		var b: Node = load("res://tests/bot_platformer.gd").new()
		add_child(b)
		b.run(self)

func levels() -> Array:
	return Data.table("levels").get("levels", [])

func load_level(i: int) -> void:
	if level:
		level.queue_free()
		remove_child(level)
	var ls := levels()
	if i >= ls.size():
		_results()
		return
	level = Level.new()
	level.name = "Level"
	add_child(level)
	level.build(ls[i], i)
	Game.level_start_coins = Game.coins
	var music: Dictionary = Data.project().get("music", {})
	Audio.play_music(str(ls[i].get("music", music.get("level", "music_level"))))
	banner.visible = false
	Events.player_stats_changed.emit()
	Events.log_event.emit("level_loaded", {"level": i})
	var intro := str(ls[i].get("intro", ""))
	if intro != "" and not Game.flags.get("seen_" + intro, false) and not "bot" in OS.get_cmdline_user_args():
		Game.flags["seen_" + intro] = true
		Events.dialogue_requested.emit.call_deferred(intro, null)

func level_title(i: int) -> String:
	var ls := levels()
	return Loc.field(ls[i], "title") if i < ls.size() else ""

func _on_level_completed(i: int) -> void:
	Game.stats["rooms"] += 1
	var got := Game.coins - Game.level_start_coins
	_banner(tr("level.clear") + "\n" + tr("run.fireflies") % [got, Game.level_fireflies])
	_next_at = 2.2

func _process(delta: float) -> void:
	if _next_at > 0.0:
		_next_at -= delta
		if _next_at <= 0.0:
			Game.room_index += 1
			if Game.room_index >= levels().size():
				_results()
			else:
				load_level(Game.room_index)

func _banner(t: String) -> void:
	banner.text = t
	banner.visible = true

func total_fireflies() -> int:
	var n := 0
	for lv in levels():
		for row in lv["layout"]:
			n += (row as String).count("o")
	return n

## Results (SYS-UI): time, falls, fireflies; E returns to the title.
func _results() -> void:
	if results_shown:
		return
	results_shown = true
	if level:
		level.paused_sim = true
	var t := int(Game.stats["time"])
	_banner(tr("run.won") + "\n" + tr("run.time") % ["%d:%02d" % [t / 60, t % 60]] + "   " + tr("run.deaths") % Game.stats["deaths"]
		+ "\n" + tr("run.fireflies") % [Game.coins, total_fireflies()] + "\n" + tr("run.press_e"))
	Events.victory.emit()

func _to_title() -> void:
	get_tree().paused = false
	Game.change_scene("res://scenes/title.tscn")

## Pause (SYS-UI): resume / settings / back to title.
func open_pause() -> void:
	if pause_menu or results_shown:
		return
	get_tree().paused = true
	pause_menu = Menu.new().setup("menu.paused", [
		{"key": "menu.resume", "do": func(): pause_menu.close()},
		{"key": "menu.settings", "do": _pause_settings},
		{"key": "menu.to_title", "do": _to_title},
	], 120)
	pause_menu.closed.connect(func():
		pause_menu = null
		get_tree().paused = false)
	add_child(pause_menu)

func _pause_settings() -> void:
	var e: Array = load("res://scenes/title.gd").settings_entries()
	var m: Menu
	e.append({"key": "menu.back", "do": func(): m.close()})
	m = Menu.new().setup("menu.settings", e, 170)
	pause_menu.visible = false
	pause_menu.process_mode = Node.PROCESS_MODE_DISABLED
	m.closed.connect(func():
		pause_menu.visible = true
		pause_menu.process_mode = Node.PROCESS_MODE_ALWAYS
		pause_menu._focus(pause_menu._sel))
	add_child(m)

func _unhandled_input(e: InputEvent) -> void:
	if results_shown and e.is_action_pressed("interact"):
		get_viewport().set_input_as_handled()
		_to_title()
	elif e.is_action_pressed("pause"):
		get_viewport().set_input_as_handled()
		open_pause()
	elif e.is_action_pressed("interact") and level and not level.npc_near().is_empty():
		var n: Dictionary = level.npc_near()
		get_viewport().set_input_as_handled()
		Events.dialogue_requested.emit(n["dialogue"], null)
