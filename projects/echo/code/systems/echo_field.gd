extends RefCounted
## Sound waves and wall glow (SYS-ECHO). A ping spreads along the cave's air cells at ping_speed; every wall next to
## air the wave front has passed lights up, then fades by 1/glow_fade_time per second down to its steady level
## (lit crystals keep nearby walls faintly lit). Numbers: data/echo.json.

var grid: RefCounted
var cfg := {}
var glow := {}        # Vector2i wall cell -> 0..1, fading
var steady := {}      # Vector2i wall cell -> minimum glow that never fades
var waves: Array = [] # {id, origin, r, max_r, kind, intensity, air, hits, idx, done, heard_by}
var since_ping := INF
var _next_id := 0

static func params(table: String) -> Dictionary:
	var out := {}
	var t: Dictionary = Data.table(table)
	for k in t:
		out[k] = float(t[k].get("value", 0.0))
	return out

func setup(grid_: RefCounted, cfg_: Dictionary = {}) -> void:
	grid = grid_
	cfg = cfg_ if not cfg_.is_empty() else params("echo")

func can_ping() -> bool:
	return since_ping >= cfg["ping_cooldown"]

## kind: "short" | "long". Returns the wave, or {} when still cooling down.
func ping(origin: Vector2, kind: String) -> Dictionary:
	if not can_ping():
		return {}
	since_ping = 0.0
	var long := kind == "long"
	var max_r: float = cfg["ping_long_radius"] if long else cfg["ping_short_radius"]
	var air: Dictionary = grid.air_distances(origin, max_r)
	_next_id += 1
	var wave := {"id": _next_id, "origin": origin, "r": 0.0, "max_r": max_r, "kind": kind,
		"intensity": cfg["glow_long"] if long else cfg["glow_short"],
		"air": air, "hits": grid.wall_hits(air, max_r, origin), "idx": 0, "done": false, "heard_by": {}}
	waves.append(wave)
	return wave

## True if the wave front has already passed this point (things there heard the ping).
func heard(wave: Dictionary, p: Vector2) -> bool:
	var c: Vector2i = grid.cell_of(p)
	return wave["air"].has(c) and wave["air"][c] <= wave["r"]

## First time this listener (any key) hears this wave: true once, then false.
func hears_first(wave: Dictionary, key: Variant, p: Vector2) -> bool:
	if wave["heard_by"].has(key) or not heard(wave, p):
		return false
	wave["heard_by"][key] = true
	return true

func _light_around(p: Vector2, r: float, v: float, into: Dictionary) -> void:
	var a: Vector2i = grid.cell_of(p - Vector2(r, r))
	var b: Vector2i = grid.cell_of(p + Vector2(r, r))
	for y in range(a.y, b.y + 1):
		for x in range(a.x, b.x + 1):
			var c := Vector2i(x, y)
			if not grid.is_wall(c):
				continue
			var rect := Rect2(Vector2(c) * grid.tile, Vector2(grid.tile, grid.tile))
			if p.clamp(rect.position, rect.end).distance_to(p) <= r:
				into[c] = max(into.get(c, 0.0), v)

func bump(p: Vector2) -> void:
	_light_around(p, cfg["bump_glow_radius"], cfg["bump_glow"], glow)

## Walls within r of p never fade below v (a lit crystal).
func add_steady(p: Vector2, r: float, v: float) -> void:
	_light_around(p, r, v, steady)

## Advances waves and fades glow. A wave that reaches its full radius stays in the list for this frame (so
## listeners at the very edge still hear it) and is dropped on the next update.
func update(delta: float) -> void:
	waves = waves.filter(func(wv): return not wv["done"])
	since_ping += delta
	var fade: float = delta / cfg["glow_fade_time"]
	for c in glow.keys():
		var v: float = glow[c] - fade
		if v <= 0.0:
			glow.erase(c)
		else:
			glow[c] = v
	for wave in waves:
		wave["r"] = min(wave["r"] + cfg["ping_speed"] * delta, wave["max_r"])
		var hits: Array = wave["hits"]
		while wave["idx"] < hits.size() and hits[wave["idx"]][0] <= wave["r"]:
			var c: Vector2i = hits[wave["idx"]][1]
			glow[c] = max(glow.get(c, 0.0), wave["intensity"])
			wave["idx"] += 1
		wave["done"] = wave["r"] >= wave["max_r"]

func glow_at(c: Vector2i) -> float:
	return max(glow.get(c, 0.0), steady.get(c, 0.0))

## Every wall cell with any light, for drawing.
func lit_cells() -> Dictionary:
	var out := steady.duplicate()
	for c in glow:
		out[c] = max(out.get(c, 0.0), glow[c])
	return out
