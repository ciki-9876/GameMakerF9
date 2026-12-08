extends Node2D
## Checkpoint lantern (SYS-CHECKPOINT) or the goal shrine: plays "off", then "on" once touched.
## Lanterns become the respawn point and refill hearts; the shrine ends the level.

var tile := Vector2i.ZERO
var lit := false
var is_goal := false
var spr: AnimatedSprite2D

func setup(tile_: Vector2i, goal := false) -> void:
	tile = tile_
	is_goal = goal
	var name_ := "shrine" if goal else "lantern"
	position = Vector2(tile.x * 16 + 8, (tile.y + 1) * 16)
	spr = AnimatedSprite2D.new()
	spr.sprite_frames = load("res://assets/%s/%s.tres" % [name_, name_])
	var meta: Variant = Data.load_json("res://assets/%s/%s.json" % [name_, name_])
	spr.centered = false
	if meta is Dictionary and meta.has("origin"):
		spr.offset = -Vector2(meta["origin"][0], meta["origin"][1])
	spr.z_index = 2
	add_child(spr)
	spr.play("off")

## Feet position the hero respawns at.
func feet() -> Vector2i:
	return Vector2i(tile.x * 16 + 8, (tile.y + 1) * 16)

func rect() -> Rect2i:
	return Rect2i(tile.x * 16, tile.y * 16 - 16, 16, 32)

func light() -> bool:
	if lit:
		return false
	lit = true
	spr.play("on")
	Game.spawn_vfx("fx_sparkle", position + Vector2(0, -20), get_parent(), 0.0, 6)
	return true
