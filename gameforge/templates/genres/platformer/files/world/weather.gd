extends CanvasLayer
## Screen-space weather over the level (from the side kit's "weather": rain, snow, dust, motes, pollen, leaves).
## Purely visual: every particle is a closed-form function of time and camera x, so it costs nothing to the fixed-step
## simulation and the studio's web replay draws exactly the same weather with the same formulas.

var kind := ""
var cam: Camera2D
var t := 0.0
var _canvas: Node2D

const W := 320.0
const H := 180.0

func setup(kind_: String, cam_: Camera2D) -> void:
	kind = kind_
	cam = cam_
	layer = 5
	_canvas = Node2D.new()
	_canvas.draw.connect(_paint)
	add_child(_canvas)

func _process(delta: float) -> void:
	t += delta
	if _canvas:
		_canvas.queue_redraw()

static func rnd(i: int, k: float) -> float:
	var v := sin(float(i) * 12.9898 + k * 78.233) * 43758.5453
	return v - floor(v)

static func wrapm(v: float, m: float) -> float:
	return v - floor(v / m) * m

func _paint() -> void:
	var cx := 0.0
	if cam:
		cx = cam.get_screen_center_position().x
	var c := _canvas
	match kind:
		"rain":
			for i in 110:
				var sp := 0.8 + 0.5 * rnd(i, 3.0)
				var x := wrapm(rnd(i, 1.0) * 380.0 - 70.0 * t * sp - cx * 0.9, 380.0) - 30.0
				var y := wrapm(rnd(i, 2.0) * 220.0 + 280.0 * t * sp, 220.0) - 20.0
				c.draw_line(Vector2(x, y), Vector2(x - 2.0, y + 7.0 * sp), Color(0.75, 0.85, 1.0, 0.28 + 0.2 * rnd(i, 4.0)), 1.0)
			var slot := floori(t / 6.0)
			var ph := t - slot * 6.0
			if rnd(slot, 9.0) < 0.45 and (ph < 0.08 or (ph > 0.16 and ph < 0.22)):
				c.draw_rect(Rect2(0, 0, W, H), Color(0.85, 0.9, 1.0, 0.22))
		"snow":
			for i in 80:
				var sp := 0.5 + rnd(i, 3.0)
				var x := wrapm(rnd(i, 1.0) * 360.0 + sin(t * 1.3 + i) * 6.0 - 8.0 * t - cx * (0.4 + 0.4 * sp), 360.0) - 20.0
				var y := wrapm(rnd(i, 2.0) * 200.0 + 16.0 * t * sp, 200.0) - 10.0
				var s := 2.0 if sp > 1.2 else 1.0
				c.draw_rect(Rect2(round(x), round(y), s, s), Color(1, 1, 1, 0.55 + 0.35 * rnd(i, 5.0)))
		"dust":
			for i in 70:
				var sp := 0.6 + rnd(i, 3.0)
				var x := wrapm(rnd(i, 1.0) * 380.0 - 110.0 * t * sp - cx * 0.7, 380.0) - 30.0
				var y := rnd(i, 2.0) * 190.0 + sin(t * 2.0 + i) * 3.0
				var l := 1.0 if sp < 1.2 else 4.0
				c.draw_rect(Rect2(round(x), round(y), l, 1), Color(0.95, 0.78, 0.52, 0.25 + 0.3 * rnd(i, 4.0)))
		"motes", "pollen":
			var n := 46 if kind == "motes" else 26
			for i in n:
				var x := wrapm(rnd(i, 1.0) * 340.0 + sin(t * 0.7 + i) * 10.0 - cx * 0.5, 340.0) - 10.0
				var y := wrapm(rnd(i, 2.0) * 200.0 - 7.0 * t * (0.5 + rnd(i, 3.0)), 200.0) - 10.0
				var a := 0.25 + 0.5 * (0.5 + 0.5 * sin(t * 2.0 + i * 1.7))
				var col := Color(0.86, 0.45, 0.8, a) if kind == "motes" else Color(1.0, 0.92, 0.5, a * 0.7)
				c.draw_rect(Rect2(round(x) - 1, round(y) - 1, 3, 3), Color(col.r, col.g, col.b, a * 0.25))
				c.draw_rect(Rect2(round(x), round(y), 1, 1), col)
		"leaves":
			for i in 18:
				var x := wrapm(rnd(i, 1.0) * 360.0 + sin(t * 1.1 + i) * 14.0 - 20.0 * t - cx * 0.8, 360.0) - 20.0
				var y := wrapm(rnd(i, 2.0) * 200.0 + 14.0 * t * (0.6 + rnd(i, 3.0)), 200.0) - 10.0
				var flip := sin(t * 3.0 + i) > 0.0
				c.draw_rect(Rect2(round(x), round(y), 2 if flip else 1, 1 if flip else 2), Color(0.39, 0.78, 0.3, 0.8))
