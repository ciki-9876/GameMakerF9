extends RefCounted
## SYS-MOVEMENT parity and feel: the engine's PixelBody must reproduce the jump numbers forge/platformer.py measured
## (data/movement.json, checked against the Celeste benchmark in BAL-MOVEMENT), and the assists must work: coyote
## time, jump buffer, variable jump height, corner correction, one-way platforms.

func _flat(rows_above := 30) -> Array:
	var rows := []
	for i in rows_above:
		rows.append(".".repeat(200))
	for i in 2:
		rows.append("#".repeat(200))
	return rows

func _jump(P: Dictionary, hold: int, run := 0) -> Dictionary:
	var b := PixelBody.new(PixelBody.Grid.new(_flat()), P, 640, 480)
	var ix := 1 if run > 0 else 0
	for i in run:
		b.step(ix, false, false)
	var x0 := b.x
	var y0 := b.y
	var apex := 0
	var t_apex := 0
	var t := 0
	for f in 400:
		var ev := b.step(ix, f == 0, f < hold)
		t += 1
		if y0 - b.y > apex:
			apex = y0 - b.y
			t_apex = t
		if "land" in ev:
			break
	return {"apex": apex, "frames_to_apex": t_apex, "air_frames": t, "dx": b.x - x0}

func test_jump_matches_planner(t) -> void:
	var m: Variant = Data.load_json("res://data/movement.json")
	t.ok(m is Dictionary, "data/movement.json present (forge platformer_levels writes it)")
	if not (m is Dictionary):
		return
	var P := Game.player_cfg()
	var full := _jump(P, 999)
	var hop := _jump(P, 1)
	var run := _jump(P, 999, 60)
	t.eq(full["apex"], int(m["full_jump_px"]), "full jump height (px)")
	t.eq(full["frames_to_apex"], int(m["frames_to_apex"]), "frames to apex")
	t.eq(hop["apex"], int(m["hop_px"]), "tap hop height (px)")
	t.eq(run["dx"], int(m["run_jump_px"]), "running jump distance (px)")
	t.ok(hop["apex"] < full["apex"] * 0.6, "variable jump: a tap is much lower than a held jump")

func _ledge_walk(P: Dictionary, press_after_leaving: int) -> bool:
	# ground under tiles 0..39 only; walk right off the edge and press jump n ticks after leaving it
	var rows := _flat()
	rows[30] = "#".repeat(40) + ".".repeat(160)
	rows[31] = rows[30]
	var b := PixelBody.new(PixelBody.Grid.new(rows), P, 600, 480)
	var air := 0
	for f in 120:
		var grounded_before := b.grounded()
		if not grounded_before:
			air += 1
		var press := air == press_after_leaving and not grounded_before
		var ev := b.step(1, press, press)
		if "jump" in ev:
			return true
		if b.y > 520:
			return false
	return false

func test_coyote_time(t) -> void:
	var P := Game.player_cfg()
	var cf := int(round(float(P["coyote_time"]) * 60.0))
	t.ok(_ledge_walk(P, 2), "jump 2 ticks after running off a ledge still works")
	t.ok(not _ledge_walk(P, cf + 4), "jump %d ticks after leaving the ledge does not" % (cf + 4))

func _buffered(P: Dictionary, early: int) -> bool:
	var g := PixelBody.Grid.new(_flat())
	var probe := PixelBody.new(g, P, 640, 440)
	var land := -1
	for f in 120:
		if "land" in probe.step(0, false, false):
			land = f
			break
	var b := PixelBody.new(g, P, 640, 440)
	for f in land + 4:
		var ev := b.step(0, f == land - early, false)
		if "jump" in ev:
			return true
	return false

func test_jump_buffer(t) -> void:
	var P := Game.player_cfg()
	var bf := int(round(float(P["jump_buffer"]) * 60.0))
	t.ok(_buffered(P, 3), "jump pressed 3 ticks before landing fires on landing")
	t.ok(not _buffered(P, bf + 4), "jump pressed %d ticks early is dropped" % (bf + 4))

func _ceiling_jump(P: Dictionary, overlap: int) -> Dictionary:
	# a ceiling over tiles 41.. at row 27; the body's right edge sits `overlap` px under its corner
	var rows := _flat()
	rows[27] = ".".repeat(41) + "#".repeat(159)
	var x := 656 + overlap - 1 - (int(P.get("body_w", 10)) - int(P.get("body_w", 10)) / 2 - 1)
	var b := PixelBody.new(PixelBody.Grid.new(rows), P, x, 480)
	var top := b.y - b.h
	var bonk := false
	for f in 60:
		var ev := b.step(0, f == 0, true)
		top = mini(top, b.y - b.h)
		if "bonk" in ev:
			bonk = true
	return {"top": top, "bonk": bonk}

func test_corner_correction(t) -> void:
	var P := Game.player_cfg()
	var cc := int(P.get("corner_correction", 4))
	var slip := _ceiling_jump(P, 2)
	t.ok(not slip["bonk"] and slip["top"] < 448, "clipping a ceiling corner by 2 px slides past it")
	var hit := _ceiling_jump(P, cc + 2)
	t.ok(hit["bonk"], "a %d px overlap still bonks" % (cc + 2))

func test_one_way_platform(t) -> void:
	var P := Game.player_cfg()
	var rows := _flat()
	rows[28] = ".".repeat(38) + "=====" + ".".repeat(157)
	var b := PixelBody.new(PixelBody.Grid.new(rows), P, 648, 480)
	var landed_on := -1
	for f in 120:
		var ev := b.step(0, f == 0, true)
		if "land" in ev:
			landed_on = b.y
			break
	t.eq(landed_on, 448, "jumps up through a one-way platform and lands on top of it")
	t.eq(b.node_key(), "40,28", "stands on the platform's column")

func test_stand_key(t) -> void:
	var b := PixelBody.new(PixelBody.Grid.new(_flat()), Game.player_cfg(), 640, 480)
	t.ok(b.grounded(), "standing on the floor")
	t.eq(b.node_key(), "40,30", "standing column key")
