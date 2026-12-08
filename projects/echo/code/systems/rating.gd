extends RefCounted
## Cave results (SYS-CRYSTAL-EXIT): silent wings from the number of pings, and the campaign order of caves.

## 3 wings for pings <= rating_3, 2 for <= rating_2, else 1.
static func wings(pings: int, cave: Dictionary) -> int:
	if pings <= int(cave.get("rating_3", 0)):
		return 3
	if pings <= int(cave.get("rating_2", 0)):
		return 2
	return 1

static func format_time(seconds: float) -> String:
	var s := int(seconds)
	return "%d:%02d" % [s / 60, s % 60]

## Cave ids in play order (order >= 1; the test cave has order 0).
static func campaign() -> Array:
	var rows: Array = []
	for r in Data.table("caves").values():
		if int(r.get("order", 0)) >= 1:
			rows.append(r)
	rows.sort_custom(func(a, b): return int(a["order"]) < int(b["order"]))
	return rows.map(func(r): return str(r["id"]))
