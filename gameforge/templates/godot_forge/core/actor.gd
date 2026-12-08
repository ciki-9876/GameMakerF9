class_name Actor
extends CharacterBody2D
## Base for player / enemies / NPCs: directional AnimatedSprite2D (anim names "<anim>_<dir>"),
## Health, Hurtbox, hit flash, knockback, simple string state machine (calls _state_<name>(delta)).

const DIRS8 := ["e", "se", "s", "sw", "w", "nw", "n", "ne"]
const DIRS4 := ["e", "s", "w", "n"]

var sprite: AnimatedSprite2D
var health: Health
var hurtbox: Hurtbox
var team := "enemy"
var facing := Vector2.DOWN
var state := "idle"
var state_time := 0.0
var knock := Vector2.ZERO
var asset_name := ""
var _dirs: Array = ["s"]
var _flash := 0.0

## Build sprite + collision from an asset folder res://assets/<name>/ (sheet .tres + .json with origin)
func setup_visual(name_: String, body_radius := 4.0, hurt_size := Vector2(10, 14)) -> void:
	asset_name = name_
	sprite = AnimatedSprite2D.new()
	sprite.sprite_frames = load("res://assets/%s/%s.tres" % [name_, name_])
	var meta: Variant = Data.load_json("res://assets/%s/%s.json" % [name_, name_])
	sprite.centered = false
	if meta is Dictionary and meta.has("origin"):
		sprite.offset = -Vector2(meta["origin"][0], meta["origin"][1])
		_dirs = meta.get("dirs", ["s"])
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://core/flash.gdshader")
	sprite.material = mat
	add_child(sprite)
	var cs := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = body_radius
	cs.shape = c
	add_child(cs)
	collision_layer = 2
	collision_mask = 1
	hurtbox = Hurtbox.new()
	hurtbox.team = team
	var hs := CollisionShape2D.new()
	var r := RectangleShape2D.new()
	r.size = hurt_size
	hs.shape = r
	hs.position = Vector2(0, -hurt_size.y / 2)
	hurtbox.add_child(hs)
	add_child(hurtbox)
	hurtbox.hit.connect(_on_hit)
	health = Health.new()
	add_child(health)
	health.died.connect(_on_died)

func dir_name(v: Vector2) -> String:
	if v.length() < 0.01:
		v = facing
	if _dirs.size() == 2 and "e" in _dirs and "w" in _dirs:   # side view (platformer sprites): face left or right
		if absf(v.x) < 0.01:
			v = facing
		return "w" if v.x < 0.0 else "e"
	var a := v.angle()
	if _dirs.size() >= 8:
		var j := int(round(a / (PI / 4.0)))
		return DIRS8[(j % 8 + 8) % 8]
	if _dirs.size() >= 4:
		var i := int(round(a / (PI / 2.0)))
		return DIRS4[(i % 4 + 4) % 4]
	return _dirs[0]

func play(anim: String, force := false) -> void:
	if sprite == null:
		return
	var n := "%s_%s" % [anim, dir_name(facing)]
	if not sprite.sprite_frames.has_animation(n):
		n = anim if sprite.sprite_frames.has_animation(anim) else "%s_s" % anim
	if not sprite.sprite_frames.has_animation(n):
		return
	if force or sprite.animation != n:
		sprite.play(n)

func set_state(s: String) -> void:
	if s == state:
		return
	state = s
	state_time = 0.0
	if has_method("_enter_" + s):
		call("_enter_" + s)

func _physics_process(delta: float) -> void:
	state_time += delta
	if has_method("_state_" + state):
		call("_state_" + state, delta)
	velocity += knock
	knock = knock.move_toward(Vector2.ZERO, 900 * delta)
	move_and_slide()
	_update_flash(delta)

## SYS-FEEL: solid white flash that fades out, then (while invulnerable) an alpha blink.
func _update_flash(delta: float) -> void:
	if sprite == null:
		return
	if _flash > 0.0:
		_flash = max(0.0, _flash - delta)
		var ft := float(Data.table("feel").get("flash_time", 0.1))
		set_flash(clampf(_flash / ft, 0.0, 1.0))
	if health and health.invulnerable and _flash <= 0.0 and team == "player" and state != "roll":
		sprite.modulate.a = 0.35 if int(health._t * 20.0) % 2 == 0 else 1.0
	elif sprite.modulate.a < 1.0 and state != "dead":
		sprite.modulate.a = 1.0

func set_flash(v: float) -> void:
	if sprite and sprite.material:
		(sprite.material as ShaderMaterial).set_shader_parameter("flash", v)

func _on_hit(hb: Area2D) -> void:
	if state == "dead":
		return
	if health.damage(hb.damage, hb.get_parent()):
		_flash = float(Data.table("feel").get("flash_time", 0.1))
		set_flash(1.0)
		var dir := (global_position - hb.global_position).normalized()
		knock = dir * hb.knockback
		Game.spawn_vfx("fx_hit", global_position + Vector2(0, -8), get_parent())
		Feel.squash(sprite, dir)
		Feel.sparks(get_parent(), global_position + Vector2(0, -7), dir, "dead" if health.hp <= 0 else "hit")
		Audio.play("hit")
		_hurt()

func _hurt() -> void:
	pass

func _on_died() -> void:
	set_state("dead")
	Events.actor_died.emit(self)
