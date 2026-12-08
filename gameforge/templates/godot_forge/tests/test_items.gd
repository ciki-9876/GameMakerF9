extends RefCounted
## Items, shop purchases and run reset.

func test_items_table(t) -> void:
	var items: Dictionary = Data.table("items")
	t.ok(items.size() >= 3, "at least 3 items")
	for id in items:
		var it: Dictionary = items[id]
		t.ok(it.has("name") and it.has("price") and it.has("icon"), "%s has name/price/icon" % id)
		t.ok(ResourceLoader.exists(Data.ui("icon_%s.png" % it["icon"])), "%s icon exists" % id)
		for k in it.get("add", {}).keys() + it.get("mul", {}).keys():
			t.ok(Data.row("player", "player").has(k), "%s changes a real player parameter (%s)" % [id, k])

func test_buy_changes_stats_and_coins(t) -> void:
	Game.new_run(1)
	var base: Dictionary = Game.player_cfg()
	Game.coins = 5
	t.eq(Game.buy("whetstone", 16), false, "cannot buy when poor")
	t.eq(Game.coins, 5, "coins untouched when too poor")
	Game.coins = 40
	t.eq(Game.buy("whetstone", 16), true, "buy whetstone")
	t.eq(Game.coins, 24, "price paid")
	t.eq(int(Game.player_cfg()["attack_damage"]), int(base["attack_damage"]) + 1, "damage +1")
	Game.buy("swift_boots", 12)
	t.ok(abs(float(Game.player_cfg()["speed"]) - float(base["speed"]) * 1.15) < 0.01, "speed x1.15")
	var mh := Game.max_hp
	Game.buy("heart_vessel", 0)
	t.eq(Game.max_hp, mh + 1, "max hp +1")
	t.eq(Game.hp, Game.max_hp, "heart vessel also heals")

func test_consumable_not_kept_and_reset(t) -> void:
	Game.new_run(2)
	Game.hp = 1
	Game.add_item("potion")
	t.eq(Game.hp, 3, "potion heals 2")
	t.ok(not Game.items.has("potion"), "consumables are not kept")
	Game.add_item("iron_buckler")
	Game.new_run(3)
	t.eq(Game.items.size(), 0, "new run clears items")
