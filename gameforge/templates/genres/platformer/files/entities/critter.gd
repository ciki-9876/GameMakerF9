extends Node2D
## Platformer enemy (DATA-ENEMIES): "walker" patrols its ledge and turns at walls and drop-offs; "flyer" drifts in a
## slow figure-eight around its spawn. Stomping it from above defeats it; touching it any other way hurts the hero.
## Ticked by the Level at a fixed 60 Hz so its position is deterministic.

var cfg := {}
var grid: PixelBody.Grid
var sprite: AnimatedSprite2D
var health: Health
var x := 0
var y := 0
var rx := 0.0
var dir := -1
var t := 0
var home := Vector2i.ZERO
var dead := false
var w := 12
var h := 10

func setup(id: String, grid_: PixelBody.Grid, feet: Vector2i) -> void:
	cfg = Data.row("enemies", id)
	cfg["id"] = id
	grid = grid_
	x = feet.x
	y = feet.y
	home = feet
	w = int(cfg.get("w", 12))
	h = int(cfg.get("h", 10))
	var name_ := str(cfg.get("sprite", id))
	sprite = AnimatedSprite2D.new()
	sprite.sprite_frames = load("res://assets/%s/%s.tres" % [name_, name_])
	var meta: Variant = Data.load_json("res://assets/%s/%s.json" % [name_, name_])
	sprite.centered = false
	if meta is Dictionary and meta.has("origin"):
		sprite.offset = -Vector2(meta["origin"][0], meta["origin"][1])
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://core/flash.gdshader")
	sprite.material = mat
	sprite.z_index = 4
	add_child(sprite)
	health = Health.new()
	health.max_hp = int(cfg.get("hp", 1))
	add_child(health)
	health.died.connect(_on_died)
	position = Vector2(x, y)
	_play("walk" if cfg.get("ai") == "walker" else "idle")

func rect() -> Rect2i:
	return Rect2i(x - w / 2, y - h, w, h)

func _solid(tx: int, ty: int) -> bool:
	var c := grid.at(tx, ty)
	return c == PixelBody.SOLID

func _floor(tx: int, ty: int) -> bool:
	var c := grid.at(tx, ty)
	return c == PixelBody.SOLID or c == PixelBody.ONEWAY

## One tick of movement applied to a state {x, y, rx, dir, t}. Pure, so tick() and predict() share the rules.
func _advance(s: Dictionary) -> void:
	s["t"] += 1
	var speed := float(cfg.get("speed", 30))
	if cfg.get("ai", "walker") == "walker":
		s["rx"] += speed * PixelBody.DT
		while s["rx"] >= 1.0:
			s["rx"] -= 1.0
			var sx: int = s["x"]
			var sy: int = s["y"]
			var sd: int = s["dir"]
			var front := sx + sd * (w / 2 + 1)
			var wall := _solid(front >> 4, (sy - 1) >> 4) or _solid(front >> 4, (sy - h) >> 4)
			var ledge := not _floor(front >> 4, sy >> 4)
			var spike := grid.at(front >> 4, (sy - 1) >> 4) == PixelBody.SPIKE
			if wall or ledge or spike:
				s["dir"] = -sd
			else:
				s["x"] = sx + sd
	else:
		var r := float(cfg.get("range", 28))
		var a: float = s["t"] * PixelBody.DT * speed / max(r, 1.0)
		s["x"] = home.x + int(round(sin(a) * r))
		s["y"] = home.y + int(round(sin(a * 2.0) * 5.0))
		s["dir"] = 1 if cos(a) >= 0.0 else -1

func tick() -> void:
	if dead:
		return
	var s := {"x": x, "y": y, "rx": rx, "dir": dir, "t": t}
	_advance(s)
	x = s["x"]
	y = s["y"]
	rx = s["rx"]
	dir = s["dir"]
	t = s["t"]
	position = Vector2(x, y)
	_play("walk" if cfg.get("ai") == "walker" else "idle")

## Hit rects for the next n ticks (index k = after tick k+1), for bots and tests that need to look ahead.
func predict(n: int) -> Array:
	var out := []
	if dead:
		return out
	var s := {"x": x, "y": y, "rx": rx, "dir": dir, "t": t}
	for i in n:
		_advance(s)
		out.append(Rect2i(int(s["x"]) - w / 2, int(s["y"]) - h, w, h))
	return out

func _play(anim: String) -> void:
	var n := "%s_%s" % [anim, "e" if dir > 0 else "w"]
	for alt in [anim + "_s", anim]:     # front-facing sprites (a bat seen head-on) have one direction
		if not sprite.sprite_frames.has_animation(n):
			n = alt
	if sprite.sprite_frames.has_animation(n) and (sprite.animation != n or (not sprite.is_playing() and sprite.sprite_frames.get_animation_loop(n))):
		sprite.play(n)

func stomped(by: Node) -> void:
	if dead:
		return
	(sprite.material as ShaderMaterial).set_shader_parameter("flash", 1.0)
	Feel.squash(sprite, Vector2.DOWN)
	Feel.sparks(get_parent(), position + Vector2(0, -4), Vector2.UP, "hit")
	Audio.play("stomp")
	health.damage(health.hp, by)
	Events.stomped.emit(self)

func _on_died() -> void:
	dead = true
	Game.stats["kills"] += 1
	Events.actor_died.emit(self)
	var n := "death_%s" % ("e" if dir > 0 else "w")
	for alt in ["death_s", "death"]:
		if not sprite.sprite_frames.has_animation(n):
			n = alt
	if sprite.sprite_frames.has_animation(n):
		sprite.play(n)
		sprite.animation_finished.connect(queue_free, CONNECT_ONE_SHOT)
	else:
		queue_free()
	var tw := create_tween()
	tw.tween_interval(0.05)
	tw.tween_callback(func(): (sprite.material as ShaderMaterial).set_shader_parameter("flash", 0.0))
