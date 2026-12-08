extends Node
## Localization (SYS-UI): builds Godot Translations from data/strings.json ({id, zh, en, ...}) so tr("menu.start")
## works everywhere. Data rows with name/desc get the localized column via Loc.field(row, "name").

var lang := "zh"

func _ready() -> void:
	var langs := {}
	for id in Data.table("strings"):
		var row: Dictionary = Data.row("strings", id)
		for k in row:
			if k != "id":
				if not langs.has(k):
					var t := Translation.new()
					t.locale = k
					langs[k] = t
				langs[k].add_message(id, str(row[k]))
	for k in langs:
		TranslationServer.add_translation(langs[k])
	set_lang(str(Settings.get_value("lang")))

func set_lang(l: String) -> void:
	lang = l
	TranslationServer.set_locale(l)

## Localized column of a data row: row["name_en"] when lang is en, else row["name"].
func field(row: Dictionary, key: String) -> String:
	if lang != "zh" and row.has(key + "_" + lang):
		return str(row[key + "_" + lang])
	return str(row.get(key, ""))
