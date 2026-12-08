extends CanvasLayer
## Runs compiled dialogue graphs (data/dialogue/<id>.json):
## {"id", "start", "nodes": {nid: {"speaker", "text", "next"?, "choices"?: [{"text", "next", "set"?, "if"?}], "set"?, "end"?}}}
## Pauses the game while open. Advance with E / Space / click; choices with clicks or number keys.

signal finished(dialogue_id: String)
var panel: PanelContainer
var speaker_l: Label
var text_l: Label
var choices_box: VBoxContainer
var graph := {}
var node_id := ""
var _chars := 0.0
var _full := ""
var active := false

func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	var root := Control.new()
	root.theme = Data.theme()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	panel = PanelContainer.new()
	panel.position = Vector2(20, 112)
	panel.size = Vector2(280, 60)
	root.add_child(panel)
	var v := VBoxContainer.new()
	panel.add_child(v)
	speaker_l = Label.new()
	speaker_l.modulate = Color("733e39")
	v.add_child(speaker_l)
	text_l = Label.new()
	text_l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART   # breaks CJK per character, Latin per word
	text_l.custom_minimum_size = Vector2(260, 18)
	text_l.modulate = Color("3e2731")
	v.add_child(text_l)
	choices_box = VBoxContainer.new()
	v.add_child(choices_box)
	panel.visible = false
	v.resized.connect(_fit)
	Events.dialogue_requested.connect(func(id, _s): open(id))

func open(dialogue_id: String) -> void:
	var g: Variant = Data.load_json("res://data/dialogue/%s.json" % dialogue_id)
	if not (g is Dictionary) or not g.has("nodes"):
		push_error("dialogue missing: " + dialogue_id)
		return
	graph = g
	active = true
	get_tree().paused = true
	panel.visible = true
	_show(g.get("start", "start"))

func _cond_ok(c: Variant) -> bool:
	if c == null:
		return true
	for k in c:
		if Game.flags.get(k, false) != c[k]:
			return false
	return true

func _apply(s: Variant) -> void:
	if s is Dictionary:
		for k in s:
			Game.flags[k] = s[k]

func _show(nid: String) -> void:
	node_id = nid
	var n: Dictionary = graph["nodes"].get(nid, {})
	if n.has("branch"):     # silent conditional jump
		for b in n["branch"]:
			if _cond_ok(b.get("if")):
				_show(b["next"])
				return
		if n.get("end", false) or not n.has("next"):
			close()
		else:
			_show(n["next"])
		return
	_apply(n.get("set"))
	speaker_l.text = Loc.field(n, "speaker")   # text_en / speaker_en when the language is English (SYS-UI)
	_full = Loc.field(n, "text")
	_chars = 0.0
	text_l.text = ""
	for c in choices_box.get_children():
		choices_box.remove_child(c)
		c.queue_free()
	Events.log_event.emit("dialogue_node", {"dialogue": graph.get("id", ""), "node": nid})

func _process(delta: float) -> void:
	if not active:
		return
	if _chars < _full.length():
		_chars += delta * 45.0
		text_l.text = _full.substr(0, int(_chars))
		if _chars >= _full.length():
			_show_choices()

func _show_choices() -> void:
	var n: Dictionary = graph["nodes"].get(node_id, {})
	var i := 1
	for ch in n.get("choices", []):
		if not _cond_ok(ch.get("if")):
			continue
		var b := Button.new()
		b.text = "%d. %s" % [i, Loc.field(ch, "text")]
		b.pressed.connect(_choose.bind(ch))
		choices_box.add_child(b)
		i += 1

func _choose(ch: Dictionary) -> void:
	_apply(ch.get("set"))
	_goto(ch.get("next", ""))

func _goto(nid: String) -> void:
	if nid == "" or not graph["nodes"].has(nid):
		close()
	else:
		_show(nid)

func advance() -> void:
	if _chars < _full.length():
		_chars = _full.length()
		text_l.text = _full
		_show_choices()
		return
	var n: Dictionary = graph["nodes"].get(node_id, {})
	if n.get("choices", []).size() > 0:
		return
	if n.get("end", false):
		close()
	else:
		_goto(n.get("next", ""))

func choose_index(i: int) -> void:
	var bs := choices_box.get_children()
	if i < bs.size():
		bs[i].pressed.emit()

func close() -> void:
	active = false
	panel.visible = false
	get_tree().paused = false
	finished.emit(graph.get("id", ""))
	Events.dialogue_finished.emit(graph.get("id", ""))

func _unhandled_input(e: InputEvent) -> void:
	if not active:
		return
	if _advance_pressed(e):
		advance()
		get_viewport().set_input_as_handled()
	elif e is InputEventKey and e.pressed and e.keycode >= KEY_1 and e.keycode <= KEY_9:
		choose_index(e.keycode - KEY_1)

## Keep the box anchored to the bottom of the screen however many lines and choices it holds.
func _fit() -> void:
	panel.reset_size()
	panel.position.y = 176.0 - panel.get_combined_minimum_size().y


## Interact, or the genre's main action buttons (attack/roll in top-down, jump in platformer), advance the text.
func _advance_pressed(e: InputEvent) -> bool:
	for a in ["interact", "attack", "roll", "jump"]:
		if InputMap.has_action(a) and e.is_action_pressed(a):
			return true
	return false
