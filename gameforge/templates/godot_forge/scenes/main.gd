extends Node2D
## Game flow: load room N from data/rooms.json, HUD, dialogue, game over / victory, restart.

var room: Room
var hud: CanvasLayer
var dialogue: CanvasLayer
var banner: Label
var cam: Camera2D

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
	banner.position = Vector2(0, 80)
	banner.size = Vector2(320, 28)
	banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner.visible = false
	top.add_child(banner)
	Events.game_over.connect(func(): _settle(false))
	Events.victory.connect(func(): _settle(true))
	var demo_bot := false
	for a in OS.get_cmdline_user_args():   # capture/review hooks: -- room=N bot
		if a.begins_with("room="):
			Game.room_index = int(a.substr(5))
		elif a.begins_with("coins="):
			Game.coins = int(a.substr(6))
		elif a == "altar":   # open the meta screen right away (review screenshots)
			_open_altar.call_deferred()
		elif a == "pause":
			open_pause.call_deferred()
		elif a == "settings":
			(func(): open_pause(); _pause_settings()).call_deferred()
		elif a.begins_with("lang="):
			Settings.set_value("lang", a.substr(5), false)
		elif a.begins_with("shards="):   # in-memory only, never saved unless something is bought
			Meta.shards = int(a.substr(7))
		elif a.begins_with("upgrades="):   # e.g. upgrades=edge:1,vigor:2 (review screenshots)
			for kv in a.substr(9).split(","):
				Meta.levels[kv.get_slice(":", 0)] = int(kv.get_slice(":", 1))
		elif a == "bot":
			demo_bot = true
		elif a.begins_with("talk="):   # open a dialogue right away (review screenshots)
			Events.dialogue_requested.emit.call_deferred(a.substr(5), null)
	load_room(Game.room_index)
	if demo_bot:
		var b: Node = load("res://tests/bot_clear_rooms.gd").new()
		add_child(b)
		b.run(self)

func rooms() -> Array:
	return Data.table("rooms").get("rooms", [])

func load_room(i: int) -> void:
	if room:
		room.queue_free()
	var rs := rooms()
	if i >= rs.size():
		Events.victory.emit()
		return
	room = Room.new()
	room.name = "Room"
	add_child(room)
	room.build(rs[i])
	var music: Dictionary = Data.project().get("music", {})
	Audio.play_music(str(music.get("boss", "music_boss")) if room.has_boss else str(music.get("level", "music_crypt")))
	if cam == null:
		cam = Camera2D.new()
		add_child(cam)
	var size := Vector2(rs[i]["layout"][0].length(), rs[i]["layout"].size()) * 16
	cam.position = size / 2
	Events.player_stats_changed.emit()
	Events.log_event.emit("room_loaded", {"room": i})

func next_room() -> void:
	Game.room_index += 1
	if Game.room_index >= rooms().size():
		Events.victory.emit()
	else:
		load_room(Game.room_index)

func _banner(t: String) -> void:
	banner.text = t
	banner.visible = true

## Run over: pay out ember shards once (SYS-META), then E opens the altar.
var settled := false
var altar: Node = null

func _settle(won: bool) -> void:
	if settled:
		return
	settled = true
	var n := Meta.end_run(won, int(Game.stats["rooms"]), int(Game.stats["kills"]))
	_banner(tr("run.won" if won else "run.died") + "\n" + tr("run.payout") % n)

func _open_altar() -> void:
	banner.visible = false
	if altar and is_instance_valid(altar):
		return
	altar = load("res://ui/meta_screen.gd").new()
	add_child(altar)
	get_tree().paused = true
	altar.start_run.connect(func():
		get_tree().paused = false
		restart())

func restart() -> void:
	banner.visible = false
	settled = false
	Game.new_run(Game.rng.randi())
	load_room(0)

## Pause (SYS-UI): resume / settings / back to title. Leaving mid-run does not pay out shards (SYS-META).
var pause_menu: Menu = null

func open_pause() -> void:
	if pause_menu or banner.visible or (altar and is_instance_valid(altar)):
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

func _to_title() -> void:
	get_tree().paused = false
	Game.change_scene("res://scenes/title.tscn")

func _unhandled_input(e: InputEvent) -> void:
	if banner.visible and e.is_action_pressed("interact"):
		get_viewport().set_input_as_handled()
		_open_altar()
	elif e.is_action_pressed("pause"):
		get_viewport().set_input_as_handled()
		open_pause()
