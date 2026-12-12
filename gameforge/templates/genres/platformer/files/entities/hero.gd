extends Node2D
## Platformer hero (SYS-MOVEMENT): moves with PixelBody (Celeste-style run, variable jump, coyote time, jump buffer,
## corner correction), stomps enemies, takes contact damage with knockback and i-frames, dies on spikes or pits and
## respawns at the last lantern. The Level calls tick() at a fixed 60 Hz; bots set `bot_input` (a Callable returning
## {"x": -1|0|1, "jump": bool} once per tick) instead of the keyboard.

signal died()

var body: PixelBody
var sprite: AnimatedSprite2D
var health: Health
var cfg := {}
var facing := 1
var dead := false
var invuln := 0.0
var bot_input = null
var first_tick_of_frame := true
var _prev_jump := false
var _hurt_t := 0.0
var _flash := 0.0
var _dust_cd := 0.0
var _land_t := 0.0             # landing squash frames (land_e / land_w), skipped when already running

func setup(grid: PixelBody.Grid, feet: Vector2i) -> void:
	add_to_group("player")
	cfg = Game.player_cfg()
	body = PixelBody.new(grid, cfg, feet.x, feet.y)
	var name_ := str(cfg.get("sprite", "hero"))
	sprite = AnimatedSprite2D.new()
	sprite.sprite_frames = load("res://assets/%s/%s.tres" % [name_, name_])
	var meta: Variant = Data.load_json("res://assets/%s/%s.json" % [name_, name_])
	sprite.centered = false
	if meta is Dictionary and meta.has("origin"):
		sprite.offset = -Vector2(meta["origin"][0], meta["origin"][1])
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://core/flash.gdshader")
	sprite.material = mat
	sprite.z_index = 5
	add_child(sprite)
	health = Health.new()
	health.max_hp = Game.max_hp
	add_child(health)
	health.hp = Game.hp
	health.changed.connect(func(hp, _m): Game.hp = hp; Events.player_stats_changed.emit())
	Game.player = self
	position = Vector2(body.x, body.y)
	_play("idle")

func _read_input() -> Dictionary:
	if bot_input != null:
		return bot_input.call()
	var ix := int(Input.is_action_pressed("move_right")) - int(Input.is_action_pressed("move_left"))
	var jh := Input.is_action_pressed("jump")
	var jp := first_tick_of_frame and Input.is_action_just_pressed("jump")
	return {"x": ix, "jump": jh, "pressed": jp}

## One fixed 60 Hz tick (called by Level). Returns the PixelBody events.
func tick() -> Array:
	if dead:
		return []
	var i := _read_input()
	var ix: int = i["x"]
	var jh: bool = i["jump"]
	var jp: bool = i.get("pressed", false) or (jh and not _prev_jump)
	_prev_jump = jh
	if _hurt_t > 0.0:            # brief loss of control after a hit, like Shovel Knight's knockback
		_hurt_t -= PixelBody.DT
		ix = 0
		jp = false
	var ev := body.step(ix, jp, jh)
	if ix != 0:
		facing = ix
	if invuln > 0.0:
		invuln -= PixelBody.DT
	_dust_cd -= PixelBody.DT
	_land_t = maxf(0.0, _land_t - PixelBody.DT)
	for e in ev:
		match e:
			"jump":
				Audio.play("jump")
				_dust(Vector2(0, 0))
				sprite.scale = Vector2(0.8, 1.2)
			"land":
				Audio.play("land")
				_dust(Vector2(0, 0))
				sprite.scale = Vector2(1.25, 0.8)
				_land_t = 0.2
	position = Vector2(body.x, body.y)
	sprite.scale = sprite.scale.move_toward(Vector2.ONE, 0.05)
	if body.y > body.grid.h * 16 + 24:
		die("pit")
	elif _on_spikes():
		die("spikes")
	_animate()
	return ev

func _on_spikes() -> bool:
	var r := body.rect()
	for ty in range(r.position.y >> 4, ((r.end.y - 1) >> 4) + 1):
		for tx in range(r.position.x >> 4, ((r.end.x - 1) >> 4) + 1):
			if body.grid.at(tx, ty) == PixelBody.SPIKE and r.intersects(Rect2i(tx * 16 + 2, ty * 16 + 8, 12, 8)):
				return true
	return false

func _animate() -> void:
	if _hurt_t > 0.0:
		_play("hurt")
	elif not body.grounded():
		_play("jump" if body.vy < 0.0 else "fall")
	elif _land_t > 0.0 and absf(body.vx) <= 8.0 and sprite.sprite_frames.has_animation("land_%s" % ("e" if facing > 0 else "w")):
		_play("land")
	elif absf(body.vx) > 8.0:
		_play("run")
	else:
		_play("idle")

func _play(anim: String) -> void:
	var n := "%s_%s" % [anim, "e" if facing > 0 else "w"]
	if sprite.sprite_frames.has_animation(n) and (sprite.animation != n or (not sprite.is_playing() and sprite.sprite_frames.get_animation_loop(n))):
		sprite.play(n)

func _process(delta: float) -> void:
	if _flash > 0.0:
		_flash = max(0.0, _flash - delta)
		(sprite.material as ShaderMaterial).set_shader_parameter("flash", clampf(_flash / 0.1, 0.0, 1.0))
	sprite.modulate.a = 0.35 if (invuln > 0.0 and not dead and int(invuln * 20.0) % 2 == 0) else 1.0

func _dust(off: Vector2) -> void:
	if _dust_cd > 0.0:
		return
	_dust_cd = 0.12
	Game.spawn_vfx("fx_dust", position + off, get_parent(), 0.0, 4)

## Stomp bounce (SYS-COMBAT): holding jump bounces higher.
func stomp_bounce() -> void:
	body.bounce(float(cfg.get("stomp_bounce", 170.0)))
	sprite.scale = Vector2(0.8, 1.2)

## Contact damage from an enemy at `from_x`: 1 heart, knockback away from it, i-frames.
func hurt(amount: int, from_x: float, source: Node = null) -> void:
	if dead or invuln > 0.0:
		return
	if health.damage(amount, source):
		invuln = float(cfg.get("invuln_time", 1.0))
		_hurt_t = 0.2
		_flash = 0.1
		(sprite.material as ShaderMaterial).set_shader_parameter("flash", 1.0)
		var away := 1.0 if position.x >= from_x else -1.0
		body.vx = away * float(cfg.get("knockback", 90.0))
		body.vy = -120.0
		body.var_t = 0.0
		Audio.play("hurt")
		Feel.sparks(get_parent(), position + Vector2(0, -9), Vector2(away, -0.6), "hit")
		Game.stats["damage_taken"] += amount
		if health.hp <= 0:
			die("hurt")

func die(cause: String) -> void:
	if dead:
		return
	dead = true
	Game.stats["deaths"] += 1
	Audio.play("death")
	Feel.add_trauma(0.4)
	Feel.sparks(get_parent(), position + Vector2(0, -9), Vector2.UP, "dead")
	_play("hurt")
	sprite.visible = false
	Events.log_event.emit("death", {"cause": cause, "x": body.x, "y": body.y})
	died.emit()

func respawn(feet: Vector2i) -> void:
	dead = false
	body.x = feet.x
	body.y = feet.y
	body.rx = 0.0
	body.ry = 0.0
	body.vx = 0.0
	body.vy = 0.0
	body.var_t = 0.0
	body.buffer = 0.0
	health.hp = health.max_hp
	Game.hp = health.max_hp
	invuln = 0.6
	_hurt_t = 0.0
	_prev_jump = bot_input == null   # a held jump button must be released first (bots never hold through death)
	sprite.visible = true
	position = Vector2(body.x, body.y)
	Events.player_respawned.emit()
	Events.player_stats_changed.emit()
