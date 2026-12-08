extends RefCounted
## Cave map as a 16px grid built from a text layout (data/caves.json "map", legend in LVL-CAVES: "#" wall, "." air,
## "S" start, "E" exit, "C" crystal, "m"/"n" sleepers). Short rows are padded with wall; anything outside the map is
## wall. Path distances (for sound and sleepers) go through air cells only, 8 directions, never cutting a corner.

const TILE := 16
const DIRS := [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1),
	Vector2i(1, 1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(-1, -1)]
const SLEEPER_KINDS := {"m": "moth", "n": "newt"}

var tile := TILE
var w := 0
var h := 0
var start := Vector2i(1, 1)
var exit_cell := Vector2i(-1, -1)
var crystals: Array[Vector2i] = []
var sleepers: Array = []   # [{"kind": "moth", "cell": Vector2i}]
var _wall: PackedByteArray = PackedByteArray()

static func from_cave(cave_id: String) -> RefCounted:
	var g = load("res://systems/cave_grid.gd").new()
	g.parse(Data.value("caves", cave_id, "map", []))
	return g

func parse(rows: Array) -> void:
	h = rows.size()
	w = 0
	for r in rows:
		w = max(w, str(r).length())
	_wall.resize(w * h)
	_wall.fill(1)
	for y in h:
		var line := str(rows[y])
		for x in line.length():
			var ch := line[x]
			if ch != "#":
				_wall[y * w + x] = 0
			var c := Vector2i(x, y)
			match ch:
				"S": start = c
				"E": exit_cell = c
				"C": crystals.append(c)
				"m", "n": sleepers.append({"kind": SLEEPER_KINDS[ch], "cell": c})

func is_wall(c: Vector2i) -> bool:
	if c.x < 0 or c.y < 0 or c.x >= w or c.y >= h:
		return true
	return _wall[c.y * w + c.x] == 1

func cell_of(p: Vector2) -> Vector2i:
	return Vector2i(floori(p.x / TILE), floori(p.y / TILE))

func center_of(c: Vector2i) -> Vector2:
	return Vector2(c) * TILE + Vector2(TILE, TILE) * 0.5

func size_px() -> Vector2:
	return Vector2(w, h) * TILE

## True if any wall cell overlaps the rectangle (top-left p, size s).
func rect_hits_wall(p: Vector2, s: Vector2) -> bool:
	var a := cell_of(p)
	var b := cell_of(p + s - Vector2(0.001, 0.001))
	for y in range(a.y, b.y + 1):
		for x in range(a.x, b.x + 1):
			if is_wall(Vector2i(x, y)):
				return true
	return false

## Path distance (px) from point p to every air cell within max_dist. Dijkstra over air cells.
func air_distances(p: Vector2, max_dist: float) -> Dictionary:
	var dist := {}
	var origin := cell_of(p)
	if is_wall(origin):
		return dist
	dist[origin] = p.distance_to(center_of(origin))
	var open: Array = [origin]
	while not open.is_empty():
		var bi := 0
		for i in open.size():
			if dist[open[i]] < dist[open[bi]]:
				bi = i
		var c: Vector2i = open[bi]
		open.remove_at(bi)
		for d in DIRS:
			var n: Vector2i = c + d
			if is_wall(n):
				continue
			if d.x != 0 and d.y != 0 and (is_wall(c + Vector2i(d.x, 0)) or is_wall(c + Vector2i(0, d.y))):
				continue
			var nd: float = dist[c] + (TILE * 1.41421 if d.x != 0 and d.y != 0 else float(TILE))
			if nd > max_dist or nd >= dist.get(n, INF):
				continue
			if not dist.has(n):
				open.append(n)
			dist[n] = nd
	return dist

## Next cell on the way down a distance field (from air_distances of the goal); the cell itself when already there
## or when the goal cannot be reached from here.
func step_toward(dist: Dictionary, c: Vector2i) -> Vector2i:
	var best := c
	var best_d: float = dist.get(c, INF)
	for d in DIRS:
		var n: Vector2i = c + d
		if not dist.has(n):
			continue
		if d.x != 0 and d.y != 0 and (is_wall(c + Vector2i(d.x, 0)) or is_wall(c + Vector2i(0, d.y))):
			continue
		if dist[n] < best_d:
			best = n
			best_d = dist[n]
	return best

## Wall cells reached from those air distances: each wall next to (4 directions) a reached air cell. Its distance is
## the larger of the straight line from origin to the wall's face and the air path minus half a tile, so a wall
## lights when the drawn ring touches it but sound still has to go round corners. Returns [[dist, cell], ...] sorted.
func wall_hits(air: Dictionary, max_dist: float, origin: Vector2) -> Array:
	var best := {}
	for c in air:
		for i in 4:
			var n: Vector2i = c + DIRS[i]
			if is_wall(n):
				var face := origin.clamp(Vector2(n) * TILE, Vector2(n + Vector2i.ONE) * TILE)
				var d: float = max(origin.distance_to(face), air[c] - TILE * 0.5)
				if d <= max_dist and d < best.get(n, INF):
					best[n] = d
	var out: Array = []
	for n in best:
		out.append([best[n], n])
	out.sort_custom(func(a, b): return a[0] < b[0])
	return out
