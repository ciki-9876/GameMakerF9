extends RefCounted
## Smoke tests every free-creation project starts with: data loads, the main scene builds, UI strings exist.
## Add test_<system>.gd files next to it as the game's own systems are written.

func test_project_manifest(t) -> void:
	t.ok(str(Data.project().get("title", "")) != "", "project.json has a title")

func test_main_scene_builds(t) -> void:
	var s: Node = load("res://scenes/main.tscn").instantiate()
	t.ok(s != null, "main scene instantiates")
	s.free()

func test_strings(t) -> void:
	var s: Dictionary = Data.table("strings")
	for k in ["title.name", "menu.start", "start.hint"]:
		t.ok(s.has(k), "string %s" % k)
