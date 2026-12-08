extends Node
## JSON save slots in user://.

func save_slot(slot: String, data: Dictionary) -> bool:
	var f := FileAccess.open("user://%s.json" % slot, FileAccess.WRITE)
	if f == null:
		return false
	f.store_string(JSON.stringify(data, "\t"))
	return true

func load_slot(slot: String) -> Dictionary:
	var path := "user://%s.json" % slot
	if not FileAccess.file_exists(path):
		return {}
	var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	return v if v is Dictionary else {}

func snapshot() -> Dictionary:
	return {"coins": Game.coins, "keys": Game.keys, "hp": Game.hp, "max_hp": Game.max_hp,
		"room_index": Game.room_index, "flags": Game.flags}

func restore(d: Dictionary) -> void:
	for k in ["coins", "keys", "hp", "max_hp", "room_index"]:
		if d.has(k):
			Game.set(k, int(d[k]))
	Game.flags = d.get("flags", {})
	Events.player_stats_changed.emit()
