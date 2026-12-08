extends RefCounted
## SYS-CRYSTAL-EXIT and LVL-CAVES acceptance: crystals light for good and keep walls steady, ratings at the
## thresholds, every campaign cave is well-formed and its exit reachable, and the main scene respawns at the crystal.

const CaveGrid = preload("res://systems/cave_grid.gd")
const EchoField = preload("res://systems/echo_field.gd")
const Rating = preload("res://systems/rating.gd")
const Crystal = preload("res://entities/crystal.gd")

func test_crystal_lights_once_and_keeps_walls_lit(t) -> void:
	var g = CaveGrid.new()
	g.parse(["#######", "#..C..#", "#######"])
	var f = EchoField.new()
	f.setup(g)
	var cfg := EchoField.params("crystal_exit")
	var cr = Crystal.new()
	cr.setup(g, g.crystals[0], f.cfg["glow_fade_time"])
	t.ok(cr.hear(f, cfg), "first wave lights it")
	t.ok(not cr.hear(f, cfg), "second wave does not light it again")
	for i in 400:
		f.update(0.02)
	t.ok(f.glow_at(Vector2i(3, 0)) >= cfg["crystal_glow"] - 0.001, "wall above stays lit after every glow has faded")
	cr.free()

func test_ratings(t) -> void:
	var cave := {"rating_3": 6, "rating_2": 12}
	t.eq(Rating.wings(0, cave), 3, "no pings")
	t.eq(Rating.wings(6, cave), 3, "at rating_3")
	t.eq(Rating.wings(7, cave), 2, "one over rating_3")
	t.eq(Rating.wings(12, cave), 2, "at rating_2")
	t.eq(Rating.wings(13, cave), 1, "over rating_2")
	t.eq(Rating.format_time(83.7), "1:23", "time format")

func test_campaign_caves_are_well_formed(t) -> void:
	var ids: Array = Rating.campaign()
	t.eq(ids.size(), 3, "three caves in the campaign")
	for id in ids:
		var rows: Array = Data.value("caves", id, "map", [])
		for i in rows.size():
			t.eq(str(rows[i]).length(), str(rows[0]).length(), "%s row %d width" % [id, i])
		var g = CaveGrid.from_cave(id)
		t.ok(g.exit_cell.x >= 0, "%s has an exit" % id)
		t.ok(not g.crystals.is_empty(), "%s has a crystal" % id)
		var air: Dictionary = g.air_distances(g.center_of(g.start), 100000.0)
		t.ok(air.has(g.exit_cell), "%s exit reachable from the start" % id)
		for c in g.crystals:
			t.ok(air.has(c), "%s crystal %s reachable" % [id, c])
		for s in g.sleepers:
			t.ok(air.has(s["cell"]), "%s sleeper %s reachable" % [id, s["cell"]])
			t.ok(g.air_distances(g.center_of(g.start), 80.0).has(s["cell"]) == false,
				"%s: no sleeper within a short ping of the start" % id)

func test_respawn_at_crystal(t) -> void:
	var main: Node = load("res://scenes/main.tscn").instantiate()
	var tree := Engine.get_main_loop() as SceneTree
	tree.root.add_child(main)
	var cr = main.crystals[0]
	main.bat.position = cr.position + Vector2(20, 0)
	main.bat.ping_now("short")
	for i in 30:
		main.field.update(1.0 / 60.0)
		main._listen()
	t.ok(cr.lit, "crystal lit by the ping")
	t.eq(main.checkpoint, cr.position, "crystal is the checkpoint")
	main.bat.position = Vector2(1000, 1000)
	main._caught()
	t.eq(main.bat.position, cr.position, "caught -> back at the crystal")
	t.ok(main.bat.grace > 0.0, "respawn grace")
	t.eq(main.caught_count, 1, "caught counted")
	main.free()
