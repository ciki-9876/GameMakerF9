extends Node
## Playtest bot for the platformer genre (SYS-QA). It plays every level by following the route policy that
## forge/platformer.py planned (data/routes.json: the next move from every standable column) and feeds the hero one
## input per 60 Hz tick: run the planned move, ride out the jump, settle on the landing column's centre, repeat. That
## is the procedure the planner simulated, so a planned route replays exactly. Before each move it looks ahead with the
## same PixelBody maths against the enemies' predicted paths, and waits for a gap or dodges/stomps instead of walking
## into one. Reports wins, deaths, hits, time and fireflies; fails on a timeout, too many deaths or a missing plan.

var max_level_time := 90.0     ## game seconds per level before the run counts as stuck
var max_level_deaths := 10
const MAX_WAIT := 300          ## ticks to wait for an enemy to pass before going anyway
const LOOK_FALL := 120         ## ticks of falling the look-ahead follows after a move's inputs run out

var main: Node
var level: Level
var hero: Node2D
var policy := {}
var mode := "air"              ## "macro" (planned inputs) | "air" (no input until grounded) | "settle"
var queue: Array = []          ## [x, jump] per tick for the move in progress
var target_x := 0.0
var waited := 0
var settle_t := 0
var prev_jump := false
var level_deaths := 0
var report := {"won": false, "levels": 0, "deaths": 0, "hits": 0, "time": 0.0, "fireflies": "", "per_level": [],
	"waits": 0, "dodges": 0, "stomps": 0, "events": [], "stuck": false}

func run(main_: Node) -> Dictionary:
	main = main_
	process_mode = Node.PROCESS_MODE_ALWAYS
	var routes: Variant = Data.load_json("res://data/routes.json")
	var plans: Array = routes.get("levels", []) if routes is Dictionary else []
	var won := [false]
	Events.victory.connect(func(): won[0] = true)
	Events.stomped.connect(func(_e):
		report["stomps"] += 1
		if mode == "macro":       # the bounce leaves the planned arc: ride it out and re-plan on landing
			queue.clear()
			mode = "air")
	Events.player_respawned.connect(func():
		level_deaths += 1
		queue.clear()
		mode = "air")
	Events.log_event.connect(func(kind, d):
		if kind == "death" and report["events"].size() < 30:
			report["events"].append("L%d death (%s) at %d,%d" % [Game.room_index, d.get("cause", "?"), d.get("x", 0), d.get("y", 0)]))
	Events.level_completed.connect(func(i):
		report["levels"] += 1
		report["per_level"].append({"level": i, "time": snappedf(level.ticks / 60.0, 0.1), "deaths": level_deaths}))
	if plans.is_empty():
		report["events"].append("no data/routes.json: run forge platformer_levels first")
	while not plans.is_empty():
		await get_tree().physics_frame
		if won[0]:
			break
		var dlg = main.dialogue
		if dlg and dlg.active:
			if dlg.choices_box.get_child_count() > 0:
				dlg.choose_index(0)
			else:
				dlg.advance()
			continue
		if main.level != level or (level and level.hero != hero):
			_attach(main.level, plans)
		if level == null or level.done:
			continue
		if level.ticks > int(max_level_time * 60.0):
			report["stuck"] = true
			report["events"].append("level %d timed out (%s at %d,%d)" % [level.index, mode, hero.body.x, hero.body.y])
			break
		if level_deaths > max_level_deaths:
			report["stuck"] = true
			report["events"].append("level %d: %d deaths" % [level.index, level_deaths])
			break
	report["won"] = won[0]
	report["deaths"] = Game.stats["deaths"]
	report["hits"] = Game.stats["damage_taken"]
	report["time"] = snappedf(Game.stats["time"], 0.1)
	report["fireflies"] = "%d/%d" % [Game.coins, main.total_fireflies()]
	report["ok"] = won[0] and not report["stuck"]
	return report

func _attach(lv: Level, plans: Array) -> void:
	level = lv
	hero = lv.hero if lv else null
	policy = {}
	queue.clear()
	mode = "air"
	waited = 0
	level_deaths = 0
	if hero == null:
		return
	for p in plans:
		if p.get("name") == lv.data.get("name"):
			policy = p.get("policy", {})
	if policy.is_empty():
		report["events"].append("no route plan for level %s" % lv.data.get("name"))
	hero.bot_input = _bot_tick

# ------------------------------------------------------------------ per-tick controller (called by the hero)

func _bot_tick() -> Dictionary:
	var b: PixelBody = hero.body
	if hero._hurt_t > 0.0:            # knocked back: the plan is void, ride it out
		queue.clear()
		mode = "air"
	if mode == "macro":
		if not queue.is_empty():
			return _press(queue.pop_front())
		mode = "air"
	if mode == "air" or not b.grounded():
		mode = "air"
		if not b.grounded():
			return _press([0, false])
		var key := b.node_key()
		if key == "":
			return _press([0, false])
		target_x = int(key.get_slice(",", 0)) * 16 + 8
		mode = "settle"
		settle_t = 0
	# settle (Level.settle in forge/platformer.py): walk to the column centre and stop, then take the next move
	var dx := target_x - (b.x + b.rx)
	if (absf(dx) <= 1.0 and b.vx == 0.0) or settle_t > 180:
		return _start_move(b)
	settle_t += 1
	return _press([_settle_x(b, dx), false])

func _settle_x(b: PixelBody, dx: float) -> int:
	var stop := b.vx * b.vx / (2.0 * float(b.P["run_accel"]))
	if absf(dx) <= 1.0:
		return 0
	if dx > 0.0:
		return 1 if (b.vx <= 0.0 or stop < dx - 1.0) else 0
	return -1 if (b.vx >= 0.0 or stop < -dx - 1.0) else 0

func _press(q: Array) -> Dictionary:
	var jh: bool = q[1]
	var d := {"x": int(q[0]), "jump": jh, "pressed": jh and not prev_jump}
	prev_jump = jh
	return d

func _start_move(b: PixelBody) -> Dictionary:
	var key := b.node_key()
	var p: Variant = policy.get(key)
	if p == null:
		# knocked somewhere the plan never stands: walk toward the nearest planned column and try again there
		var n := _nearest_planned(key)
		if n == "":
			return _press([0, false])
		target_x = int(n.get_slice(",", 0)) * 16 + 8
		settle_t = 0
		return _press([_settle_x(b, target_x - (b.x + b.rx)), false])
	var inputs := _expand(p["m"])
	if waited >= MAX_WAIT or _look_ahead(inputs)["hurt"] < 0:
		return _go(inputs)
	# the move runs into an enemy: wait for a gap if standing still is safe, else dodge or stomp
	if _look_ahead(_hold(30, 0, false))["hurt"] < 0:
		if waited == 0:
			report["waits"] += 1
		waited += 1
		return _press([_settle_x(b, target_x - (b.x + b.rx)), false])
	for alt in _dodges():
		if _look_ahead(alt)["hurt"] < 0:
			report["dodges"] += 1
			return _go(alt)
	return _go(inputs)

func _go(inputs: Array) -> Dictionary:
	waited = 0
	queue = inputs.duplicate()
	mode = "macro"
	if queue.is_empty():
		mode = "air"
		return _press([0, false])
	return _press(queue.pop_front())

func _expand(macro: Array) -> Array:
	var out := []
	for seg in macro:
		out.append_array(_hold(int(seg[0]), int(seg[1]), bool(seg[2])))
	return out

func _hold(n: int, x: int, jump: bool) -> Array:
	var out := []
	for i in n:
		out.append([x, jump])
	return out

func _dodges() -> Array:
	var out := [_hold(30, 0, true), _hold(11, 0, true)]
	for d in [1, -1]:
		out.append(_hold(30, d, true) + _hold(30, d, false))
		out.append(_hold(14, d, false))
	return out

func _nearest_planned(key: String) -> String:
	var tx := int(hero.body.x) >> 4
	var ty := int(hero.body.y) >> 4
	if key != "":
		tx = int(key.get_slice(",", 0))
		ty = int(key.get_slice(",", 1))
	var best := ""
	var bd := 1 << 30
	for k in policy:
		var d := absi(int(k.get_slice(",", 0)) - tx) + 4 * absi(int(k.get_slice(",", 1)) - ty)
		if d < bd:
			bd = d
			best = k
	return best

# ------------------------------------------------------------------ look-ahead

func _clone(b: PixelBody) -> PixelBody:
	var c := PixelBody.new(b.grid, b.P, b.x, b.y)
	c.rx = b.rx
	c.ry = b.ry
	c.vx = b.vx
	c.vy = b.vy
	c.coyote = b.coyote
	c.buffer = b.buffer
	c.var_t = b.var_t
	c.var_speed = b.var_speed
	return c

## Replays `inputs` (then falls with no input until grounded) on a copy of the hero against every nearby enemy's
## predicted path, with the Level's touch rules. Returns the first tick of a hit ("hurt") or a stomp, -1 if none.
func _look_ahead(inputs: Array) -> Dictionary:
	var res := {"hurt": -1, "stomp": -1}
	var b := _clone(hero.body)
	var n := inputs.size() + LOOK_FALL
	var paths := []
	for e in level.critters:
		if is_instance_valid(e) and not e.dead and absi(int(e.x) - b.x) < 240:
			paths.append(e.predict(n))
	if paths.is_empty():
		return res
	var prev := prev_jump
	var inv: float = hero.invuln
	for k in n:
		var ix := 0
		var jh := false
		if k < inputs.size():
			ix = inputs[k][0]
			jh = inputs[k][1]
		elif b.grounded():
			break
		b.step(ix, jh and not prev, jh)
		prev = jh
		inv -= PixelBody.DT
		var hr := b.rect()
		for path in paths:
			var er: Rect2i = path[k]
			if hr.intersects(er):
				if b.vy > 0.0 and b.y - er.position.y <= 6:
					res["stomp"] = k
					return res
				if inv <= 0.0:
					res["hurt"] = k
					return res
	return res
