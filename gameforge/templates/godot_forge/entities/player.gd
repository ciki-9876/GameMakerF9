class_name Player
extends Actor
## Twin-stick hero: move (WASD), aim (mouse), melee slash (LMB/J), dodge roll with i-frames (Space/RMB), interact (E).
## Bots drive it through `bot_input` (same keys as below) instead of the keyboard.

var cfg := {}
var speed := 80.0
var aim := Vector2.DOWN
var attack_cd := 0.0
var roll_dir := Vector2.DOWN
var slash: Hitbox
var bot_input = null   ## Dictionary {move: Vector2, aim: Vector2, attack: bool, roll: bool, interact: bool} or null

func _ready() -> void:
	team = "player"
	add_to_group("player")
	cfg = Game.player_cfg()
	setup_visual(cfg.get("sprite", "hero"), 4.0, Vector2(8, 14))
	speed = float(cfg.get("speed", 80))
	health.max_hp = Game.max_hp
	health.hp = Game.hp
	health.invuln_time = float(cfg.get("invuln_time", 0.8))
	health.changed.connect(func(h, _m): Game.hp = h; Events.player_stats_changed.emit())
	health.hurt.connect(func(a, _s): Game.stats["damage_taken"] += a)
	Game.player = self
	slash = Hitbox.new()
	slash.team = "player"
	slash.damage = int(cfg.get("attack_damage", 1))
	slash.knockback = float(cfg.get("knockback", 140))
	var cs := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = float(cfg.get("attack_radius", 12))
	cs.shape = c
	slash.add_child(cs)
	slash.monitoring = false
	add_child(slash)
	set_state("idle")

func inp() -> Dictionary:
	if bot_input != null:
		return bot_input
	var mv := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	var a := get_global_mouse_position() - global_position - Vector2(0, -8)
	return {"move": mv, "aim": a.normalized() if a.length() > 2 else facing,
		"attack": Input.is_action_just_pressed("attack"), "roll": Input.is_action_just_pressed("roll"),
		"interact": Input.is_action_just_pressed("interact")}

func _state_idle(delta: float) -> void:
	var i := inp()
	attack_cd -= delta
	var mv: Vector2 = i["move"]
	velocity = mv * speed
	aim = i["aim"] if i["aim"].length() > 0.1 else aim
	facing = aim
	play("walk" if mv.length() > 0.1 else "idle")
	if i["roll"] and mv.length() > 0.1:
		roll_dir = mv.normalized()
		set_state("roll")
	elif i["attack"] and attack_cd <= 0.0:
		set_state("attack")
	elif i["interact"]:
		_interact()

func _enter_roll() -> void:
	facing = roll_dir
	play("roll", true)
	health.set_invulnerable(float(cfg.get("roll_time", 0.32)))
	Game.spawn_vfx("fx_dust", global_position, get_parent())
	Audio.play("roll")

func _state_roll(_delta: float) -> void:
	velocity = roll_dir * float(cfg.get("roll_speed", 170))
	if state_time >= float(cfg.get("roll_time", 0.32)):
		set_state("idle")

func _enter_attack() -> void:
	attack_cd = float(cfg.get("attack_cooldown", 0.3))
	facing = aim
	play("attack", true)
	slash.position = aim * 12.0 + Vector2(0, -6)
	slash.reset()
	slash.monitoring = true
	Game.spawn_vfx("fx_slash", global_position + aim * 10.0 + Vector2(0, -8), get_parent(), aim.angle())
	Audio.play("slash")
	Events.log_event.emit("attack", {"pos": global_position})

func _state_attack(_delta: float) -> void:
	velocity = aim * 30.0 if state_time < 0.08 else Vector2.ZERO
	if state_time > 0.12:
		slash.monitoring = false
	if state_time > float(cfg.get("attack_time", 0.25)):
		set_state("idle")

## Re-read parameters after an item changes them (speed, damage, reach, i-frames, max hp).
func refresh_stats() -> void:
	cfg = Game.player_cfg()
	speed = float(cfg.get("speed", 80))
	slash.damage = int(cfg.get("attack_damage", 1))
	slash.knockback = float(cfg.get("knockback", 140))
	(slash.get_child(0) as CollisionShape2D).shape.radius = float(cfg.get("attack_radius", 12))
	health.invuln_time = float(cfg.get("invuln_time", 0.8))
	health.max_hp = Game.max_hp
	health.hp = Game.hp

func _interact() -> void:
	var best: Node2D = null
	var bd := 22.0
	for n in get_tree().get_nodes_in_group("interactable"):
		var d: float = n.global_position.distance_to(global_position)
		if d < bd:
			bd = d
			best = n
	if best:
		best.interact(self)

func _enter_dead() -> void:
	play("death", true)
	velocity = Vector2.ZERO
	hurtbox.set_deferred("monitorable", false)
	Audio.play("death")

func _state_dead(_delta: float) -> void:
	velocity = Vector2.ZERO
	if state_time > 1.2 and state_time - get_physics_process_delta_time() <= 1.2:
		Events.game_over.emit()
