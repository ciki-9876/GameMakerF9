extends Node
## Run state, input map, RNG, VFX spawning, scene switching.

var rng := RandomNumberGenerator.new()
var coins := 0
var keys := 0
var hp := 5
var max_hp := 5
var room_index := 0
var flags := {}             ## story / quest flags, set by dialogue
var items: Array = []       ## passive item ids owned this run (data/items.json)
var player: Node = null
var stats := {"kills": 0, "damage_taken": 0, "rooms": 0, "time": 0.0}

const ACTIONS := {
	"move_left": [KEY_A, KEY_LEFT], "move_right": [KEY_D, KEY_RIGHT],
	"move_up": [KEY_W, KEY_UP], "move_down": [KEY_S, KEY_DOWN],
	"attack": [KEY_J], "roll": [KEY_SPACE, KEY_K], "interact": [KEY_E], "pause": [KEY_ESCAPE],
	"ui_up": [KEY_W], "ui_down": [KEY_S], "ui_left": [KEY_A], "ui_right": [KEY_D], "ui_accept": [KEY_E, KEY_J],
	"ui_cancel": [KEY_ESCAPE],
}

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_setup_input()
	new_run(int(Time.get_unix_time_from_system()))

func _process(delta: float) -> void:
	if not get_tree().paused:
		stats["time"] += delta

func _setup_input() -> void:
	for a in ACTIONS:
		if not InputMap.has_action(a):
			InputMap.add_action(a)
		for k in ACTIONS[a]:
			var ev := InputEventKey.new()
			ev.physical_keycode = k
			InputMap.action_add_event(a, ev)
	var mb := InputEventMouseButton.new()
	mb.button_index = MOUSE_BUTTON_LEFT
	InputMap.action_add_event("attack", mb)
	var rb := InputEventMouseButton.new()
	rb.button_index = MOUSE_BUTTON_RIGHT
	InputMap.action_add_event("roll", rb)

func new_run(seed_value: int) -> void:
	rng.seed = seed_value
	items.clear()
	var p: Dictionary = player_cfg()
	max_hp = int(p.get("max_hp", 5))
	hp = max_hp
	coins = int(p.get("start_coins", 0))
	keys = 0
	room_index = 0
	flags.clear()
	items.clear()
	stats = {"kills": 0, "damage_taken": 0, "rooms": 0, "time": 0.0}
	Events.player_stats_changed.emit()

## Player parameters = data/player.json row with owned items applied (mul first, then add).
func player_cfg() -> Dictionary:
	var cfg: Dictionary = Meta.apply(Data.row("player", "player").duplicate(true))   # meta upgrades first
	for id in items:
		var it: Dictionary = Data.row("items", id)
		for k in it.get("mul", {}):
			cfg[k] = float(cfg.get(k, 0.0)) * float(it["mul"][k])
		for k in it.get("add", {}):
			cfg[k] = cfg.get(k, 0) + it["add"][k]
	return cfg

## Give an item: passive ones are kept and change player_cfg(); consumables apply once.
func add_item(id: String) -> bool:
	var it: Dictionary = Data.row("items", id)
	if it.is_empty():
		push_error("unknown item " + id)
		return false
	if it.get("kind", "passive") == "passive":
		items.append(id)
	if it.has("max_hp"):
		max_hp += int(it["max_hp"])
		hp += int(it["max_hp"])
	if it.has("heal"):
		hp = min(max_hp, hp + int(it["heal"]))
	if player and is_instance_valid(player) and player.has_method("refresh_stats"):
		player.refresh_stats()
	Events.item_gained.emit(id)
	Events.player_stats_changed.emit()
	return true

## Buy for `price` coins; false (and a toast) when too poor.
func buy(id: String, price: int) -> bool:
	if coins < price:
		Events.toast.emit(tr("toast.too_poor"))
		return false
	coins -= price
	return add_item(id)

func add_coins(n: int) -> void:
	coins += n
	Events.player_stats_changed.emit()

## Spawn a one-shot (or looping) sprite effect from res://assets/<name>/<name>.tres
func spawn_vfx(fx_name: String, pos: Vector2, parent: Node = null, rot: float = 0.0, z: int = 5) -> AnimatedSprite2D:
	var path := "res://assets/%s/%s.tres" % [fx_name, fx_name]
	if not ResourceLoader.exists(path):
		push_warning("vfx missing: " + path)
		return null
	var s := AnimatedSprite2D.new()
	s.sprite_frames = load(path)
	s.position = pos
	s.rotation = rot
	s.z_index = z
	(parent if parent else get_tree().current_scene).add_child(s)
	s.play("default")
	if not s.sprite_frames.get_animation_loop("default"):
		s.animation_finished.connect(s.queue_free)
	return s

func change_scene(path: String) -> void:
	Feel.clear()
	get_tree().change_scene_to_file(path)
