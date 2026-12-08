extends RefCounted
## Localization and settings (SYS-UI), platformer strings.

func test_strings_complete(t) -> void:
	var s: Dictionary = Data.table("strings")
	t.ok(s.size() >= 20, "string table loaded")
	for id in s:
		for l in Settings.LANGS:
			t.ok(str(s[id].get(l, "")) != "", "%s has %s" % [id, l])
	for id in ["level.clear", "run.fireflies", "run.deaths", "run.time", "run.won", "run.press_e", "menu.start"]:
		t.ok(s.has(id), "string %s defined" % id)

func test_language_switch(t) -> void:
	Settings.set_value("lang", "en", false)
	t.eq(TranslationServer.translate("menu.start"), "Start", "english")
	t.ok(TranslationServer.translate("run.fireflies") % [3, 9] != TranslationServer.translate("run.fireflies"), "format placeholder")
	var lv: Array = Data.table("levels").get("levels", [])
	if not lv.is_empty() and lv[0].has("title_en"):
		t.eq(Loc.field(lv[0], "title"), str(lv[0]["title_en"]), "level title in english")
	Settings.set_value("lang", "zh", false)
	t.eq(TranslationServer.translate("menu.start"), "开始游戏", "chinese")
	if not lv.is_empty():
		t.eq(Loc.field(lv[0], "title"), str(lv[0]["title"]), "level title in chinese")

func test_settings_apply_and_save(t) -> void:
	var old: Dictionary = Settings.values.duplicate()
	Settings.slot = "test_settings"
	Settings.set_value("music", 3)
	t.ok(abs(Audio.bus_level("Music") - 0.3) < 0.01, "music bus at 30%")
	Settings.set_value("sfx", 0)
	t.ok(AudioServer.is_bus_mute(AudioServer.get_bus_index("SFX")), "sfx 0 mutes")
	Settings.set_value("music", 99)
	t.eq(int(Settings.get_value("music")), 10, "clamped to 10")
	var d: Dictionary = Save.load_slot("test_settings")
	t.eq(int(d.get("music", -1)), 10, "saved to disk")
	Settings.values = old
	Settings.slot = "settings"
	Settings.apply()

func test_dialogue_translations(t) -> void:
	var files := DirAccess.get_files_at("res://data/dialogue")
	if files.is_empty():
		return
	var g: Dictionary = Data.load_json("res://data/dialogue/" + files[0])
	var n: Dictionary = g["nodes"][g["start"]]
	while n.has("branch") and not n.has("text"):
		n = g["nodes"][n.get("next", "")] if n.get("next", "") != "" else {}
	Settings.set_value("lang", "en", false)
	t.ok(Loc.field(n, "text") != str(n.get("text", "")) and Loc.field(n, "text") != "", "english line used")
	Settings.set_value("lang", "zh", false)
	t.eq(Loc.field(n, "text"), str(n.get("text", "")), "chinese line used")
