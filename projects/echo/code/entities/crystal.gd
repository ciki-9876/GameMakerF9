extends Node2D
## Echo crystal (SYS-CRYSTAL-EXIT): a wave lights it for good, it becomes a checkpoint and keeps nearby walls faintly
## lit. Unlit it only shows while a wave's glow lasts; lit it breathes a soft ring. Numbers: data/crystal_exit.json.

const RING := Color("2ce8f5")

var cell := Vector2i.ZERO
var lit := false
var seen := 0.0
var fade_time := 2.5
var _t := 0.0
var _sprite: AnimatedSprite2D

func setup(grid: RefCounted, cell_: Vector2i, fade_time_: float) -> void:
	cell = cell_
	fade_time = fade_time_
	position = grid.center_of(cell)
	if ResourceLoader.exists("res://assets/crystal/crystal.tres"):
		_sprite = AnimatedSprite2D.new()
		_sprite.sprite_frames = load("res://assets/crystal/crystal.tres")
		_sprite.position = Vector2(0, -1)
		add_child(_sprite)
	_show()

## A wave reached it. Returns true the first time (it lights up).
func hear(field: RefCounted, cfg: Dictionary) -> bool:
	seen = 1.0
	if lit:
		return false
	lit = true
	field.add_steady(position, cfg["crystal_light_radius"], cfg["crystal_glow"])
	Audio.play("crystal", 0.0)
	return true

func step(delta: float) -> void:
	_t += delta
	seen = max(seen - delta / fade_time, 0.0)
	_show()

func _show() -> void:
	var a := 1.0 if lit else seen
	if _sprite:
		_sprite.modulate.a = a
	visible = a > 0.0
	queue_redraw()

func _draw() -> void:
	if lit:
		var k := 0.5 + 0.5 * sin(_t * 2.0)
		draw_arc(Vector2.ZERO, 10.0 + 2.0 * k, 0.0, TAU, 24, Color(RING, 0.15 + 0.15 * k), 1.0)
