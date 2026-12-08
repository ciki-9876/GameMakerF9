extends Node
## Run state for the side-view platformer genre: level index, fireflies, deaths, timer, checkpoint, hearts;
## input map, RNG, VFX spawning, scene switching. Same public API as the top-down Game where it overlaps
## (coins, hp, flags, player, stats, spawn_vfx, change_scene) so shared UI and dialogue work unchanged.

var rng := RandomNumberGenerator.new()
var coins := 0                ## fireflies collected this run
var keys := 0
var hp := 3
var max_hp := 3
var room_index := 0           ## current level (kept under the shared name)
var flags := {}
var items: Array = []
var player: Node = null
var checkpoint := Vector2i.ZERO   ## respawn feet position (last lit lantern)
var level_fireflies := 0
var level_start_coins := 0
var stats := {"kills": 0, "damage_taken": 0, "rooms": 0, "time": 0.0, "deaths": 0}

const ACTIONS := {
	"move_left": [KEY_A, KEY_LEFT], "move_right": [KEY_D, KEY_RIGHT],
	"move_up": [KEY_W, KEY_UP], "move_down": [KEY_S, KEY_DOWN],
	"jump": [KEY_SPACE, KEY_K, KEY_Z, KEY_W, KEY_UP], "interact": [KEY_E], "pause": [KEY_ESCAPE],
	"ui_up": [KEY_W, KEY_UP], "ui_down": [KEY_S, KEY_DOWN], "ui_left": [KEY_A, KEY_LEFT], "ui_right": [KEY_D, KEY_RIGHT],
	"ui_accept": [KEY_E, KEY_J, KEY_SPACE], "ui_cancel": [KEY_ESCAPE],
}

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_setup_input()
	new_run(int(Time.get_unix_time_from_system()))

func _process(delta: float) -> void:
	if not get_tree().paused and player != null and is_instance_valid(player) and not player.dead:
		stats["time"] += delta

func _setup_input() -> void:
	for a in ACTIONS:
		if not InputMap.has_action(a):
			InputMap.add_action(a)
		for k in ACTIONS[a]:
			var ev := InputEventKey.new()
			ev.physical_keycode = k
			InputMap.action_add_event(a, ev)
	var pads := {"jump": JOY_BUTTON_A, "interact": JOY_BUTTON_X, "pause": JOY_BUTTON_START, "ui_accept": JOY_BUTTON_A,
		"ui_cancel": JOY_BUTTON_B, "move_left": JOY_BUTTON_DPAD_LEFT, "move_right": JOY_BUTTON_DPAD_RIGHT,
		"ui_up": JOY_BUTTON_DPAD_UP, "ui_down": JOY_BUTTON_DPAD_DOWN, "ui_left": JOY_BUTTON_DPAD_LEFT, "ui_right": JOY_BUTTON_DPAD_RIGHT}
	for a in pads:
		var jb := InputEventJoypadButton.new()
		jb.button_index = pads[a]
		InputMap.action_add_event(a, jb)
	for d in [[JOY_AXIS_LEFT_X, -1.0, "move_left"], [JOY_AXIS_LEFT_X, 1.0, "move_right"]]:
		var jm := InputEventJoypadMotion.new()
		jm.axis = d[0]
		jm.axis_value = d[1]
		InputMap.action_add_event(d[2], jm)

func new_run(seed_value: int) -> void:
	rng.seed = seed_value
	var p := player_cfg()
	max_hp = int(p.get("max_hp", 3))
	hp = max_hp
	coins = 0
	keys = 0
	room_index = 0
	flags.clear()
	items.clear()
	stats = {"kills": 0, "damage_taken": 0, "rooms": 0, "time": 0.0, "deaths": 0}
	Events.player_stats_changed.emit()

## Movement and combat numbers: data/player.json row "player" (DATA-PLAYER, checked by BAL-MOVEMENT).
func player_cfg() -> Dictionary:
	var p: Dictionary = Data.row("player", "player").duplicate(true)
	if not p.has("run_speed"):      # DATA-PLAYER calls the run speed "speed"
		p["run_speed"] = p.get("speed", 100)
	return p

func add_coins(n: int) -> void:
	coins += n
	Events.player_stats_changed.emit()

func add_item(_id: String) -> bool:
	return false

func spawn_vfx(fx_name: String, pos: Vector2, parent: Node = null, rot: float = 0.0, z: int = 5) -> AnimatedSprite2D:
	var path := "res://assets/%s/%s.tres" % [fx_name, fx_name]
	if not ResourceLoader.exists(path):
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
