extends Node
## Playtest bot: plays the whole run like a simple player (chase nearest enemy, attack in range, dodge
## enemy wind-ups, open chests, talk to NPCs, walk into the exit). Detects deaths, softlocks and timeouts.

var max_room_time := 60.0   ## game seconds per room before we call it stuck
const BLOCK := "#TBDoIcpFC$"

## Grid BFS over the room layout; returns the direction toward the next cell on the shortest path.
func path_dir(room: Room, from: Vector2, to: Vector2) -> Vector2:
	var lay: Array = room.layout
	var s := Vector2i(int(from.x) / 16, int(from.y) / 16)
	var g := Vector2i(int(to.x) / 16, int(to.y) / 16)
	if s == g:
		return (to - from).normalized()
	var prev := {s: s}
	var q: Array = [s]
	while q.size() > 0:
		var c: Vector2i = q.pop_front()
		if c == g:
			break
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n: Vector2i = c + d
			if n.y < 0 or n.y >= lay.size() or n.x < 0 or n.x >= lay[n.y].length() or prev.has(n):
				continue
			if n != g and BLOCK.contains(lay[n.y][n.x]):
				continue
			prev[n] = c
			q.append(n)
	if not prev.has(g):
		return (to - from).normalized()
	var cur := g
	while prev[cur] != s:
		cur = prev[cur]
	var target := Vector2(cur.x * 16 + 8, cur.y * 16 + 10)
	return (target - from).normalized()

func run(main: Node) -> Dictionary:
	var log := {"rooms_cleared": 0, "deaths": 0, "events": [], "stuck": false, "timeouts": 0}
	var died := [false]
	var won := [false]
	Events.game_over.connect(func(): died[0] = true; log["events"].append("died in room %d" % Game.room_index))
	Events.victory.connect(func(): won[0] = true)
	log["hurt_by"] = {}
	log["bought"] = []
	Events.item_gained.connect(func(id): log["bought"].append(id))
	Events.damage_dealt.connect(func(t, a, src):
		if t == Game.player or (t and t.get_parent() == Game.player):
			var k := "%s@r%d" % [(src.get("cfg").get("id", src.name) if src and src.get("cfg") is Dictionary else (src.name if src else "?")), Game.room_index]
			log["hurt_by"][k] = log["hurt_by"].get(k, 0) + a)
	Events.room_cleared.connect(func(_r): log["rooms_cleared"] += 1)
	var t_room := 0.0
	var last_room := -1
	var last_pos := Vector2.ZERO
	var still := 0.0
	var talked := {}
	var total := 0.0
	while total < 400.0:
		await get_tree().physics_frame
		var dt := get_physics_process_delta_time()
		total += dt
		if won[0] or died[0]:
			break
		var dlg = main.dialogue
		if dlg.active:
			if Game.player and is_instance_valid(Game.player):
				Game.player.bot_input = {"move": Vector2.ZERO, "aim": Game.player.facing, "attack": false, "roll": false, "interact": false}
			t_room += dt
			if dlg.choices_box.get_child_count() > 0:
				dlg.choose_index(0)
			else:
				dlg.advance()
			if t_room > max_room_time:
				log["stuck"] = true
				log["events"].append("stuck in dialogue")
				break
			continue
		var room: Room = main.room
		var p: Player = Game.player
		if room == null or p == null or not is_instance_valid(p):
			continue
		if Game.room_index != last_room:
			last_room = Game.room_index
			t_room = 0.0
		t_room += dt
		if t_room > max_room_time:
			log["timeouts"] += 1
			log["stuck"] = true
			log["events"].append("room %d timed out after %ds" % [Game.room_index, int(t_room)])
			break
		var target: Node2D = null
		var best := 1e9
		for e in get_tree().get_nodes_in_group("enemies"):
			if is_instance_valid(e) and e.state != "dead":
				var d: float = e.global_position.distance_to(p.global_position)
				if d < best:
					best = d
					target = e
		var inp := {"move": Vector2.ZERO, "aim": p.facing, "attack": false, "roll": false, "interact": false}
		var heart = null
		if Game.hp < Game.max_hp:
			for h in get_tree().get_nodes_in_group("pickups"):
				if is_instance_valid(h) and h.kind == "heart":
					heart = h
					break
		if target:
			var to: Vector2 = target.global_position - p.global_position
			inp["aim"] = to.normalized()
			var reach: float = float(target.cfg.get("attack_range", 18)) + 14.0
			if target.state == "windup" and best < reach:
				# step out of the swing: roll sideways-and-back, then punish during recover
				inp["move"] = (-to.normalized() + to.normalized().orthogonal()).normalized()
				inp["roll"] = target.state_time > float(target.cfg.get("windup", 0.4)) * 0.45
			elif target.state == "strike" and best < reach:
				inp["move"] = -to.normalized()
			elif heart and Game.hp <= 2 and target.state != "recover":
				inp["move"] = path_dir(room, p.global_position, heart.global_position)
			elif int(target.cfg.get("contact_damage", 0)) > 0 and best < 13.0:
				# a body-contact enemy is on top of us: back off (roll if it keeps coming)
				inp["move"] = -to.normalized()
				inp["roll"] = best < 9.0
			else:
				if best < 22.0:
					inp["attack"] = true
				if best > 19.0:
					inp["move"] = path_dir(room, p.global_position, target.global_position) if best > 40.0 else to.normalized()
		else:
			var goal = heart
			for n in ([] if heart else get_tree().get_nodes_in_group("interactable")):
				if not talked.has(n.get_instance_id()):
					goal = n
					break
			if goal:
				var to2: Vector2 = goal.global_position - p.global_position
				if goal == heart:
					inp["move"] = path_dir(room, p.global_position, goal.global_position)
				elif to2.length() < 18.0:
					inp["interact"] = true
					talked[goal.get_instance_id()] = true
				else:
					inp["move"] = path_dir(room, p.global_position, goal.global_position)
			elif room.cleared and room.exits.size() > 0:
				inp["move"] = path_dir(room, p.global_position, room.global_position + room.exits[0])
		p.bot_input = inp
		if p.global_position.distance_to(last_pos) < 0.5 and inp["move"] != Vector2.ZERO:
			still += dt
			if still > 6.0:
				log["stuck"] = true
				log["events"].append("stuck at %s room %d" % [str(p.global_position), Game.room_index])
				break
		else:
			still = 0.0
		last_pos = p.global_position
	if not (won[0] or died[0] or log["stuck"]):
		log["events"].append("run ended without result after %ds" % int(total))
	log["won"] = won[0]
	log["died"] = died[0]
	log["game_time"] = round(total)
	log["stats"] = Game.stats.duplicate()
	log["hp_left"] = Game.hp
	log["coins"] = Game.coins
	log["ok"] = won[0] and not log["stuck"]
	return log
