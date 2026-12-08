extends RefCounted
## LEVEL-PLATFORM: terrain mask rules, every level builds with all its entities, and the route plan the bot follows
## covers each level from its start to the shrine.

func test_mask_rules(t) -> void:
	var g := PixelBody.Grid.new(["...", ".#.", "###"])
	t.eq(Level.mask_at(g, 1, 1), 4, "lone block: ground only below")
	t.eq(Level.mask_at(g, 0, 2), 14, "left map edge counts as ground")
	t.eq(Level.mask_at(g, 1, 2), 15, "buried tile")
	t.eq(Level.mask_at(g, 2, 2), 14, "right map edge counts as ground")
	t.eq(Level.mask_at(PixelBody.Grid.new(["#"]), 0, 0), 14, "the sky above the map is open")

func test_levels_build(t) -> void:
	var root: Node = Engine.get_main_loop().root
	var ls: Array = Data.table("levels").get("levels", [])
	t.ok(ls.size() > 0, "levels table present")
	for i in ls.size():
		var d: Dictionary = ls[i]
		var lv := Level.new()
		root.add_child(lv)
		lv.build(d, i)
		var flies := 0
		var foes := 0
		var legend: Dictionary = d.get("legend", {})
		for row in d["layout"]:
			flies += (row as String).count("o")
			for k in legend:
				if not (legend[k] is Dictionary):
					foes += (row as String).count(k)
		t.eq(lv.fireflies.size(), flies, "%s fireflies" % d["name"])
		t.eq(lv.critters.size(), foes, "%s enemies" % d["name"])
		t.ok(lv.goal != null, "%s has a shrine" % d["name"])
		for e in lv.critters:
			t.ok(e.sprite.is_playing(), "%s: %s sprite animates" % [d["name"], e.cfg.get("id")])
		t.ok(lv.hero.body.grounded(), "%s: hero starts on the ground" % d["name"])
		t.ok(not lv.hero.body.solid_at(lv.hero.body.x, lv.hero.body.y), "%s: hero starts in free space" % d["name"])
		t.ok(lv._layer_map.get_used_cells().size() > 0, "%s: terrain painted" % d["name"])
		root.remove_child(lv)
		lv.free()
	Game.player = null

func test_route_plans(t) -> void:
	var routes: Variant = Data.load_json("res://data/routes.json")
	t.ok(routes is Dictionary, "data/routes.json present (forge platformer_levels writes it)")
	if not (routes is Dictionary):
		return
	for d in Data.table("levels").get("levels", []):
		var plan := {}
		for r in routes.get("levels", []):
			if r.get("name") == d["name"]:
				plan = r
		t.ok(not plan.is_empty(), "%s has a route plan" % d["name"])
		if plan.is_empty():
			continue
		var pol: Dictionary = plan["policy"]
		var cur: String = plan["start"]
		var steps := 0
		while cur != "G" and pol.has(cur) and steps < 500:
			cur = str(pol[cur]["to"])
			steps += 1
		t.eq(cur, "G", "%s: following the plan from the start reaches the shrine" % d["name"])
