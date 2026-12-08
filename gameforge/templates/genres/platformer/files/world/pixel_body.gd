class_name PixelBody
extends RefCounted
## Celeste/TowerFall-style mover: integer pixel position + sub-pixel remainder, moved one pixel at a time against a
## 16 px tile grid, stepped at a fixed 60 Hz (SYS-MOVEMENT). forge/platformer.py runs the same arithmetic in the same
## order to plan routes and check levels, so a route planned there replays exactly here. Keep the two in sync;
## tests/test_movement.gd compares this jump with data/movement.json written by the Python side.

const DT := 1.0 / 60.0
const EMPTY := 0
const SOLID := 1
const ONEWAY := 2
const SPIKE := 3

## Tile grid of a level: "#" ground, "=" one-way platform, "^" spikes, anything else empty.
class Grid:
	var w := 0
	var h := 0
	var cells := PackedByteArray()

	func _init(layout: Array) -> void:
		h = layout.size()
		for r in layout:
			w = maxi(w, (r as String).length())
		cells.resize(w * h)
		for y in h:
			var row: String = layout[y]
			for x in w:
				var c := row[x] if x < row.length() else "."
				cells[y * w + x] = SOLID if c == "#" else (ONEWAY if c == "=" else (SPIKE if c == "^" else EMPTY))

	## Side walls are solid, the sky above is open, below the map is a pit.
	func at(tx: int, ty: int) -> int:
		if tx < 0 or tx >= w:
			return SOLID
		if ty < 0 or ty >= h:
			return EMPTY
		return cells[ty * w + tx]

var grid: Grid
var P: Dictionary          ## movement numbers (data/player.json row "player")
var x := 0                 ## feet: centre x
var y := 0                 ## feet: bottom y (the pixel row just below the body)
var rx := 0.0
var ry := 0.0
var vx := 0.0
var vy := 0.0
var w := 10
var h := 18
var coyote := 0.0
var buffer := 0.0
var var_t := 0.0
var var_speed := 0.0

func _init(grid_: Grid, params: Dictionary, x_: int, y_: int) -> void:
	grid = grid_
	P = params
	x = x_
	y = y_
	w = int(P.get("body_w", 10))
	h = int(P.get("body_h", 18))

func rect() -> Rect2i:
	return Rect2i(x - w / 2, y - h, w, h)

func solid_at(px: int, py: int) -> bool:
	var l := px - w / 2
	for ty in range((py - h) >> 4, ((py - 1) >> 4) + 1):
		for tx in range(l >> 4, ((l + w - 1) >> 4) + 1):
			if grid.at(tx, ty) == SOLID:
				return true
	return false

## A one-way platform's top surface is exactly at feet height py.
func oneway_at(px: int, py: int) -> bool:
	if py & 15:
		return false
	var ty := py >> 4
	var l := px - w / 2
	for tx in range(l >> 4, ((l + w - 1) >> 4) + 1):
		if grid.at(tx, ty) == ONEWAY:
			return true
	return false

func grounded() -> bool:
	return vy >= 0.0 and (solid_at(x, y + 1) or oneway_at(x, y))

func move_x(amount: float) -> bool:
	rx += amount
	var m := roundi(rx)
	if m == 0:
		return false
	rx -= m
	var s := 1 if m > 0 else -1
	while m != 0:
		if solid_at(x + s, y):
			rx = 0.0
			return true
		x += s
		m -= s
	return false

## 1 = stopped by the floor, -1 = by the ceiling, 0 = moved freely. Upward moves get Celeste's corner correction.
func move_y(amount: float, cc: int) -> int:
	ry += amount
	var m := roundi(ry)
	if m == 0:
		return 0
	ry -= m
	if m > 0:
		while m != 0:
			if solid_at(x, y + 1) or oneway_at(x, y):
				ry = 0.0
				return 1
			y += 1
			m -= 1
		return 0
	while m != 0:
		if not solid_at(x, y - 1):
			y -= 1
			m += 1
			continue
		var moved := false
		var dirs: Array = [-1] if vx < 0.0 else ([1] if vx > 0.0 else [-1, 1])
		for d in dirs:
			for i in range(1, cc + 1):
				if not solid_at(x + d * i, y - 1):
					x += d * i
					y -= 1
					m += 1
					moved = true
					break
			if moved:
				break
		if not moved:
			ry = 0.0
			return -1
	return 0

## One 60 Hz tick of the controller. ix: -1/0/1; returns events ("jump", "land", "bonk").
func step(ix: int, jump_pressed: bool, jump_held: bool) -> Array:
	var ev := []
	var ground := grounded()
	if ground:
		coyote = float(P["coyote_time"])
	elif coyote > 0.0:
		coyote -= DT
	if jump_pressed:
		buffer = float(P["jump_buffer"])
	elif buffer > 0.0:
		buffer -= DT
	if var_t > 0.0:
		var_t -= DT
	var mult := 1.0 if ground else float(P["air_mult"])
	var mx := float(P["run_speed"])
	if absf(vx) > mx and ix != 0 and (vx > 0.0) == (ix > 0):
		vx = move_toward(vx, mx * ix, float(P["run_reduce"]) * mult * DT)
	else:
		vx = move_toward(vx, mx * ix, float(P["run_accel"]) * mult * DT)
	if not ground:
		var gm := 0.5 if (absf(vy) < float(P["half_grav_threshold"]) and jump_held) else 1.0
		vy = move_toward(vy, float(P["max_fall"]), float(P["gravity"]) * gm * DT)
	if var_t > 0.0:
		if jump_held:
			vy = minf(vy, var_speed)
		else:
			var_t = 0.0
	if buffer > 0.0 and coyote > 0.0:
		buffer = 0.0
		coyote = 0.0
		vx += float(P["jump_h_boost"]) * ix
		vy = -float(P["jump_speed"])
		var_speed = vy
		var_t = float(P["var_jump_time"])
		ev.append("jump")
	if move_x(vx * DT):
		vx = 0.0
	var r := move_y(vy * DT, int(P["corner_correction"]))
	if r == 1:
		vy = 0.0
	elif r == -1:
		vy = 0.0
		var_t = 0.0
		ev.append("bonk")
	if not ground and vy >= 0.0 and grounded():
		vy = 0.0
		ev.append("land")
	return ev

## Bounce off an enemy's head (stomp): like a jump, so holding the button bounces higher.
func bounce(speed: float) -> void:
	vy = -speed
	var_speed = vy
	var_t = float(P["var_jump_time"])
	coyote = 0.0
	buffer = 0.0

## Which column the body stands on ("tx,ty" of the ground tile), "" when airborne. Same rule as Level.node_of.
func node_key() -> String:
	var ty := y >> 4
	var tx := x >> 4
	if grid.at(tx, ty) == SOLID or grid.at(tx, ty) == ONEWAY:
		return "%d,%d" % [tx, ty]
	var l := x - w / 2
	for c in [l >> 4, (l + w - 1) >> 4]:
		if c >= 0 and c < grid.w and (grid.at(c, ty) == SOLID or grid.at(c, ty) == ONEWAY):
			return "%d,%d" % [c, ty]
	return ""
