extends Node
## Headless test runner. Unit tests: res://tests/test_*.gd (RefCounted, methods test_*; use the `t` helper).
## Playtest bots: res://tests/bot_*.gd (Node with `func run(main: Node) -> Dictionary`, may await).
## Writes res://tests/_results.json and quits. Args after "--": filter=<substring>

var results := {"unit": [], "bots": [], "passed": true}

class T:
	var failures: Array = []
	func ok(cond: bool, msg: String = "") -> void:
		if not cond:
			failures.append(msg if msg != "" else "assertion failed")
	func eq(a: Variant, b: Variant, msg: String = "") -> void:
		if a != b:
			failures.append("%s expected %s got %s" % [msg, str(b), str(a)])

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var filt := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("filter="):
			filt = a.substr(7)
	await get_tree().process_frame
	Meta.reset("test_meta")   # tests never touch the player's real save
	var files := DirAccess.get_files_at("res://tests")
	for f in files:
		if f.begins_with("test_") and f.ends_with(".gd") and (filt == "" or filt in f):
			_run_unit("res://tests/" + f)
	for f in files:
		if f.begins_with("bot_") and f.ends_with(".gd") and (filt == "" or filt in f):
			await _run_bot("res://tests/" + f)
	var path := ProjectSettings.globalize_path("res://tests/_results.json")
	var fa := FileAccess.open(path, FileAccess.WRITE)
	fa.store_string(JSON.stringify(results, "\t"))
	fa.close()
	print("TESTS ", "PASSED" if results["passed"] else "FAILED")
	get_tree().quit(0 if results["passed"] else 1)

func _run_unit(path: String) -> void:
	var s: GDScript = load(path)
	var inst = s.new()
	for m in inst.get_method_list():
		var n: String = m["name"]
		if not n.begins_with("test_"):
			continue
		var t := T.new()
		inst.call(n, t)
		var ok := t.failures.is_empty()
		results["unit"].append({"file": path.get_file(), "test": n, "ok": ok, "failures": t.failures})
		if not ok:
			results["passed"] = false

func _run_bot(path: String) -> void:
	Meta.reset("test_meta")   # bots play with no meta upgrades so results stay comparable
	Game.new_run(12345)
	Engine.time_scale = 4.0
	Engine.max_physics_steps_per_frame = 16
	var main: Node = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	var bot = load(path).new()
	bot.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(bot)
	var r: Dictionary = await bot.run(main)
	r["file"] = path.get_file()
	results["bots"].append(r)
	if not r.get("ok", false):
		results["passed"] = false
	get_tree().paused = false
	Feel.clear()
	Engine.time_scale = 1.0
	bot.queue_free()
	main.queue_free()
	await get_tree().process_frame
