extends CanvasLayer
## Platformer HUD (SYS-UI): hearts, fireflies this level, falls; level name and timer on the right.
## UI kit plates keep icons readable over the bright dusk sky.

var hearts: HBoxContainer
var flies_l: Label
var deaths_l: Label
var level_l: Label
var time_l: Label
var heart_full: Texture2D
var heart_empty: Texture2D
var toast_l: Label

func _plate(root: Control, pos: Vector2, size: Vector2) -> NinePatchRect:
	var n := NinePatchRect.new()
	n.texture = load(Data.ui("panel.png"))
	for m in ["patch_margin_left", "patch_margin_right", "patch_margin_top", "patch_margin_bottom"]:
		n.set(m, 6)
	n.position = pos
	n.size = size
	n.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(n)
	return n

func _icon_label(root: Control, tex_path: String, pos: Vector2) -> Label:
	var t := TextureRect.new()
	t.texture = load(tex_path) if ResourceLoader.exists(tex_path) else null
	t.position = pos
	t.stretch_mode = TextureRect.STRETCH_KEEP
	root.add_child(t)
	var l := Label.new()
	l.position = pos + Vector2(14, -2)
	root.add_child(l)
	return l

func _ready() -> void:
	layer = 10
	var root := Control.new()
	root.theme = Data.theme()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	_plate(root, Vector2(1, 1), Vector2(86, 30))
	_plate(root, Vector2(222, 1), Vector2(97, 30))
	heart_full = load(Data.ui("icon_heart.png"))
	heart_empty = load(Data.ui("icon_heart_empty.png"))
	hearts = HBoxContainer.new()
	hearts.position = Vector2(6, 5)
	hearts.add_theme_constant_override("separation", 2)
	root.add_child(hearts)
	flies_l = _icon_label(root, Data.ui("icon_firefly.png"), Vector2(6, 18))
	deaths_l = _icon_label(root, Data.ui("icon_skull.png"), Vector2(48, 18))
	level_l = Label.new()
	level_l.position = Vector2(227, 3)
	level_l.size = Vector2(88, 12)
	level_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	level_l.clip_text = true
	root.add_child(level_l)
	time_l = Label.new()
	time_l.position = Vector2(227, 16)
	time_l.size = Vector2(88, 12)
	time_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	time_l.modulate = Color(1, 1, 1, 0.8)
	root.add_child(time_l)
	toast_l = Label.new()
	toast_l.position = Vector2(0, 150)
	toast_l.size = Vector2(320, 14)
	toast_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toast_l.visible = false
	root.add_child(toast_l)
	Events.player_stats_changed.connect(refresh)
	Events.toast.connect(func(t):
		toast_l.text = t
		toast_l.visible = true
		get_tree().create_timer(1.6).timeout.connect(func(): toast_l.visible = false))
	Settings.changed.connect(refresh)
	refresh()

func refresh() -> void:
	for c in hearts.get_children():
		c.queue_free()
	for i in Game.max_hp:
		var t := TextureRect.new()
		t.texture = heart_full if i < Game.hp else heart_empty
		hearts.add_child(t)
	flies_l.text = "%d/%d" % [Game.coins - Game.level_start_coins, Game.level_fireflies]
	deaths_l.text = str(Game.stats.get("deaths", 0))
	var main := get_parent()
	if main and main.has_method("level_title"):
		level_l.text = main.level_title(Game.room_index)
	_process(0.0)

func _process(_d: float) -> void:
	var t := int(Game.stats.get("time", 0.0))
	time_l.text = "%d:%02d" % [t / 60, t % 60]
