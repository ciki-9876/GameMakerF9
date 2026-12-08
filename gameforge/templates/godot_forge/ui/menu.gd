class_name Menu
extends CanvasLayer
## Keyboard/mouse menu on a stone panel (title, pause, settings). Entries:
##   {"key": "menu.start", "do": Callable}                                  button
##   {"key": "set.music", "setting": "music", "kind": "level"}              0-10, left/right
##   {"key": "set.shake", "setting": "shake", "kind": "toggle"}             on/off
##   {"key": "set.language", "setting": "lang", "kind": "choice", "choices": ["zh", "en"]}
## Text is localized with tr(); the menu rebuilds itself when Settings change (language switch).

signal closed

var title_key := ""
var entries: Array = []
var width := 150
var dim := true
var cancel_closes := true
var show_hint := true
var show_panel := true
var top := -1.0              ## panel y; -1 centres it
var root: Control
var box: VBoxContainer
var _sel := 0

func setup(t: String, e: Array, w := 150) -> Menu:
	title_key = t
	entries = e
	width = w
	return self

func _ready() -> void:
	layer = 50
	process_mode = Node.PROCESS_MODE_ALWAYS
	Settings.changed.connect(_build)
	_build()

func _build() -> void:
	if root:
		root.queue_free()
	root = Control.new()
	root.theme = Data.theme()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(root)
	if dim:
		var d := ColorRect.new()
		d.color = Color(0.094, 0.078, 0.145, 0.78)
		d.set_anchors_preset(Control.PRESET_FULL_RECT)
		root.add_child(d)
	var head := 22 if title_key != "" else 7
	var h := head + entries.size() * ROW + 8
	var pos := Vector2((320 - width) / 2, (180 - h) / 2 if top < 0 else top)
	if show_panel:
		var panel := NinePatchRect.new()
		panel.texture = load(Data.ui("panel.png"))
		for m in ["patch_margin_left", "patch_margin_right", "patch_margin_top", "patch_margin_bottom"]:
			panel.set(m, 6)
		panel.position = pos
		panel.size = Vector2(width, h)
		root.add_child(panel)
	if title_key != "":
		var t := Label.new()
		t.text = tr(title_key)
		t.position = pos + Vector2(0, 4)
		t.size = Vector2(width, 12)
		t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		root.add_child(t)
	box = VBoxContainer.new()
	box.position = pos + Vector2(8, head)
	box.size = Vector2(width - 16, 0)
	box.add_theme_constant_override("separation", ROW - 13)
	root.add_child(box)
	for i in entries.size():
		var b := Button.new()
		b.custom_minimum_size = Vector2(width - 16, 13)
		_style(b)
		b.focus_mode = Control.FOCUS_ALL
		b.text = tr(entries[i]["key"])
		var val := _value(entries[i])
		if val != "":   # setting row: name on the left, "< value >" right-aligned
			b.alignment = HORIZONTAL_ALIGNMENT_LEFT
			var v := Label.new()
			v.text = "< %s >" % val
			v.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			v.size = Vector2(width - 16 - 6, 13)
			v.position = Vector2(0, -1)
			v.mouse_filter = Control.MOUSE_FILTER_IGNORE
			b.add_child(v)
		b.pressed.connect(_activate.bind(i))
		b.focus_entered.connect(func(): _sel = i)
		b.mouse_entered.connect(b.grab_focus)
		box.add_child(b)
	if not show_hint:
		_focus.call_deferred(_sel)
		return
	var hint := Label.new()
	hint.text = tr("menu.hint")
	hint.position = pos + Vector2(0, h + 2)
	hint.size = Vector2(width, 10)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hint.modulate = Color(1, 1, 1, 0.55)
	root.add_child(hint)
	_focus.call_deferred(_sel)

const ROW := 14
const SEL := Color(1.0, 0.82, 0.42)

## Text-style rows (Enter the Gungeon / Dead Cells menus): no frame, a warm bar behind the selected row.
func _style(b: Button) -> void:
	var empty := StyleBoxEmpty.new()
	var bar := StyleBoxFlat.new()
	bar.bg_color = Color(0.75, 0.35, 0.18, 0.45)
	bar.border_color = Color(1.0, 0.62, 0.3, 0.9)
	bar.border_width_left = 2
	for sb in [empty, bar]:
		sb.content_margin_top = 0
		sb.content_margin_bottom = 0
		sb.content_margin_left = 6
		sb.content_margin_right = 6
	for st in ["normal", "disabled"]:
		b.add_theme_stylebox_override(st, empty)
	for st in ["hover", "focus", "pressed", "hover_pressed"]:
		b.add_theme_stylebox_override(st, bar)
	b.add_theme_color_override("font_color", Color(0.85, 0.82, 0.9))
	for c in ["font_hover_color", "font_focus_color", "font_pressed_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(c, SEL)

func _focus(i: int) -> void:
	if not visible:
		return
	if box and box.get_child_count() > 0:
		box.get_child(clampi(i, 0, box.get_child_count() - 1)).grab_focus()

## Display value of a setting entry ("" for plain buttons).
func _value(e: Dictionary) -> String:
	match e.get("kind", "button"):
		"level":
			return str(int(Settings.get_value(e["setting"])))
		"toggle":
			return tr("set.on" if Settings.get_value(e["setting"]) else "set.off")
		"choice":
			return tr("lang." + str(Settings.get_value(e["setting"])))
	return ""

## Change a setting entry by step (-1/+1); buttons ignore it.
func adjust(i: int, step: int) -> void:
	var e: Dictionary = entries[i]
	match e.get("kind", "button"):
		"level":
			Settings.set_value(e["setting"], int(Settings.get_value(e["setting"])) + step)
		"toggle":
			Settings.set_value(e["setting"], not Settings.get_value(e["setting"]))
		"choice":
			var c: Array = e["choices"]
			Settings.set_value(e["setting"], c[(c.find(Settings.get_value(e["setting"])) + step + c.size()) % c.size()])
		_:
			return
	Audio.play("ui_click")

func _activate(i: int) -> void:
	var e: Dictionary = entries[i]
	if e.has("do"):
		Audio.play("ui_click")
		e["do"].call()
	else:
		adjust(i, 1)

func close() -> void:
	closed.emit()
	queue_free()

func _input(ev: InputEvent) -> void:
	if ev.is_action_pressed("ui_left") or ev.is_action_pressed("ui_right"):
		adjust(_sel, -1 if ev.is_action_pressed("ui_left") else 1)
		get_viewport().set_input_as_handled()
	elif cancel_closes and (ev.is_action_pressed("ui_cancel") or ev.is_action_pressed("pause")):
		get_viewport().set_input_as_handled()
		close()
