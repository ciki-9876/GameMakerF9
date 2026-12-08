extends Node
## Meta progression across runs (Hades mirror / Rogue Legacy manor): ember shards earned per run, upgrade levels,
## lifetime stats. Rules and prices come from data/upgrades.json + data/meta.json; saved to user://<slot>.json.

var shards := 0
var levels := {}            ## upgrade id -> level
var runs := 0
var wins := 0
var best_room := 0
var last_earned := 0
var slot := "meta"

func _ready() -> void:
	slot = str(rules().get("save_slot", "meta"))
	load_meta()

func rules() -> Dictionary:
	return Data.table("meta")

func load_meta() -> void:
	var d: Dictionary = Save.load_slot(slot)
	shards = int(d.get("shards", 0))
	levels = d.get("levels", {})
	runs = int(d.get("runs", 0))
	wins = int(d.get("wins", 0))
	best_room = int(d.get("best_room", 0))

func save_meta() -> void:
	Save.save_slot(slot, {"shards": shards, "levels": levels, "runs": runs, "wins": wins, "best_room": best_room})

func reset(new_slot := "meta") -> void:
	slot = new_slot
	shards = 0
	levels = {}
	runs = 0
	wins = 0
	best_room = 0

## Shards for a finished run (death or victory); saves immediately.
func end_run(won: bool, rooms_cleared: int, kills: int) -> int:
	var r := rules()
	last_earned = int(rooms_cleared * float(r.get("shards_per_room", 3)) + kills * float(r.get("shards_per_kill", 0.5))
		+ (float(r.get("shards_win", 15)) if won else 0.0))
	shards += last_earned
	runs += 1
	wins += 1 if won else 0
	best_room = max(best_room, rooms_cleared)
	save_meta()
	return last_earned

func level(id: String) -> int:
	return int(levels.get(id, 0))

## Price of the next level, or -1 when maxed.
func next_cost(id: String) -> int:
	var costs: Array = Data.row("upgrades", id).get("costs", [])
	var lv := level(id)
	return int(costs[lv]) if lv < costs.size() else -1

func buy(id: String) -> bool:
	var c := next_cost(id)
	if c < 0 or shards < c:
		return false
	shards -= c
	levels[id] = level(id) + 1
	save_meta()
	return true

## Apply upgrade levels onto a player parameter dict (mul first, then add), like items do.
func apply(cfg: Dictionary) -> Dictionary:
	for id in levels:
		var up: Dictionary = Data.row("upgrades", id)
		var n := int(levels[id])
		for k in up.get("mul", {}):
			cfg[k] = float(cfg.get(k, 0.0)) * pow(float(up["mul"][k]), n)
		for k in up.get("add", {}):
			cfg[k] = cfg.get(k, 0) + up["add"][k] * n
	return cfg
