extends Node
## Game feel (SYS-FEEL): hit-stop, trauma screen shake, room-clear slow motion. Listens to the event bus only;
## tuning comes from data/feel.json. Time effects restore whatever Engine.time_scale was before (tests run at 4x).

var trauma := 0.0
var _base_scale := -1.0      ## time scale to restore; -1 when no effect is active
var _until := 0              ## real-time msec when the current time effect ends
var _scale := 1.0            ## multiplier of the current time effect
var _noise_t := 0.0

func cfg() -> Dictionary:
	return Data.table("feel")

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Events.damage_dealt.connect(_on_damage)
	Events.actor_died.connect(_on_died)
	Events.room_cleared.connect(func(_r): slowmo(float(cfg().get("clear_slowmo_scale", 0.3)), float(cfg().get("clear_slowmo_time", 0.4))))

func _is_boss(a: Node) -> bool:
	return a != null and "cfg" in a and float(a.cfg.get("hp", 0)) >= float(cfg().get("boss_hp", 8))

func _on_damage(target: Node, _amount: int, _source: Node) -> void:
	var ev := "player_hurt" if target != null and target.is_in_group("player") else "enemy_hit"
	event(ev)

func _on_died(actor: Node) -> void:
	if actor != null and actor.is_in_group("player"):
		return
	event("boss_kill" if _is_boss(actor) else "kill")

## Fire one feel event by name (keys of feel.stop / feel.trauma).
func event(name_: String) -> void:
	var c := cfg()
	hitstop(float(c.get("stop", {}).get(name_, 0.0)))
	add_trauma(float(c.get("trauma", {}).get(name_, 0.0)))

func hitstop(seconds: float) -> void:
	slowmo(float(cfg().get("stop_scale", 0.05)), seconds)

## Slow time to `scale` for `seconds` of real time. Overlaps keep the slower scale and the later end.
func slowmo(scale: float, seconds: float, now_ms := -1) -> void:
	if seconds <= 0.0 or get_tree() == null or get_tree().paused:
		return
	var now := Time.get_ticks_msec() if now_ms < 0 else now_ms
	if _base_scale < 0.0:
		_base_scale = Engine.time_scale
		_scale = scale
	else:
		_scale = min(_scale, scale)
	_until = max(_until, now + int(seconds * 1000.0))
	Engine.time_scale = _base_scale * _scale

func add_trauma(t: float) -> void:
	trauma = clampf(trauma + t, 0.0, 1.0)

## Camera offset for the current trauma (whole pixels); zero when shake is off in settings.
func shake_offset() -> Vector2:
	if not Settings.get_value("shake") or trauma <= 0.0:
		return Vector2.ZERO
	var m := float(cfg().get("shake_max_px", 5)) * trauma * trauma
	return Vector2(round(sin(_noise_t * 47.0) * cos(_noise_t * 13.0) * m), round(cos(_noise_t * 41.0) * sin(_noise_t * 17.0) * m))

func tick(delta_real: float, now_ms := -1) -> void:
	var now := Time.get_ticks_msec() if now_ms < 0 else now_ms
	if _base_scale >= 0.0 and now >= _until:
		Engine.time_scale = _base_scale
		_base_scale = -1.0
		_scale = 1.0
	trauma = max(0.0, trauma - float(cfg().get("trauma_decay", 1.8)) * delta_real)
	_noise_t += delta_real
	var cam := get_viewport().get_camera_2d() if get_viewport() else null
	if cam:
		cam.offset = shake_offset()

func _process(delta: float) -> void:
	tick(delta / max(Engine.time_scale, 0.001))

## Squash & stretch on impact (SYS-FEEL): flatten along the hit direction, spring back.
func squash(sprite: Node2D, dir: Vector2) -> void:
	if sprite == null or not is_instance_valid(sprite):
		return
	var a := float(cfg().get("squash", 0.3))
	var horiz: float = abs(dir.x) >= abs(dir.y)
	sprite.scale = Vector2(1.0 - a * 0.6, 1.0 + a) if horiz else Vector2(1.0 + a, 1.0 - a * 0.6)
	var tw := sprite.create_tween()
	tw.tween_property(sprite, "scale", Vector2.ONE, float(cfg().get("squash_time", 0.14))) \
		.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

## Directional spark burst (Hades / Dead Cells): square pixels fly away from the attacker along `dir`.
func sparks(parent: Node, pos: Vector2, dir: Vector2, kind := "hit") -> CPUParticles2D:
	if parent == null:
		return null
	var c: Dictionary = cfg().get("sparks", {})
	var p := CPUParticles2D.new()
	p.one_shot = true
	p.explosiveness = 1.0
	p.amount = int(c.get(kind, 6))
	p.lifetime = float(c.get("lifetime", 0.28))
	p.direction = dir if dir.length() > 0.01 else Vector2.UP
	p.spread = float(c.get("spread", 32.0)) * (2.0 if kind == "dead" else 1.0)
	p.initial_velocity_min = float(c.get("speed", [60, 120])[0])
	p.initial_velocity_max = float(c.get("speed", [60, 120])[1])
	p.damping_min = 180.0
	p.damping_max = 260.0
	p.gravity = Vector2(0, 90)
	p.scale_amount_min = 1.0
	p.scale_amount_max = 2.0
	var g := Gradient.new()
	g.set_color(0, Color(c.get("color_hot", "#ffffff")))
	g.add_point(0.35, Color(c.get("color_mid", "#feae34")))
	g.set_color(g.get_point_count() - 1, Color(c.get("color_end", "#a22633")))
	p.color_ramp = g
	p.position = pos
	p.z_index = 6
	p.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	parent.add_child(p)
	p.emitting = true
	p.finished.connect(p.queue_free)
	return p

## Reset any active effect (scene changes, tests).
func clear() -> void:
	if _base_scale >= 0.0:
		Engine.time_scale = _base_scale
	_base_scale = -1.0
	_scale = 1.0
	trauma = 0.0
