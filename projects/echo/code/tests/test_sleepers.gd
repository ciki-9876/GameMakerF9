extends RefCounted
## SYS-SLEEPERS acceptance: woken by waves that reach them (not through walls), head for the sound's origin along
## the passages, fall asleep after awake_time, newts wake on nearby bumps and moths don't, catching rules.

const CaveGrid = preload("res://systems/cave_grid.gd")
const EchoField = preload("res://systems/echo_field.gd")
const Sleeper = preload("res://entities/sleeper.gd")

# A U-shaped passage: sound from the left arm must go round the bottom to reach the right arm.
const U := [
	"#########",
	"#..#....#",
	"#..#.m..#",
	"#..#....#",
	"#.......#",
	"#########"]
const SEALED := ["#########", "#...#.m.#", "#########"]

func _world(rows: Array) -> Array:
	var g = CaveGrid.new()
	g.parse(rows)
	var f = EchoField.new()
	f.setup(g)
	return [g, f]

func _sleeper(g: RefCounted, f: RefCounted, kind: String, cell: Vector2i) -> Node2D:
	var s = Sleeper.new()
	s.setup(kind, g, cell, f.cfg["glow_fade_time"])
	return s

## Runs the field and lets the sleeper hear waves, like main.gd does.
func _run(f: RefCounted, s: Node2D, seconds: float) -> void:
	for i in int(round(seconds / 0.02)):
		f.update(0.02)
		for wave in f.waves:
			if f.hears_first(wave, s, s.position):
				s.hear(wave["origin"])
		s.step(0.02)

func test_map_markers(t) -> void:
	var w := _world(U)
	t.eq(w[0].sleepers.size(), 1, "one sleeper parsed")
	t.eq(w[0].sleepers[0]["kind"], "moth", "m is a moth")
	t.ok(not w[0].is_wall(Vector2i(5, 2)), "sleeper cell is air")

func test_wave_wakes_and_sets_target(t) -> void:
	var w := _world(U)
	var s := _sleeper(w[0], w[1], "moth", Vector2i(5, 2))
	var origin: Vector2 = w[0].center_of(Vector2i(1, 1))
	w[1].ping(origin, "long")
	_run(w[1], s, 0.1)
	t.ok(not s.awake, "still asleep before the front goes round the U")
	_run(w[1], s, 1.0)
	t.ok(s.awake, "woken once the front reaches it")
	t.eq(s.target, origin, "heads for where the sound came from")
	s.free()

func test_out_of_range_stays_asleep(t) -> void:
	var w := _world(U)
	var s := _sleeper(w[0], w[1], "moth", Vector2i(5, 2))
	w[1].ping(w[0].center_of(Vector2i(1, 1)), "short")
	_run(w[1], s, 1.0)
	t.ok(not s.awake, "a short ping does not reach round the U")
	s.free()

func test_no_waking_through_walls(t) -> void:
	var w := _world(SEALED)
	var s := _sleeper(w[0], w[1], "moth", Vector2i(6, 1))
	w[1].ping(w[0].center_of(Vector2i(2, 1)), "long")
	_run(w[1], s, 1.0)
	t.ok(not s.awake, "sealed pocket does not hear")
	s.free()

func test_moves_toward_sound_along_passages(t) -> void:
	var w := _world(U)
	var s := _sleeper(w[0], w[1], "moth", Vector2i(5, 2))
	s.hear(w[0].center_of(Vector2i(1, 1)))
	var d0: float = s.distance_to_target()
	_run(w[1], s, 1.0)
	t.ok(s.distance_to_target() < d0, "path distance shrinks (%.0f -> %.0f)" % [d0, s.distance_to_target()])
	t.ok(not w[0].is_wall(w[0].cell_of(s.position)), "never inside a wall")
	s.free()

func test_falls_asleep_after_awake_time(t) -> void:
	var w := _world(U)
	var s := _sleeper(w[0], w[1], "moth", Vector2i(5, 2))
	s.hear(w[0].center_of(Vector2i(1, 1)))
	var awake_time := float(Data.value("sleepers", "moth", "awake_time", 4))
	_run(w[1], s, awake_time - 0.2)
	t.ok(s.awake, "still awake just before awake_time")
	_run(w[1], s, 0.4)
	t.ok(not s.awake, "asleep after awake_time without new sound")
	t.ok(s.position != s.home, "sleeps where it stopped, not back home")
	s.free()

func test_new_sound_resets_timer(t) -> void:
	var w := _world(U)
	var s := _sleeper(w[0], w[1], "moth", Vector2i(5, 2))
	s.hear(w[0].center_of(Vector2i(1, 1)))
	var awake_time := float(Data.value("sleepers", "moth", "awake_time", 4))
	_run(w[1], s, awake_time - 0.5)
	var other: Vector2 = w[0].center_of(Vector2i(7, 4))
	t.ok(not s.hear(other), "hearing again while awake is not a new wake-up")
	t.eq(s.target, other, "target moves to the newest sound")
	_run(w[1], s, 1.0)
	t.ok(s.awake, "timer was reset by the new sound")
	s.free()

func test_bump_wakes_newt_not_moth(t) -> void:
	var w := _world(U)
	var newt := _sleeper(w[0], w[1], "newt", Vector2i(5, 2))
	var moth := _sleeper(w[0], w[1], "moth", Vector2i(5, 2))
	var near: Vector2 = w[0].center_of(Vector2i(6, 1))
	t.ok(newt.bump_wakes(near), "newt feels a bump one tile away")
	t.ok(not moth.bump_wakes(near), "moth ignores bumps")
	t.ok(not newt.bump_wakes(w[0].center_of(Vector2i(1, 1))), "newt does not feel a bump across the U")
	newt.free()
	moth.free()

func test_catching(t) -> void:
	var w := _world(U)
	var s := _sleeper(w[0], w[1], "moth", Vector2i(5, 2))
	var box := Rect2(s.position - Vector2(4, 3), Vector2(8, 6))
	t.ok(not s.touches(box), "a sleeping moth does not catch")
	s.hear(w[0].center_of(Vector2i(1, 1)))
	t.ok(s.touches(box), "an awake moth catches on contact")
	t.ok(not s.touches(Rect2(s.position + Vector2(40, 0), Vector2(8, 6))), "no catch from 40px away")
	s.reset()
	t.ok(not s.awake and s.position == s.home, "reset puts it back to sleep at home")
	s.free()
