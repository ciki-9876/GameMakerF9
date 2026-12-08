extends RefCounted
## Title backdrop for a free-creation project: a dithered night sky with drifting embers. Replace it once the game
## has its own art (keep the static build(parent) signature).

static func build(parent: Node2D) -> void:
	var img := Image.create(320, 180, false, Image.FORMAT_RGBA8)
	var top := Color("181425")
	var mid := Color("3e2731")
	var low := Color("68386c")
	for y in 180:
		var f := float(y) / 180.0
		var c := top.lerp(mid, clampf(f * 1.6, 0, 1)) if f < 0.62 else mid.lerp(low, (f - 0.62) / 0.38)
		for x in 320:
			var d := ((x * 7 + y * 13) % 16) / 16.0 * 0.04
			img.set_pixel(x, y, c.lightened(d))
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i in 40:
		img.set_pixel(rng.randi_range(0, 319), rng.randi_range(0, 90), Color(1, 1, 1, rng.randf_range(0.4, 0.9)))
	var s := Sprite2D.new()
	s.texture = ImageTexture.create_from_image(img)
	s.centered = false
	parent.add_child(s)
