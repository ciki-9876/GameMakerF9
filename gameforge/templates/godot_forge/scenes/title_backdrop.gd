extends RefCounted
## Title backdrop for the top-down genre: a slice of the crypt (wall row with torches, floor, hero between braziers).
## Each genre pack ships its own scenes/title_backdrop.gd with the same static build(parent).

static func build(parent: Node2D) -> void:
	# a slice of the crypt: wall row with torches, floor, hero between two braziers
	var kit := "res://assets/crypt_kit/%s/%s.png"
	for x in range(0, 320, 16):
		var w := Sprite2D.new()
		var wn := "wall_torch" if x % 96 == 32 else "wall"
		w.texture = load(kit % [wn, wn])
		w.position = Vector2(x + 8, 124)
		parent.add_child(w)
		for y in [148, 164, 180]:
			var f := Sprite2D.new()
			var fn := "floor_%d" % [0, 0, 1, 0, 3, 2][(x / 16 * 7 + y / 16 * 13) % 6]
			f.texture = load(kit % [fn, fn])
			f.position = Vector2(x + 8, y)
			f.modulate = Color.WHITE.darkened((y - 148) / 70.0)
			parent.add_child(f)
	var hero := AnimatedSprite2D.new()
	hero.sprite_frames = load("res://assets/hero/hero.tres")
	hero.position = Vector2(160, 154)
	hero.play("idle_s")
	parent.add_child(hero)
	for x in [128, 192]:
		var br := Sprite2D.new()
		br.texture = load(kit % ["brazier", "brazier"])
		br.position = Vector2(x, 160)
		parent.add_child(br)
		Game.spawn_vfx("fx_flame", Vector2(x, 146), parent, 0.0, 2)
