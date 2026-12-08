extends RefCounted
## Meta progression: shard payout, buying upgrades, upgrades applied to a new run, save/load round trip.

func test_payout(t) -> void:
	Meta.reset("test_meta")
	var r: Dictionary = Meta.rules()
	var n := Meta.end_run(false, 3, 4)
	t.eq(n, int(3 * float(r["shards_per_room"]) + 4 * float(r["shards_per_kill"])), "death payout")
	var w := Meta.end_run(true, 6, 10)
	t.eq(w, int(6 * float(r["shards_per_room"]) + 10 * float(r["shards_per_kill"]) + float(r["shards_win"])), "win payout")
	t.eq(Meta.shards, n + w, "shards banked")
	t.eq(Meta.runs, 2, "runs counted")
	t.eq(Meta.wins, 1, "wins counted")
	t.eq(Meta.best_room, 6, "best room")

func test_buy_and_apply(t) -> void:
	Meta.reset("test_meta")
	var base: Dictionary = Data.row("player", "player")
	var c := Meta.next_cost("vigor")
	Meta.shards = c - 1
	t.eq(Meta.buy("vigor"), false, "too poor")
	Meta.shards = 500
	t.eq(Meta.buy("vigor"), true, "buy vigor")
	t.eq(Meta.shards, 500 - c, "price paid")
	t.eq(Meta.level("vigor"), 1, "level 1")
	Meta.buy("purse")
	Meta.buy("edge")
	Meta.buy("edge")
	Game.new_run(7)
	t.eq(Game.max_hp, int(base["max_hp"]) + 1, "vigor raises max hp")
	t.eq(Game.hp, Game.max_hp, "starts full")
	t.eq(Game.coins, 8, "purse gives start coins")
	t.ok(abs(float(Game.player_cfg()["attack_cooldown"]) - float(base["attack_cooldown"]) * 0.81) < 0.001, "edge x0.9 twice")
	while Meta.next_cost("vigor") >= 0:
		Meta.buy("vigor")
	t.eq(Meta.buy("vigor"), false, "cannot buy past max level")

func test_save_round_trip(t) -> void:
	Meta.reset("test_meta")
	Meta.shards = 33
	Meta.levels = {"edge": 2}
	Meta.runs = 4
	Meta.save_meta()
	Meta.shards = 0
	Meta.levels = {}
	Meta.load_meta()
	t.eq(Meta.shards, 33, "shards saved")
	t.eq(Meta.level("edge"), 2, "levels saved")
	t.eq(Meta.runs, 4, "runs saved")
	Meta.reset("test_meta")
	Meta.save_meta()
	Game.new_run(1)
