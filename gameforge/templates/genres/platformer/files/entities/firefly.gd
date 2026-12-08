extends Node2D
## Collectible firefly (SYS-COLLECT): hovers in place, collected on touch, counts toward the level's total.

var tile := Vector2i.ZERO
var taken := false
var spr: AnimatedSprite2D

func setup(tile_: Vector2i) -> void:
	tile = tile_
	position = Vector2(tile.x * 16 + 8, tile.y * 16 + 8)
	spr = AnimatedSprite2D.new()
	spr.sprite_frames = load("res://assets/firefly/firefly.tres")
	spr.z_index = 3
	add_child(spr)
	spr.play("default")
	spr.frame = (tile.x * 7 + tile.y * 3) % 6

func rect() -> Rect2i:
	return Rect2i(tile.x * 16 + 3, tile.y * 16 + 3, 10, 10)

func collect() -> void:
	if taken:
		return
	taken = true
	Game.add_coins(1)
	Audio.play("coin")
	Game.spawn_vfx("fx_sparkle", position, get_parent(), 0.0, 6)
	Events.pickup_collected.emit("firefly", 1)
	queue_free()
