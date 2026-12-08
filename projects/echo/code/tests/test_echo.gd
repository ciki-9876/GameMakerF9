extends RefCounted
## SYS-ECHO and SYS-FLIGHT acceptance: wave travel, short vs long reach, no sound through walls, fade, cooldown,
## bump glow, and the bat never entering a wall.

const CaveGrid = preload("res://systems/cave_grid.gd")
const EchoField = preload("res://systems/echo_field.gd")
const Bat = preload("res://entities/bat.gd")

# 9 x 4 corridor: the far wall (8,1) is ~7 tiles from (1,1).
const CORRIDOR := ["#########", "#.......#", "#.......#", "#########"]
# Two sealed pockets side by side.
const SEALED := ["#######", "#..#..#", "#######"]

func _field(rows: Array) -> RefCounted:
	var g = CaveGrid.new()
	g.parse(rows)
	var f = EchoField.new()
	f.setup(g)
	return f

func _run(f: RefCounted, seconds: float) -> void:
	var steps := int(round(seconds / 0.01))
	for i in steps:
		f.update(0.01)

func test_test_cave_loads(t) -> void:
	var g = CaveGrid.from_cave("test")
	t.ok(g.w >= 30 and g.h >= 20, "test cave is at least 30x20, got %dx%d" % [g.w, g.h])
	t.ok(not g.is_wall(g.start), "start is in the air")
	t.ok(g.is_wall(Vector2i(-1, 0)) and g.is_wall(Vector2i(g.w, g.h)), "outside the map is wall")
	var air: Dictionary = g.air_distances(g.center_of(g.start), 10000.0)
	t.ok(air.size() > 200, "start reaches most of the cave (%d air cells)" % air.size())

func test_short_reaches_near_not_far(t) -> void:
	var f := _field(CORRIDOR)
	var o: Vector2 = f.grid.center_of(Vector2i(1, 1))
	t.ok(not f.ping(o, "short").is_empty(), "first ping fires")
	_run(f, 1.0)
	t.ok(f.glow_at(Vector2i(0, 1)) > 0.0, "short ping lights the wall next to the bat")
	t.eq(f.glow_at(Vector2i(8, 1)), 0.0, "short ping does not reach 7 tiles")

func test_long_reaches_far(t) -> void:
	var f := _field(CORRIDOR)
	f.ping(f.grid.center_of(Vector2i(1, 1)), "long")
	_run(f, 1.0)
	t.ok(f.glow_at(Vector2i(8, 1)) > 0.0, "long ping lights the wall 7 tiles away")

func test_wave_takes_time(t) -> void:
	var f := _field(CORRIDOR)
	f.ping(f.grid.center_of(Vector2i(1, 1)), "long")
	f.update(0.01)
	t.eq(f.glow_at(Vector2i(8, 1)), 0.0, "far wall still dark right after the ping")
	# far wall is 6 tiles + half a tile away
	_run(f, (6.5 * 16.0) / f.cfg["ping_speed"] + 0.05)
	t.ok(f.glow_at(Vector2i(8, 1)) > 0.0, "far wall lit once the front arrives")

func test_wall_lights_when_ring_touches(t) -> void:
	var f := _field(CORRIDOR)
	# 4px from the left wall's face: lit once the ring radius passes 4px, not half a tile later
	f.ping(Vector2(20, 24), "short")
	f.update(6.0 / f.cfg["ping_speed"])
	t.ok(f.glow_at(Vector2i(0, 1)) > 0.0, "wall lights as soon as the ring reaches its face")

func test_edge_listener_hears_last_frame(t) -> void:
	var f := _field(CORRIDOR)
	var o: Vector2 = f.grid.center_of(Vector2i(1, 1))
	var wave: Dictionary = f.ping(o, "short")
	# a listener exactly at the short radius along the corridor (5 tiles = 80px)
	var p: Vector2 = f.grid.center_of(Vector2i(6, 1))
	var heard := false
	for i in 60:
		f.update(1.0 / 30.0)
		if f.waves.has(wave) and f.hears_first(wave, "edge", p):
			heard = true
	t.ok(heard, "listener at the very edge hears the wave on its last frame")
	t.ok(not f.waves.has(wave), "finished wave is dropped afterwards")

func test_no_sound_through_walls(t) -> void:
	var f := _field(SEALED)
	f.ping(f.grid.center_of(Vector2i(1, 1)), "long")
	_run(f, 1.0)
	t.ok(f.glow_at(Vector2i(3, 1)) > 0.0, "dividing wall is lit from this side")
	t.eq(f.glow_at(Vector2i(6, 1)), 0.0, "far wall of the other pocket stays dark")
	t.eq(f.glow_at(Vector2i(5, 0)), 0.0, "ceiling of the other pocket stays dark")

func test_glow_fades(t) -> void:
	var f := _field(CORRIDOR)
	var c := Vector2i(0, 1)
	f.glow[c] = 1.0
	var ft: float = f.cfg["glow_fade_time"]
	_run(f, ft * 0.5)
	t.ok(abs(f.glow_at(c) - 0.5) < 0.02, "half faded after half the fade time (%.3f)" % f.glow_at(c))
	_run(f, ft * 0.5 + 0.02)
	t.eq(f.glow_at(c), 0.0, "dark after the full fade time")

func test_short_is_dimmer_than_long(t) -> void:
	var f := _field(CORRIDOR)
	f.ping(f.grid.center_of(Vector2i(1, 1)), "short")
	f.update(0.2)
	var short_v: float = f.glow_at(Vector2i(0, 1))
	var g := _field(CORRIDOR)
	g.ping(g.grid.center_of(Vector2i(1, 1)), "long")
	g.update(0.2)
	t.ok(short_v < g.glow_at(Vector2i(0, 1)), "short glow is dimmer than long glow")

func test_cooldown(t) -> void:
	var f := _field(CORRIDOR)
	var o: Vector2 = f.grid.center_of(Vector2i(1, 1))
	t.ok(not f.ping(o, "short").is_empty(), "first ping fires")
	f.update(0.1)
	t.ok(f.ping(o, "short").is_empty(), "second ping inside the cooldown is ignored")
	_run(f, f.cfg["ping_cooldown"])
	t.ok(not f.ping(o, "short").is_empty(), "ping fires again after the cooldown")

func test_heard_follows_front(t) -> void:
	var f := _field(CORRIDOR)
	var wave: Dictionary = f.ping(f.grid.center_of(Vector2i(1, 1)), "long")
	var far: Vector2 = f.grid.center_of(Vector2i(7, 1))
	t.ok(not f.heard(wave, far), "not heard before the front arrives")
	_run(f, 0.6)
	t.ok(f.heard(wave, far), "heard after the front passes")

func test_bump_glow_is_small(t) -> void:
	var f := _field(CORRIDOR)
	f.bump(Vector2(16, 24))
	t.ok(abs(f.glow_at(Vector2i(0, 1)) - f.cfg["bump_glow"]) < 0.001, "touched wall glows at bump_glow")
	t.eq(f.glow_at(Vector2i(8, 1)), 0.0, "bump does not light far walls")
	t.ok(f.waves.is_empty(), "bump makes no sound wave")

func test_bat_long_and_short_by_hold(t) -> void:
	var f := _field(CORRIDOR)
	var bat = Bat.new()
	bat.setup(f.grid, f)
	bat.position = f.grid.center_of(Vector2i(2, 1))
	bat.press_ping()
	bat.step(0.1, Vector2.ZERO)
	t.eq(bat.release_ping().get("kind", ""), "short", "tap is a short ping")
	_run(f, f.cfg["ping_cooldown"] + 0.02)
	bat.press_ping()
	for i in int(f.cfg["ping_long_hold"] / 0.05) + 2:
		bat.step(0.05, Vector2.ZERO)
	t.ok(bat.charged(), "charged after holding")
	t.eq(bat.release_ping().get("kind", ""), "long", "hold is a long ping")
	t.eq(bat.pings, 2, "two pings counted")
	bat.free()

func test_bat_bounces_off_walls(t) -> void:
	var f := _field(CORRIDOR)
	var bat = Bat.new()
	bat.setup(f.grid, f)
	bat.position = f.grid.center_of(Vector2i(4, 1))
	var inside := false
	var bumps := [0]
	bat.bumped.connect(func(_at): bumps[0] += 1)
	for i in 120:
		bat.step(1.0 / 60.0, Vector2(1, -1))
		if f.grid.rect_hits_wall(bat.position - bat.half(), bat.half() * 2.0):
			inside = true
	t.ok(not inside, "bat never overlaps a wall")
	t.ok(bumps[0] >= 1, "bat bumped at least once (%d)" % bumps[0])
	t.ok(not f.glow.is_empty(), "bump lit a wall")
	bat.free()
