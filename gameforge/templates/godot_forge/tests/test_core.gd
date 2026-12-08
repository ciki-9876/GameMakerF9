extends RefCounted
## Unit tests for core systems.

func test_health_damage_and_invuln(t) -> void:
	var h := Health.new()
	h.max_hp = 3
	h._ready()
	var died := [false]
	h.died.connect(func(): died[0] = true)
	t.ok(h.damage(1), "first hit lands")
	t.eq(h.hp, 2, "hp after hit")
	h.invuln_time = 1.0
	h.damage(1)
	t.ok(not h.damage(1), "invulnerable blocks second hit")
	h.invulnerable = false
	h.damage(5)
	t.eq(h.hp, 0, "hp floor at 0")
	t.ok(died[0], "died emitted")
	h.free()

func test_direction_names(t) -> void:
	var a := Actor.new()
	a._dirs = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]
	t.eq(a.dir_name(Vector2(1, 0)), "e")
	t.eq(a.dir_name(Vector2(0, 1)), "s")
	t.eq(a.dir_name(Vector2(-1, -1)), "nw")
	t.eq(a.dir_name(Vector2(1, 1)), "se")
	a._dirs = ["s", "e", "n", "w"]
	t.eq(a.dir_name(Vector2(-1, 0.2)), "w")
	a.free()
