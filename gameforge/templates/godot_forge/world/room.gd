class_name Room
extends Node2D
## Builds a room from a layout (array of strings) using the environment kit sprites in res://assets/<kit>/.
## Legend: # wall  T torch wall  B banner wall  D door (opens when cleared)  . floor  P player  K keeper NPC
##         C chest  o barrel  c crate  p pot  I pillar  F brazier  x bones  E exit (spawns when cleared)
##         $ shop pedestal (random item this run does not own yet)
##         Enemy letters come from data/rooms.json "legend" (e.g. S -> skeleton).

const CELL := 16
const WALLS := {"#": "wall", "T": "wall_torch", "B": "wall_banner", "D": "door"}
const PROPS := {"o": ["barrel", true], "c": ["crate", true], "p": ["pot", true], "I": ["pillar", true],
	"F": ["brazier", true], "x": ["bones", false]}

var kit := "crypt_kit"
var layout: Array = []
var legend := {}
var ysort: Node2D
var floor_layer: Node2D
var walls_body: StaticBody2D
var player: Player
var exits: Array[Vector2] = []
var doors: Array = []
var cleared := false
var enemies_alive := 0
var has_boss := false

func build(room: Dictionary, player_node: Player = null) -> void:
	layout = room["layout"]
	legend = room.get("legend", {})
	floor_layer = Node2D.new()
	floor_layer.z_index = -10
	add_child(floor_layer)
	ysort = Node2D.new()
	ysort.y_sort_enabled = true
	add_child(ysort)
	walls_body = StaticBody2D.new()
	walls_body.collision_layer = 1
	add_child(walls_body)
	for y in layout.size():
		var row: String = layout[y]
		for x in row.length():
			var ch := row[x]
			var p := Vector2(x * CELL, y * CELL)
			if ch == " ":
				continue
			_floor(p, x, y)
			if WALLS.has(ch):
				var s := _sprite(WALLS[ch], p + Vector2(0, CELL), Vector2(0, -32))
				_block(p, Vector2(CELL, CELL))
				if ch == "D":
					doors.append([s, p])
				if ch == "T":
					Game.spawn_vfx("fx_flame", p + Vector2(8, -2), ysort).z_index = 1
			elif PROPS.has(ch):
				var info: Array = PROPS[ch]
				var tex: Texture2D = _tex(info[0])
				_sprite(info[0], p + Vector2(CELL / 2, CELL - 2), Vector2(-tex.get_width() / 2, -tex.get_height()))
				if info[1]:
					_block(p + Vector2(3, 6), Vector2(10, 8))
				if ch == "F":
					Game.spawn_vfx("fx_flame", p + Vector2(8, -12), ysort).z_index = 1
			elif ch == "P":
				player = player_node if player_node else Player.new()
				player.position = p + Vector2(8, 12)
				ysort.add_child(player)
			elif ch == "C":
				var c = load("res://entities/chest.gd").new()
				c.position = p + Vector2(8, 12)
				ysort.add_child(c)
			elif ch == "$":
				var id := _pick_shop_item()
				if id != "":
					var si := ShopItem.new().setup(id)
					si.position = p + Vector2(8, 12)
					ysort.add_child(si)
			elif ch == "K":
				var n = load("res://entities/npc.gd").new()
				n.position = p + Vector2(8, 12)
				ysort.add_child(n)
			elif ch == "E":
				exits.append(p + Vector2(8, 8))
			elif legend.has(ch):
				var e := Enemy.new().configure(legend[ch])
				e.position = p + Vector2(8, 12)
				ysort.add_child(e)
				enemies_alive += 1
	for ch in legend:   # a boss room: any enemy at or above the boss hp line (SYS-FEEL boss_hp)
		var placed := false
		for row in layout:
			placed = placed or String(row).contains(ch)
		has_boss = has_boss or (placed and float(Data.row("enemies", legend[ch]).get("hp", 0)) >= float(Data.table("feel").get("boss_hp", 8)))
	_decorate(str(room.get("name", "")))
	for e in get_tree().get_nodes_in_group("enemies"):
		if not e.health.died.is_connected(_on_enemy_died):
			e.health.died.connect(_on_enemy_died)
	if enemies_alive == 0:
		call_deferred("_clear")

var _shop_taken: Array = []
func _pick_shop_item() -> String:
	var pool: Array = []
	for id in Data.table("items"):
		if not Game.items.has(id) and not _shop_taken.has(id):
			pool.append(id)
	pool.sort()
	if pool.is_empty():
		return ""
	var id: String = pool[Game.rng.randi_range(0, pool.size() - 1)]
	_shop_taken.append(id)
	return id

## Floor decals (rugs, cracks, puddles, moss, rubble, a sigil under the boss) placed deterministically from the
## room name, on open floor only, so large rooms get big readable shapes (Moonlighter / Enter the Gungeon floors).
func _open(x: int, y: int) -> bool:
	if y < 0 or y >= layout.size() or x < 0 or x >= String(layout[y]).length():
		return false
	var ch: String = String(layout[y])[x]
	return ch == "." or ch == "P" or ch == "E" or legend.has(ch)

func _decal(name_: String, p: Vector2) -> void:
	if not ResourceLoader.exists("res://assets/%s/%s/%s.png" % [kit, name_, name_]):
		return
	var s := Sprite2D.new()
	s.texture = _tex(name_)
	s.centered = false
	s.position = p
	floor_layer.add_child(s)

func _decorate(seed_name: String) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(seed_name)
	var cells: Array = []
	var near_wall: Array = []
	for y in layout.size():
		for x in String(layout[y]).length():
			if _open(x, y):
				cells.append(Vector2i(x, y))
				if y > 0 and WALLS.has(String(layout[y - 1])[x]):
					near_wall.append(Vector2i(x, y))
	if cells.is_empty():
		return
	var used := {}
	var boss := has_boss
	var w: int = String(layout[0]).length()
	var c := Vector2i(w / 2, layout.size() / 2)
	if boss:   # ember sigil (2x2 tiles) at the centre of the boss room
		for dy in [0, -1, 1]:
			for dx in [0, -1, 1]:
				var o := c + Vector2i(dx, dy) - Vector2i(1, 1)
				if _open(o.x, o.y) and _open(o.x + 1, o.y) and _open(o.x, o.y + 1) and _open(o.x + 1, o.y + 1):
					_decal("decal_rune", Vector2(o) * CELL)
					for k in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)]:
						used[o + k] = true
					break
			if not used.is_empty():
				break
	elif cells.size() >= 60:   # a rug (2x3 tiles) near the centre of big rooms
		var best := Vector2i(-1, -1)
		var bd := 1e9
		for cell in cells:
			var ok := true
			for k in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1), Vector2i(0, 2), Vector2i(1, 2)]:
				ok = ok and _open(cell.x + k.x, cell.y + k.y) and String(layout[cell.y + k.y])[cell.x + k.x] == "."
			var d: float = Vector2(cell + Vector2i(1, 1)).distance_to(Vector2(c)) + rng.randf() * 2.0
			if ok and d < bd:
				bd = d
				best = cell
		if best.x >= 0:
			_decal("decal_rug", Vector2(best) * CELL)
			for dy in 3:
				for dx in 2:
					used[best + Vector2i(dx, dy)] = true
	var picks := {"decal_crack_0": cells.size() / 30 + 1, "decal_crack_1": cells.size() / 40 + 1,
		"decal_puddle": 1 if cells.size() > 40 else 0, "decal_rubble": 1 if cells.size() > 30 else 0}
	for name_ in picks:
		for i in picks[name_]:
			for tries in 12:
				var cell: Vector2i = cells[rng.randi_range(0, cells.size() - 1)]
				if used.has(cell) or (name_ == "decal_puddle" and not _open(cell.x + 1, cell.y)):
					continue
				used[cell] = true
				_decal(name_, Vector2(cell) * CELL + (Vector2(2, 2) if name_ == "decal_puddle" else Vector2.ZERO))
				break
	for i in mini(near_wall.size(), 1 + cells.size() / 50):   # moss creeps out from under walls
		var cell: Vector2i = near_wall[rng.randi_range(0, near_wall.size() - 1)]
		if not used.has(cell):
			used[cell] = true
			_decal("decal_moss", Vector2(cell) * CELL + Vector2(rng.randi_range(0, 2), 0))

var _floor_tiles := ["floor_0", "floor_0", "floor_0", "floor_0", "floor_1", "floor_2", "floor_3", "floor_3"]

func _floor(p: Vector2, x: int, y: int) -> void:
	var s := Sprite2D.new()
	s.texture = _tex(_floor_tiles[(x * 7 + y * 13 + (x * y) % 5) % _floor_tiles.size()])
	s.centered = false
	s.position = p
	floor_layer.add_child(s)

var _tex_cache := {}
func _tex(name_: String) -> Texture2D:
	if not _tex_cache.has(name_):
		_tex_cache[name_] = load("res://assets/%s/%s/%s.png" % [kit, name_, name_])
	return _tex_cache[name_]

func _sprite(name_: String, pos: Vector2, off: Vector2) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = _tex(name_)
	s.centered = false
	s.offset = off
	s.position = pos
	ysort.add_child(s)
	return s

func _block(p: Vector2, size: Vector2) -> void:
	var cs := CollisionShape2D.new()
	var r := RectangleShape2D.new()
	r.size = size
	cs.shape = r
	cs.position = p + size / 2
	walls_body.add_child(cs)

func _on_enemy_died() -> void:
	enemies_alive -= 1
	if enemies_alive <= 0 and not cleared:
		_clear()

func _clear() -> void:
	cleared = true
	Game.stats["rooms"] += 1
	for d in doors:
		d[0].texture = _tex("wall")
	for e in exits:
		Game.spawn_vfx("fx_portal", e, ysort).z_index = -1
	Events.room_cleared.emit(self)
	if exits.is_empty():      # final room: no exit, clearing it ends the run
		await get_tree().create_timer(1.0).timeout
		get_parent().call_deferred("next_room")

func _physics_process(_delta: float) -> void:
	if cleared and player and is_instance_valid(player):
		for e in exits:
			if player.global_position.distance_to(global_position + e) < 10.0:
				cleared = false
				Events.log_event.emit("exit", {"room": Game.room_index})
				get_parent().call_deferred("next_room")
