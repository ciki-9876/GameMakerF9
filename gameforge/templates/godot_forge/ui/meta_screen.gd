extends CanvasLayer
## "余烬祭坛" between runs (Hades mirror): spend ember shards on permanent upgrades. Keys 1-4 buy, E starts a run.

signal start_run

var root: Control
var rows: VBoxContainer
var shards_l: Label
var stats_l: Label
var ids: Array = []

func _ready() -> void:
	layer = 40
	process_mode = Node.PROCESS_MODE_ALWAYS
	root = Control.new()
	root.theme = Data.theme()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(root)
	var dim := ColorRect.new()
	dim.color = Color(0.094, 0.078, 0.145, 0.92)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(dim)
	var panel := NinePatchRect.new()
	panel.texture = load(Data.ui("panel.png"))
	for m in ["patch_margin_left", "patch_margin_right", "patch_margin_top", "patch_margin_bottom"]:
		panel.set(m, 6)
	panel.position = Vector2(40, 24)
	panel.size = Vector2(240, 134)
	root.add_child(panel)
	var title := _label(tr("altar.title"), Vector2(40, 28), 240)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	shards_l = _label("", Vector2(52, 44), 216)
	stats_l = _label("", Vector2(52, 44), 216)
	stats_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	rows = VBoxContainer.new()
	rows.position = Vector2(52, 62)
	rows.add_theme_constant_override("separation", 3)
	root.add_child(rows)
	var hint := _label(tr("altar.hint"), Vector2(40, 140), 240)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hint.modulate = Color(1, 1, 1, 0.7)
	ids = Data.table("upgrades").keys()
	refresh()

func _label(t: String, pos: Vector2, w: float) -> Label:
	var l := Label.new()
	l.text = t
	l.position = pos
	l.size = Vector2(w, 12)
	root.add_child(l)
	return l

func refresh() -> void:
	shards_l.text = tr("altar.shards") % Meta.shards
	stats_l.text = tr("altar.stats") % [Meta.runs + 1, Meta.wins]
	for c in rows.get_children():
		c.free()
	for i in ids.size():
		var id: String = ids[i]
		var up: Dictionary = Data.row("upgrades", id)
		var lv := Meta.level(id)
		var mx: int = up.get("costs", []).size()
		var cost := Meta.next_cost(id)
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 4)
		var icon := TextureRect.new()
		icon.texture = load(Data.ui("icon_%s.png" % up.get("icon", "coin")))
		icon.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.custom_minimum_size = Vector2(14, 14)
		h.add_child(icon)
		var name_l := Label.new()
		name_l.text = "%d %s" % [i + 1, Loc.field(up, "name")]
		name_l.custom_minimum_size = Vector2(44, 0)
		h.add_child(name_l)
		var pips := Label.new()
		pips.text = "●".repeat(lv) + "○".repeat(mx - lv)
		pips.custom_minimum_size = Vector2(34, 0)
		h.add_child(pips)
		var d := Label.new()
		d.text = Loc.field(up, "desc")
		d.custom_minimum_size = Vector2(90, 0)
		d.modulate = Color(1, 1, 1, 0.75)
		h.add_child(d)
		var c := Label.new()
		c.text = tr("altar.max") if cost < 0 else str(cost)
		c.modulate = Color(1, 0.85, 0.4) if cost >= 0 and Meta.shards >= cost else Color(1, 1, 1, 0.45)
		h.add_child(c)
		rows.add_child(h)

func buy_index(i: int) -> bool:
	if i < 0 or i >= ids.size():
		return false
	var ok := Meta.buy(ids[i])
	if ok:
		Audio.play("powerup")
	refresh()
	return ok

func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.physical_keycode >= KEY_1 and e.physical_keycode <= KEY_9:
		buy_index(e.physical_keycode - KEY_1)
		get_viewport().set_input_as_handled()
	elif e.is_action_pressed("interact"):
		get_viewport().set_input_as_handled()
		start_run.emit()
		queue_free()
