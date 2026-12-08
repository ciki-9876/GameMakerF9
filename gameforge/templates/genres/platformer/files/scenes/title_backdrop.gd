extends RefCounted
## Title backdrop for the platformer genre: the dusk parallax, a grassy ledge with a lit lantern, the hero looking
## out over the forest and a few fireflies.

static func build(parent: Node2D) -> void:
	var kit := str(Data.project().get("side_kit", "meadow_kit"))
	for layer in ["parallax_sky", "parallax_far", "parallax_mid", "parallax_near"]:
		var path := "res://assets/%s/%s.png" % [kit, layer]
		if ResourceLoader.exists(path):
			var s := Sprite2D.new()
			s.texture = load(path)
			s.centered = false
			parent.add_child(s)
	var g := PixelBody.Grid.new(["....................", "....................", "####################", "####################"])
	var tex: Texture2D = load("res://assets/%s/terrain.png" % kit)
	for y in range(2, 4):
		for x in 20:
			var m: int = Level.mask_at(g, x, y)
			var s := Sprite2D.new()
			s.texture = tex
			s.region_enabled = true
			s.region_rect = Rect2((m % 8) * 16, (m / 8) * 16, 16, 16)
			s.centered = false
			s.position = Vector2(x * 16, 148 + (y - 2) * 16)
			parent.add_child(s)
	var deco: Texture2D = load("res://assets/%s/decor.png" % kit) if ResourceLoader.exists("res://assets/%s/decor.png" % kit) else null
	if deco:
		for d in [[2, 0], [5, 2], [9, 1], [14, 3], [17, 6], [19, 0]]:
			var s := Sprite2D.new()
			s.texture = deco
			s.region_enabled = true
			s.region_rect = Rect2(d[1] * 16, 0, 16, 16)
			s.centered = false
			s.position = Vector2(d[0] * 16, 133)
			parent.add_child(s)
	var lantern := AnimatedSprite2D.new()
	lantern.sprite_frames = load("res://assets/lantern/lantern.tres")
	var lm: Variant = Data.load_json("res://assets/lantern/lantern.json")
	lantern.centered = false
	lantern.offset = -Vector2(lm["origin"][0], lm["origin"][1])
	lantern.position = Vector2(196, 148)
	lantern.play("on")
	parent.add_child(lantern)
	var hname := str(Data.row("player", "player").get("sprite", "hero"))
	var hero := AnimatedSprite2D.new()
	hero.sprite_frames = load("res://assets/%s/%s.tres" % [hname, hname])
	var hm: Variant = Data.load_json("res://assets/%s/%s.json" % [hname, hname])
	hero.centered = false
	hero.offset = -Vector2(hm["origin"][0], hm["origin"][1])
	hero.position = Vector2(160, 148)
	hero.play("idle_e")
	parent.add_child(hero)
	for p in [Vector2(120, 112), Vector2(214, 98), Vector2(240, 124), Vector2(96, 90)]:
		var f := AnimatedSprite2D.new()
		f.sprite_frames = load("res://assets/firefly/firefly.tres")
		f.position = p
		f.play("default")
		f.frame = int(p.x) % 6
		parent.add_child(f)
