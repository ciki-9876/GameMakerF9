class_name Enemy
extends Actor
## Data-driven enemy. Row in data/enemies.json: {id, sprite, hp, speed, ai: melee|hopper|flyer, sight,
## attack_range, attack_damage, contact_damage, windup, recover, drops: {coin: [min,max]}}

var id := ""
var cfg := {}
var weapon: Hitbox
var contact: Hitbox
var _hop := 0.0
var _phase := 0.0

func configure(enemy_id: String) -> Enemy:
	id = enemy_id
	return self

func _ready() -> void:
	team = "enemy"
	add_to_group("enemies")
	cfg = Data.row("enemies", id)
	var hs: Array = cfg.get("hurt_size", [10, 12])
	setup_visual(cfg.get("sprite", id), float(cfg.get("body_radius", 4.0)), Vector2(hs[0], hs[1]))
	health.max_hp = int(cfg.get("hp", 3))
	health.hp = health.max_hp
	_phase = Game.rng.randf() * TAU
	if int(cfg.get("contact_damage", 0)) > 0:
		contact = _make_hitbox(int(cfg["contact_damage"]), 6.0, true)
		contact.position = Vector2(0, -6)
	if cfg.get("ai", "melee") == "melee":
		weapon = _make_hitbox(int(cfg.get("attack_damage", 1)), float(cfg.get("weapon_radius", 9.0)), false)
		weapon.monitoring = false
	set_state("idle")

func _make_hitbox(dmg: int, radius: float, cont: bool) -> Hitbox:
	var h := Hitbox.new()
	h.team = "enemy"
	h.damage = dmg
	h.continuous = cont
	h.knockback = 110.0
	var cs := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = radius
	cs.shape = c
	h.add_child(cs)
	add_child(h)
	return h

func _target() -> Node2D:
	var p = Game.player
	if p != null and is_instance_valid(p) and p.state != "dead":
		return p
	return null

func _state_idle(_delta: float) -> void:
	velocity = Vector2.ZERO
	play("idle")
	var t := _target()
	if t and t.global_position.distance_to(global_position) < float(cfg.get("sight", 120)):
		set_state("chase")

func _state_chase(delta: float) -> void:
	var t := _target()
	if t == null:
		set_state("idle")
		return
	var to := t.global_position - global_position
	facing = to.normalized()
	var spd := float(cfg.get("speed", 40))
	match cfg.get("ai", "melee"):
		"hopper":
			_hop -= delta
			if _hop <= 0.0:
				_hop = float(cfg.get("hop_interval", 0.9))
			velocity = facing * spd * 2.4 if _hop > float(cfg.get("hop_interval", 0.9)) - 0.3 else Vector2.ZERO
			play("walk" if velocity.length() > 0 else "idle")
		"flyer":
			_phase += delta * 5.0
			velocity = facing * spd + facing.orthogonal() * sin(_phase) * spd * 0.8
			play("idle")
		_:
			velocity = facing * spd
			play("walk")
			if to.length() < float(cfg.get("attack_range", 18)):
				set_state("windup")

func _enter_windup() -> void:
	play("attack", true)
	sprite.pause()
	sprite.frame = 1

func _state_windup(_delta: float) -> void:
	velocity = Vector2.ZERO
	if state_time > float(cfg.get("windup", 0.4)):
		set_state("strike")

func _enter_strike() -> void:
	sprite.play()
	weapon.position = facing * float(cfg.get("reach", 11.0)) + Vector2(0, -6)
	weapon.reset()
	weapon.monitoring = true
	Audio.play("enemy_swing")

func _state_strike(_delta: float) -> void:
	velocity = facing * 40.0 if state_time < 0.1 else Vector2.ZERO
	if state_time > 0.15:
		weapon.monitoring = false
		set_state("recover")

func _state_recover(_delta: float) -> void:
	velocity = Vector2.ZERO
	if state_time > float(cfg.get("recover", 0.5)):
		set_state("chase")

func _hurt() -> void:
	if state == "windup":
		return   # super-armour during windup: commit to the swing (readable, punishable)
	play("hurt", true)

func _enter_dead() -> void:
	play("death", true)
	velocity = Vector2.ZERO
	hurtbox.set_deferred("monitorable", false)
	if contact:
		contact.set_deferred("monitoring", false)
	if weapon:
		weapon.set_deferred("monitoring", false)
	collision_layer = 0
	Game.stats["kills"] += 1
	Audio.play("enemy_die")
	var drops: Dictionary = cfg.get("drops", {})
	for kind in drops:
		var rng_: Array = drops[kind]
		var n := Game.rng.randi_range(int(rng_[0]), int(rng_[1]))
		for i in n:
			var p := Pickup.new()
			p.kind = kind
			p.position = position + Vector2(Game.rng.randf_range(-8, 8), Game.rng.randf_range(-6, 6))
			get_parent().call_deferred("add_child", p)

func _state_dead(_delta: float) -> void:
	velocity = Vector2.ZERO
	if state_time > 1.5:
		sprite.modulate.a = max(0.0, 1.0 - (state_time - 1.5) * 2.0)
	if state_time > 2.0:
		queue_free()
