extends Node2D
## The bat (SYS-FLIGHT): gravity-free 8-way flight on the cave grid, 1px axis steps so it never enters a wall,
## bounces off walls with a small glow, and pings (tap = short, hold past ping_long_hold = long).
## Only two eye glints are drawn; the bat sprite (assets/bat) flashes when it pings. Numbers: data/flight.json, echo.json.

signal pinged(kind: String, wave: Dictionary)
signal bumped(at: Vector2)

const EchoField = preload("res://systems/echo_field.gd")
const EYE := Color("fee761")
const EYE_CHARGED := Color("ffffff")
const CHARGE := Color("0099db")

var grid: RefCounted
var field: RefCounted
var cfg := {}
var vel := Vector2.ZERO
var face := 1.0
var flash := 0.0
var held := false
var hold_time := 0.0
var pings := 0
var bump_timer := 0.0
var bot_move = null   # Vector2 to steer from a bot/demo instead of the keyboard
var frozen := false   # results screen: no flying, no pings
var grace := 0.0      # seconds sleepers cannot catch it (after a respawn)
var _t := 0.0
var _sprite: AnimatedSprite2D

func setup(grid_: RefCounted, field_: RefCounted) -> void:
	grid = grid_
	field = field_
	cfg = EchoField.params("flight")
	position = grid.center_of(grid.start)
	if ResourceLoader.exists("res://assets/bat/bat.tres"):
		_sprite = AnimatedSprite2D.new()
		_sprite.sprite_frames = load("res://assets/bat/bat.tres")
		_sprite.play("idle")
		_sprite.visible = false
		add_child(_sprite)

func half() -> Vector2:
	return Vector2(cfg["hitbox_w"], cfg["hitbox_h"]) * 0.5

func hitbox() -> Rect2:
	return Rect2(position - half(), half() * 2.0)

func respawn(at: Vector2, grace_time: float) -> void:
	position = at
	vel = Vector2.ZERO
	held = false
	hold_time = 0.0
	grace = grace_time

func _physics_process(delta: float) -> void:
	if frozen:
		vel = Vector2.ZERO
		return
	var move: Vector2 = bot_move if bot_move != null else Input.get_vector("move_left", "move_right", "move_up", "move_down")
	if bot_move == null:
		if Input.is_action_just_pressed("ping"):
			press_ping()
		if Input.is_action_just_released("ping"):
			release_ping()
	step(delta, move)

func step(delta: float, move: Vector2) -> void:
	_t += delta
	grace = max(grace - delta, 0.0)
	bump_timer = max(bump_timer - delta, 0.0)
	flash = max(flash - delta / cfg["flash_time"], 0.0)
	if held:
		hold_time += delta
	var speed: float = cfg["fly_speed"]
	vel = vel.move_toward(move.limit_length(1.0) * speed, speed / cfg["fly_accel_time"] * delta)
	if abs(vel.x) > 5.0:
		face = sign(vel.x)
	var hit_x := _move_axis(0, vel.x * delta)
	var hit_y := _move_axis(1, vel.y * delta)
	if hit_x or hit_y:
		var dir := Vector2(sign(vel.x) if hit_x else 0.0, sign(vel.y) if hit_y else 0.0)
		if hit_x:
			vel.x = -dir.x * cfg["bump_knockback"]
		if hit_y:
			vel.y = -dir.y * cfg["bump_knockback"]
		if bump_timer <= 0.0:
			bump_timer = cfg["bump_cooldown"]
			var at := position + dir * (half() + Vector2(1, 1))
			field.bump(at)
			Audio.play("bump")
			bumped.emit(at)
	queue_redraw()

func _move_axis(axis: int, amount: float) -> bool:
	var rest := amount
	while abs(rest) > 0.0001:
		var s: float = clamp(rest, -1.0, 1.0)
		var np := position
		np[axis] += s
		if grid.rect_hits_wall(np - half(), half() * 2.0):
			return true
		position = np
		rest -= s
	return false

func press_ping() -> void:
	held = true
	hold_time = 0.0

func charged() -> bool:
	return held and hold_time >= field.cfg["ping_long_hold"]

func release_ping() -> Dictionary:
	if not held:
		return {}
	var kind := "long" if charged() else "short"
	held = false
	hold_time = 0.0
	return ping_now(kind)

func ping_now(kind: String) -> Dictionary:
	var wave: Dictionary = field.ping(position, kind)
	if wave.is_empty():
		return wave
	pings += 1
	flash = 1.0
	Audio.play("ping_" + kind, 0.03)
	pinged.emit(kind, wave)
	return wave

func _draw() -> void:
	if _sprite:
		_sprite.visible = flash > 0.0
		_sprite.modulate.a = flash
	if held and hold_time > 0.1:
		var k: float = min(hold_time / field.cfg["ping_long_hold"], 1.0)
		draw_arc(Vector2.ZERO, 3.0 + 6.0 * k, 0.0, TAU, 16, Color(CHARGE, 0.25 + 0.35 * k), 1.0)
	var eye := EYE_CHARGED if charged() else Color(EYE, 0.85)
	var o := Vector2(face, 0)
	draw_rect(Rect2(Vector2(-2, -1) + o, Vector2.ONE), eye)
	draw_rect(Rect2(Vector2(1, -1) + o, Vector2.ONE), eye)
