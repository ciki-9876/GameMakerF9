class_name Level
extends Node2D
## Builds a side-view level from a layout (LEVEL-PLATFORM doc -> data/levels.json) and runs it at a fixed 60 Hz:
## autotiled terrain (4-bit neighbour mask, art from forge side_kit), one-way planks, spikes, parallax sky,
## decorations, hero, enemies, fireflies, lanterns (checkpoints) and the goal shrine. One tick = hero, enemies,
## then touches (stomps, hits, pickups, lanterns, goal) — the same order the route planner assumes.
## Legend: # ground, = one-way, ^ spikes, o firefly, P start, C lantern, G shrine; letters in "legend" are enemies
## ({"w": "slime"}) or NPCs ({"K": {"npc": "elder", "dialogue": "elder_intro"}}).

signal completed()

const DT := PixelBody.DT
var data := {}
var index := 0
var grid: PixelBody.Grid
var hero: Node2D
var critters: Array = []
var fireflies: Array = []
var lanterns: Array = []
var npcs: Array = []
var goal: Node2D
var cam: Camera2D
var kit := "meadow_kit"
var ticks := 0
var done := false
var paused_sim := false
var _acc := 0.0
var _respawn_in := -1
var _layer_map: TileMapLayer

func build(lv: Dictionary, i: int) -> void:
	data = lv
	index = i
	var lay: Array = lv["layout"]
	grid = PixelBody.Grid.new(lay)
	kit = str(lv.get("kit", Data.project().get("side_kit", "meadow_kit")))
	_parallax()
	_tiles()
	_decor()
	var legend: Dictionary = lv.get("legend", {})
	var start := Vector2i(2, 2)
	for ty in lay.size():
		var row: String = lay[ty]
		for tx in row.length():
			var c := row[tx]
			match c:
				"P":
					start = Vector2i(tx, ty)
				"o":
					var f: Node2D = load("res://entities/firefly.gd").new()
					add_child(f)
					f.setup(Vector2i(tx, ty))
					fireflies.append(f)
				"C", "G":
					var l: Node2D = load("res://entities/lantern.gd").new()
					add_child(l)
					l.setup(Vector2i(tx, ty), c == "G")
					if c == "G":
						goal = l
					else:
						lanterns.append(l)
				_:
					if legend.has(c):
						_spawn_legend(legend[c], tx, ty)
	hero = load("res://entities/hero.gd").new()
	add_child(hero)
	var feet := _ground_below(start)
	hero.setup(grid, feet)
	hero.died.connect(func(): _respawn_in = 45)
	Game.checkpoint = feet
	Game.level_fireflies = fireflies.size()
	cam = Camera2D.new()
	cam.limit_left = 0
	cam.limit_top = 0
	cam.limit_right = grid.w * 16
	cam.limit_bottom = grid.h * 16
	add_child(cam)
	cam.position = _cam_target()
	if is_inside_tree():
		cam.make_current()
	_weather()

func _weather() -> void:
	var meta: Variant = Data.load_json("res://assets/%s/side_kit.json" % kit)
	var kind := str(meta.get("weather", "")) if meta is Dictionary else ""
	if kind == "":
		return
	var w: CanvasLayer = load("res://world/weather.gd").new()
	add_child(w)
	w.setup(kind, cam)

func _spawn_legend(v: Variant, tx: int, ty: int) -> void:
	if v is Dictionary and v.has("npc"):
		var n := AnimatedSprite2D.new()
		n.sprite_frames = load("res://assets/%s/%s.tres" % [v["npc"], v["npc"]])
		var meta: Variant = Data.load_json("res://assets/%s/%s.json" % [v["npc"], v["npc"]])
		n.centered = false
		n.offset = -Vector2(meta["origin"][0], meta["origin"][1])
		n.position = Vector2(_ground_below(Vector2i(tx, ty)))
		n.z_index = 3
		add_child(n)
		n.play("idle_w" if n.sprite_frames.has_animation("idle_w") else "idle")
		npcs.append({"node": n, "dialogue": v.get("dialogue", ""), "talked": false})
		return
	var id := str(v)
	var cfg := Data.row("enemies", id)
	if cfg.is_empty():
		push_error("level %s: unknown enemy %s" % [data.get("name"), id])
		return
	var e: Node2D = load("res://entities/critter.gd").new()
	add_child(e)
	var feet := _ground_below(Vector2i(tx, ty)) if cfg.get("ai", "walker") == "walker" else Vector2i(tx * 16 + 8, ty * 16 + 12)
	e.setup(id, grid, feet)
	critters.append(e)

func _ground_below(t: Vector2i) -> Vector2i:
	var ty := t.y
	while ty < grid.h and grid.at(t.x, ty) == PixelBody.EMPTY:
		ty += 1
	return Vector2i(t.x * 16 + 8, ty * 16)

# ------------------------------------------------------------------ visuals

func _parallax() -> void:
	var meta: Variant = Data.load_json("res://assets/%s/side_kit.json" % kit)
	var factors: Dictionary = meta.get("parallax", {}) if meta is Dictionary else {}
	var z := -20
	for layer in ["parallax_sky", "parallax_far", "parallax_mid", "parallax_near"]:
		var path := "res://assets/%s/%s.png" % [kit, layer]
		if not ResourceLoader.exists(path):
			continue
		var p := Parallax2D.new()
		var f := float(factors.get(layer, 0.0))
		p.scroll_scale = Vector2(f, 0.0)
		p.repeat_size = Vector2(320, 0)
		p.repeat_times = 3
		p.z_index = z
		z += 1
		var s := Sprite2D.new()
		s.texture = load(path)
		s.centered = false
		p.add_child(s)
		add_child(p)

func _variants() -> Dictionary:
	var meta: Variant = Data.load_json("res://assets/%s/side_kit.json" % kit)
	return meta.get("variants", {}) if meta is Dictionary else {}

## 4-bit mask (N=1 E=2 S=4 W=8; bit set = that neighbour is ground). Map edges count as ground so the terrain
## runs on past the screen instead of showing an outline.
static func mask_at(g: PixelBody.Grid, x: int, y: int) -> int:
	return (1 if _ground(g, x, y - 1) else 0) | (2 if _ground(g, x + 1, y) else 0) | (4 if _ground(g, x, y + 1) else 0) \
		| (8 if _ground(g, x - 1, y) else 0)

static func _ground(g: PixelBody.Grid, x: int, y: int) -> bool:
	if x < 0 or x >= g.w or y >= g.h:
		return true
	if y < 0:
		return false
	return g.at(x, y) == PixelBody.SOLID

func _tiles() -> void:
	var ts := TileSet.new()
	ts.tile_size = Vector2i(16, 16)
	var src := TileSetAtlasSource.new()
	src.texture = load("res://assets/%s/terrain.png" % kit)
	src.texture_region_size = Vector2i(16, 16)
	for yy in 4:
		for xx in 8:
			src.create_tile(Vector2i(xx, yy))
	var sid := ts.add_source(src)
	_layer_map = TileMapLayer.new()
	_layer_map.tile_set = ts
	_layer_map.z_index = 0
	add_child(_layer_map)
	var var_tab := _variants()
	for y in grid.h:
		for x in grid.w:
			var c := grid.at(x, y)
			if c == PixelBody.SOLID:
				var m := mask_at(grid, x, y)
				var coords := Vector2i(m % 8, m / 8)
				var vs: Array = var_tab.get(str(m), [])
				if not vs.is_empty():
					var h := absi((x * 73856093) ^ (y * 19349663)) % vs.size()
					coords = Vector2i(vs[h][0], vs[h][1])
				_layer_map.set_cell(Vector2i(x, y), sid, coords)
			elif c == PixelBody.ONEWAY:
				var l := grid.at(x - 1, y) == PixelBody.ONEWAY and x > 0
				var r := grid.at(x + 1, y) == PixelBody.ONEWAY and x < grid.w - 1
				var piece := 1 if (l and r) else (0 if r else (2 if l else 3))
				_layer_map.set_cell(Vector2i(x, y), sid, Vector2i(piece, 3))
			elif c == PixelBody.SPIKE:
				_layer_map.set_cell(Vector2i(x, y), sid, Vector2i(4, 3))

func _decor() -> void:
	var path := "res://assets/%s/decor.png" % kit
	if not ResourceLoader.exists(path):
		return
	var tex: Texture2D = load(path)
	var n := int(tex.get_width() / 16)
	var lay: Array = data["layout"]
	for x in grid.w:
		for y in range(1, grid.h):
			if grid.at(x, y) != PixelBody.SOLID or grid.at(x, y - 1) != PixelBody.EMPTY:
				continue
			var above: String = (lay[y - 1] as String)[x] if x < (lay[y - 1] as String).length() else "."
			if above != ".":
				continue
			var hv := absi((x * 92837111) ^ (y * 689287499)) % 100
			if hv >= 42:
				continue
			var s := Sprite2D.new()
			s.texture = tex
			s.region_enabled = true
			s.region_rect = Rect2((hv % n) * 16, 0, 16, 16)
			s.centered = false
			s.position = Vector2(x * 16, (y - 1) * 16 + 1)
			s.z_index = 1
			add_child(s)

# ------------------------------------------------------------------ simulation

func _physics_process(delta: float) -> void:
	if paused_sim:
		return
	_acc += delta
	var first := true
	while _acc >= DT - 0.000001:
		_acc -= DT
		hero.first_tick_of_frame = first
		first = false
		tick()

func tick() -> void:
	ticks += 1
	if _respawn_in >= 0:
		_respawn_in -= 1
		if _respawn_in < 0:
			hero.respawn(Game.checkpoint)
	if done:
		return
	hero.tick()
	for e in critters:
		if is_instance_valid(e):
			e.tick()
	if hero.dead:
		return
	var hr: Rect2i = hero.body.rect()
	var falling: bool = hero.body.vy > 0.0
	var stomped := false
	for e in critters:
		if not is_instance_valid(e) or e.dead:
			continue
		var er: Rect2i = e.rect()
		if not hr.intersects(er):
			continue
		if falling and hero.body.y - er.position.y <= 6:
			e.stomped(hero)
			stomped = true
		elif not stomped:
			hero.hurt(int(e.cfg.get("damage", 1)), float(e.x), e)
	if stomped:
		hero.stomp_bounce()
	for f in fireflies:
		if is_instance_valid(f) and not f.taken and hr.intersects(f.rect()):
			f.collect()
	for l in lanterns:
		if not l.lit and hr.intersects(l.rect()):
			l.light()
			Game.checkpoint = l.feet()
			hero.health.heal(hero.health.max_hp)
			Audio.play("checkpoint")
			Events.toast.emit(tr("toast.checkpoint"))
			Events.checkpoint_reached.emit(Vector2(l.feet()))
	if goal and hr.intersects(goal.rect()):
		done = true
		goal.light()
		Audio.play("fanfare")
		Feel.slowmo(0.35, 0.6)
		Events.level_completed.emit(index)
		completed.emit()

func _process(delta: float) -> void:
	if cam and hero:
		cam.position = cam.position.lerp(_cam_target(), 1.0 - exp(-6.0 * delta))

func _cam_target() -> Vector2:
	return hero.position + Vector2(hero.facing * 28, -24)

## For bots and tests: the next NPC within reach, if any.
func npc_near(r := 20.0) -> Dictionary:
	for n in npcs:
		if (n["node"] as Node2D).position.distance_to(hero.position) <= r:
			return n
	return {}
