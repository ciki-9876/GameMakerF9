extends Node2D
## Draws the cave from the echo field as rock contours only (SYS-ECHO): each lit wall cell gets a 1px line on every
## side that faces a passage, pushed 0-2px into the rock by a wobble that depends on world position (so neighbouring
## cells join up). 4 stepped teal shades (ember palette); the brightest step adds a dimmer inner line. Plus a faint
## ring for each travelling wave. Unlit cave stays black.

const EDGE := [Color("193c3e"), Color("124e89"), Color("0099db"), Color("2ce8f5")]
const RING := Color("2ce8f5")
const SIDES := [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]

var grid: RefCounted
var field: RefCounted

func setup(grid_: RefCounted, field_: RefCounted) -> void:
	grid = grid_
	field = field_

func _process(_delta: float) -> void:
	queue_redraw()

## 0..2 px into the rock at position `along` on a wall line (`line` = the line's world coordinate).
static func wobble(along: int, line: int) -> int:
	var v := 1.0 + 0.6 * sin(along * 0.37 + line * 1.7) + 0.6 * sin(along * 0.13 + line * 0.9)
	return clampi(roundi(v), 0, 2)

func _draw() -> void:
	if field == null:
		return
	var t: int = grid.tile
	var lit: Dictionary = field.lit_cells()
	for c in lit:
		var level: int = clampi(ceili(lit[c] * 4.0), 1, 4) - 1
		for s in SIDES:
			if grid.is_wall(c + s):
				continue
			_edge(c, s, t, EDGE[level], 0)
			if level == 3:
				_edge(c, s, t, EDGE[2], 1)
	for wave in field.waves:
		var k: float = wave["r"] / wave["max_r"]
		draw_arc(wave["origin"], wave["r"], 0.0, TAU, 48, Color(RING, 0.35 * (1.0 - k)), 1.0)

## One wall side: `inward` extra pixels deeper than the wobble (for the inner line).
func _edge(c: Vector2i, s: Vector2i, t: int, col: Color, inward: int) -> void:
	var x0 := c.x * t
	var y0 := c.y * t
	for i in t:
		match s:
			Vector2i(0, -1):   # passage above: line along the top of the cell
				draw_rect(Rect2(x0 + i, y0 + wobble(x0 + i, y0) + inward, 1, 1), col)
			Vector2i(0, 1):
				draw_rect(Rect2(x0 + i, y0 + t - 1 - wobble(x0 + i, y0 + t) - inward, 1, 1), col)
			Vector2i(-1, 0):
				draw_rect(Rect2(x0 + wobble(y0 + i, x0) + inward, y0 + i, 1, 1), col)
			Vector2i(1, 0):
				draw_rect(Rect2(x0 + t - 1 - wobble(y0 + i, x0 + t) - inward, y0 + i, 1, 1), col)
