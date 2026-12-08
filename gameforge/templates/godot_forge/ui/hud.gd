extends CanvasLayer
## Hearts, coins, keys, room counter. Uses the ember UI kit icons and bitmap font theme.

var hearts: HBoxContainer
var coins: Label
var keys_l: Label
var room_l: Label
var heart_full: Texture2D
var heart_empty: Texture2D
var plate: NinePatchRect
var room_plate: NinePatchRect
var items_row: HBoxContainer
var toast_l: Label

## Stone 9-slice plate from the UI kit behind HUD groups, so icons stay readable over torches and busy floors
## (Enter the Gungeon / Dead Cells keep HUD on a solid backing).
func _plate(root: Control, pos: Vector2, size: Vector2) -> NinePatchRect:
	var n := NinePatchRect.new()
	n.texture = load(Data.ui("panel.png"))
	n.patch_margin_left = 6
	n.patch_margin_right = 6
	n.patch_margin_top = 6
	n.patch_margin_bottom = 6
	n.position = pos
	n.size = size
	n.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(n)
	return n

func _ready() -> void:
	layer = 10
	var theme_res: Theme = Data.theme()
	var root := Control.new()
	root.theme = theme_res
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	plate = _plate(root, Vector2(1, 1), Vector2(80, 42))
	room_plate = _plate(root, Vector2(244, 1), Vector2(75, 18))
	heart_full = load(Data.ui("icon_heart.png"))
	heart_empty = load(Data.ui("icon_heart_empty.png"))
	hearts = HBoxContainer.new()
	hearts.position = Vector2(6, 6)
	hearts.add_theme_constant_override("separation", 2)
	root.add_child(hearts)
	coins = _icon_label(root, Data.ui("icon_coin.png"), Vector2(6, 20))
	keys_l = _icon_label(root, Data.ui("icon_key.png"), Vector2(6, 32))
	room_l = Label.new()
	room_l.position = Vector2(254, 3)
	root.add_child(room_l)
	items_row = HBoxContainer.new()
	items_row.position = Vector2(6, 44)
	items_row.add_theme_constant_override("separation", 2)
	root.add_child(items_row)
	toast_l = Label.new()
	toast_l.position = Vector2(0, 150)
	toast_l.size = Vector2(320, 14)
	toast_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toast_l.visible = false
	root.add_child(toast_l)
	Events.toast.connect(_toast)
	Events.player_stats_changed.connect(refresh)
	refresh()

func _icon_label(root: Control, icon: String, pos: Vector2) -> Label:
	var t := TextureRect.new()
	t.texture = load(icon)
	t.position = pos
	root.add_child(t)
	var l := Label.new()
	l.position = pos + Vector2(12, -3)   # 10px font: baseline sits 3px higher than the 5x7 font
	root.add_child(l)
	return l

func refresh() -> void:
	for c in hearts.get_children():
		c.queue_free()
	for i in Game.max_hp:
		var t := TextureRect.new()
		t.texture = heart_full if i < Game.hp else heart_empty
		hearts.add_child(t)
	coins.text = str(Game.coins)
	keys_l.text = str(Game.keys)
	room_l.text = tr("hud.room") % (Game.room_index + 1)
	for c in items_row.get_children():
		c.queue_free()
	for id in Game.items:
		var t := TextureRect.new()
		t.texture = load(Data.ui("icon_%s.png" % Data.row("items", id).get("icon", "potion")))
		items_row.add_child(t)
	plate.size = Vector2(max(40, max(Game.max_hp, Game.items.size()) * 12 + 8), 42 if Game.items.is_empty() else 58)

func _toast(t: String) -> void:
	toast_l.text = t
	toast_l.visible = true
	await get_tree().create_timer(1.2, true, false, true).timeout
	toast_l.visible = false
