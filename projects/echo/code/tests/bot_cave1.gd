extends Node
## Playtest bot: flies the first cave (First Call) from the start to the exit. It knows the map (follows the passage
## distance field toward the exit), does one long ping at the start and short pings next to unlit crystals, and stays
## quiet under the sleeping moth. Passes when the results panel shows within 120 s of game time without being caught.

const Rating = preload("res://systems/rating.gd")
const LIMIT := 120.0

func run(main: Node) -> Dictionary:
	var tree := main.get_tree()
	await tree.physics_frame
	var grid: RefCounted = main.grid
	var bat: Node2D = main.bat
	var flow: Dictionary = grid.air_distances(grid.center_of(grid.exit_cell), 100000.0)
	bat.bot_move = Vector2.ZERO
	bat.ping_now("long")
	var t := 0.0
	while not main.won and t < LIMIT:
		await tree.physics_frame
		t += main.get_physics_process_delta_time()
		var c: Vector2i = grid.cell_of(bat.position)
		var nxt: Vector2i = grid.step_toward(flow, c)
		var goal: Vector2 = grid.center_of(nxt if nxt != c else grid.exit_cell)
		bat.bot_move = (goal - bat.position).normalized()
		for cr in main.crystals:
			if not cr.lit and bat.position.distance_to(cr.position) < 40.0:
				bat.ping_now("short")
	bat.bot_move = Vector2.ZERO
	# won/levels/deaths are the keys the QA report summarises
	return {"ok": main.won and main.caught_count == 0, "won": main.won, "levels": 1 if main.won else 0,
		"deaths": main.caught_count, "cave": main.cave_id, "time": snappedf(main.run_time, 0.1),
		"pings": bat.pings, "wakes": main.wakes, "caught": main.caught_count,
		"crystals_lit": main.crystals.filter(func(cr): return cr.lit).size(),
		"wings": Rating.wings(bat.pings, main.cave_row) if main.won else 0}
