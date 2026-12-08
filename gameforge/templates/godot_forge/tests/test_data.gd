extends RefCounted
## Data integrity: tables the design tools produce must be consistent with the game.

func test_tables_loaded(t) -> void:
	for n in ["player", "enemies", "rooms"]:
		t.ok(Data.tables.has(n), "table %s loaded" % n)

func test_enemies_have_fields_and_sprites(t) -> void:
	for id in Data.table("enemies"):
		var r: Dictionary = Data.row("enemies", id)
		for k in ["hp", "speed", "ai", "sprite"]:
			t.ok(r.has(k), "%s.%s" % [id, k])
		t.ok(ResourceLoader.exists("res://assets/%s/%s.tres" % [r["sprite"], r["sprite"]]), "sprite for " + id)

func test_rooms_valid(t) -> void:
	var rooms: Array = Data.table("rooms").get("rooms", [])
	t.ok(rooms.size() > 0, "at least one room")
	for i in rooms.size():
		var r: Dictionary = rooms[i]
		var lay: Array = r["layout"]
		var w: int = lay[0].length()
		var has_p := false
		var has_exit := false
		for row in lay:
			t.eq(row.length(), w, "room %s rows equal width" % r.get("name", i))
			has_p = has_p or "P" in row
			has_exit = has_exit or "E" in row
			for ch in row:
				if ch in "#TBD.PKCopcIFxE$ ":
					continue
				t.ok(r.get("legend", {}).has(ch) and Data.table("enemies").has(r["legend"][ch]),
					"room %s: unknown symbol '%s'" % [r.get("name", i), ch])
		t.ok(has_p, "room %s has player spawn" % r.get("name", i))
		t.ok(has_exit or i == rooms.size() - 1, "room %s has exit" % r.get("name", i))

func test_dialogues_valid(t) -> void:
	for f in DirAccess.get_files_at("res://data/dialogue"):
		if not f.ends_with(".json"):
			continue
		var g: Dictionary = Data.load_json("res://data/dialogue/" + f)
		var nodes: Dictionary = g.get("nodes", {})
		t.ok(nodes.has(g.get("start", "")), f + ": start exists")
		var seen := {}
		var stack := [g.get("start", "")]
		var ends := 0
		while stack.size() > 0:
			var id: String = stack.pop_back()
			if seen.has(id) or not nodes.has(id):
				continue
			seen[id] = true
			var n: Dictionary = nodes[id]
			if n.get("end", false):
				ends += 1
			if n.has("next"):
				t.ok(nodes.has(n["next"]), "%s: %s -> %s exists" % [f, id, n["next"]])
				stack.append(n["next"])
			for c in n.get("choices", []) + n.get("branch", []):
				t.ok(nodes.has(c.get("next", "")), "%s: choice -> %s exists" % [f, c.get("next", "")])
				stack.append(c.get("next", ""))
		t.eq(seen.size(), nodes.size(), f + ": all nodes reachable")
		t.ok(ends > 0, f + ": has an ending")
