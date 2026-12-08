extends Node2D
## A sleeper (SYS-SLEEPERS): sleeps on its map cell; a ping that reaches it wakes it and sends it along the passages
## toward where the sound came from (not toward the bat). awake_time without new sound and it sleeps where it is.
## Unseen unless a wave passes it; awake ones stay faintly visible. Numbers: data/sleepers.json.

signal woke(sleeper: Node2D)

var kind := "moth"
var cfg := {}
var grid: RefCounted
var home := Vector2.ZERO
var awake := false
var awake_timer := 0.0
var target := Vector2.ZERO
var seen := 0.0
var fade_time := 2.5
var _flow := {}
var _next := Vector2.ZERO
var _sprite: AnimatedSprite2D

func setup(kind_: String, grid_: RefCounted, cell: Vector2i, fade_time_: float) -> void:
	kind = kind_
	grid = grid_
	fade_time = fade_time_
	cfg = Data.row("sleepers", kind)
	home = grid.center_of(cell)
	position = home
	var path := "res://assets/%s/%s.tres" % [kind, kind]
	if ResourceLoader.exists(path):
		_sprite = AnimatedSprite2D.new()
		_sprite.sprite_frames = load(path)
		add_child(_sprite)
	_show()

func reset() -> void:
	position = home
	awake = false
	awake_timer = 0.0
	seen = 0.0
	_flow = {}
	_show()

## Heard a sound from `from`. Returns true if this woke it up (it was asleep).
func hear(from: Vector2) -> bool:
	var was_asleep := not awake
	awake = true
	awake_timer = float(cfg.get("awake_time", 6))
	seen = 1.0
	if target != from or _flow.is_empty():
		target = from
		_flow = grid.air_distances(target, 100000.0)
	_next = position
	if was_asleep:
		Audio.play("wake_" + kind)
		woke.emit(self)
	_show()
	return was_asleep

func bump_wakes(at: Vector2) -> bool:
	var r := float(cfg.get("bump_wake_radius", 0))
	if r <= 0.0:
		return false
	return grid.air_distances(at, r).has(grid.cell_of(position))

func step(delta: float) -> void:
	seen = max(seen - delta / fade_time, 0.0)
	if not awake:
		_show()
		return
	awake_timer -= delta
	if awake_timer <= 0.0:
		awake = false
		_show()
		return
	var speed := float(cfg.get("speed", 48))
	var c: Vector2i = grid.cell_of(position)
	var goal: Vector2
	if c == grid.cell_of(target):
		goal = target
	else:
		if position.distance_to(_next) < 0.5:
			_next = grid.center_of(grid.step_toward(_flow, c))
		goal = _next
	var dv := goal - position
	if dv.length() > 0.01:
		position += dv.limit_length(speed * delta)
		if _sprite and abs(dv.x) > 0.1:
			_sprite.flip_h = dv.x < 0.0
	_show()

## Path distance left to the sound it is chasing (for tests and bots).
func distance_to_target() -> float:
	return _flow.get(grid.cell_of(position), INF)

func touches(rect: Rect2) -> bool:
	return awake and position.clamp(rect.position, rect.end).distance_to(position) < float(cfg.get("touch_radius", 6))

func alpha() -> float:
	return max(seen, float(cfg.get("awake_alpha", 0.35))) if awake else seen

func _show() -> void:
	if _sprite == null:
		return
	var anim := ("fly" if kind == "moth" else "crawl") if awake else "sleep"
	if _sprite.animation != anim:
		_sprite.play(anim)
	_sprite.modulate.a = alpha()
	visible = alpha() > 0.0
