extends RefCounted
## Localization and settings (SYS-UI).

func test_strings_complete(t) -> void:
	var s: Dictionary = Data.table("strings")
	t.ok(s.size() >= 20, "string table loaded")
	for id in s:
		for l in Settings.LANGS:
			t.ok(str(s[id].get(l, "")) != "", "%s has %s" % [id, l])

func test_language_switch(t) -> void:
	Settings.set_value("lang", "en", false)
	t.eq(TranslationServer.translate("menu.start"), "Start", "english")
	t.eq(Loc.field(Data.row("items", "whetstone"), "name"), "Whetstone", "data row english name")
	Settings.set_value("lang", "zh", false)
	t.eq(TranslationServer.translate("menu.start"), "开始游戏", "chinese")
	t.eq(Loc.field(Data.row("items", "whetstone"), "name"), "磨刀石", "data row chinese name")
	t.eq(TranslationServer.translate("hud.room") % 3, "第 3 间", "format placeholder")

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

func test_menu_adjust(t) -> void:
	Settings.slot = "test_settings"
	var m := Menu.new().setup("menu.settings", [{"key": "set.music", "setting": "music", "kind": "level"},
		{"key": "set.language", "setting": "lang", "kind": "choice", "choices": Settings.LANGS}])
	var v := int(Settings.get_value("music"))
	m.adjust(0, -1)
	t.eq(int(Settings.get_value("music")), max(0, v - 1), "left lowers music")
	m.adjust(1, 1)
	t.eq(str(Settings.get_value("lang")), "en", "right cycles language")
	m.adjust(1, 1)
	t.eq(str(Settings.get_value("lang")), "zh", "and back")
	m.free()
	Settings.set_value("music", v)
	Settings.slot = "settings"

func test_dialogue_translations(t) -> void:
	var g: Dictionary = Data.load_json("res://data/dialogue/keeper_intro.json")
	var n: Dictionary = g["nodes"][g["start"]]
	while n.has("branch") and not n.has("text"):
		n = g["nodes"][n.get("next", "")] if n.get("next", "") != "" else {}
	Settings.set_value("lang", "en", false)
	t.ok(Loc.field(n, "text") != str(n.get("text", "")) and Loc.field(n, "text") != "", "english line used")
	Settings.set_value("lang", "zh", false)
	t.eq(Loc.field(n, "text"), str(n.get("text", "")), "chinese line used")
