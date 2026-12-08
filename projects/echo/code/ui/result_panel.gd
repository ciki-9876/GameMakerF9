extends Control
## Results after reaching the exit (SYS-CRYSTAL-EXIT): cave name, time, pings, sleepers woken, and 1-3 silent wings
## drawn with the bat sprite (earned ones lit, the rest as dim outlines of the same frame).

const BG := Color("181425")
const FRAME := Color("124e89")
const TEXT := Color("c0cbdc")
const DIM := Color("3a4466")
const PANEL := Vector2(200, 128)

var wings := 1

func setup(cave_name: String, time_text: String, pings: int, wakes: int, wings_: int, last: bool) -> void:
	wings = wings_
	size = Vector2(320, 180)
	var p := (size - PANEL) * 0.5
	var lines := [
		[tr("result.title"), 10, TEXT],
		[cave_name, 24, Color("2ce8f5")],
		[tr("result.time") % time_text, 44, TEXT],
		[tr("result.pings") % pings, 56, TEXT],
		[tr("result.wakes") % wakes, 68, TEXT],
		[tr("result.wings"), 82, Color("fee761")],
		[tr("result.last") if last else tr("result.next"), 114, Color("8b9bb4")],
	]
	for l in lines:
		var lab := Label.new()
		lab.theme = Data.theme()
		lab.text = l[0]
		lab.modulate = l[2]
		lab.position = Vector2(p.x, p.y + l[1] - 6)
		lab.size = Vector2(PANEL.x, 12)
		lab.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		add_child(lab)
	var frames_path := "res://assets/bat/bat.tres"
	for i in 3:
		var at := Vector2(size.x * 0.5 + (i - 1) * 26, p.y + 97)
		if ResourceLoader.exists(frames_path):
			var s := AnimatedSprite2D.new()
			s.sprite_frames = load(frames_path)
			s.position = at
			if i < wings:
				s.play("idle")
			else:
				s.modulate = DIM
			add_child(s)

func _draw() -> void:
	var p := (size - PANEL) * 0.5
	draw_rect(Rect2(Vector2.ZERO, size), Color(BG, 0.7))
	draw_rect(Rect2(p, PANEL), BG)
	draw_rect(Rect2(p, PANEL), FRAME, false, 1.0)
	draw_rect(Rect2(p + Vector2(2, 2), PANEL - Vector2(4, 4)), Color(FRAME, 0.5), false, 1.0)
