extends RefCounted
## Game feel (SYS-FEEL): hit-stop timing and restore, trauma shake, shake setting, hit flash shader.

func test_hitstop_restores_previous_scale(t) -> void:
	Feel.clear()
	Engine.time_scale = 4.0
	var c: Dictionary = Feel.cfg()
	Feel.slowmo(float(c["stop_scale"]), 0.05, 1000)
	t.ok(abs(Engine.time_scale - 4.0 * float(c["stop_scale"])) < 0.001, "slowed to stop_scale")
	Feel.slowmo(0.3, 0.4, 1010)
	t.ok(abs(Engine.time_scale - 4.0 * float(c["stop_scale"])) < 0.001, "overlap keeps the slower scale")
	Feel.tick(0.0, 1300)
	t.ok(Engine.time_scale < 4.0, "still slowed until the later end")
	Feel.tick(0.0, 1500)
	t.eq(Engine.time_scale, 4.0, "restored to the previous scale (4x)")
	Engine.time_scale = 1.0

func test_trauma_and_setting(t) -> void:
	Feel.clear()
	Feel.add_trauma(0.7)
	Feel.add_trauma(0.7)
	t.eq(Feel.trauma, 1.0, "trauma caps at 1")
	Settings.set_value("shake", true, false)
	var mx := float(Feel.cfg()["shake_max_px"])
	var seen := false
	for i in 30:
		Feel._noise_t = i * 0.37
		var o: Vector2 = Feel.shake_offset()
		t.ok(abs(o.x) <= mx and abs(o.y) <= mx, "offset within max")
		t.eq(o, o.round(), "whole pixels")
		seen = seen or o != Vector2.ZERO
	t.ok(seen, "shakes when trauma is high")
	Settings.set_value("shake", false, false)
	t.eq(Feel.shake_offset(), Vector2.ZERO, "no shake when turned off")
	Settings.set_value("shake", true, false)
	Feel.tick(1.0)
	t.ok(Feel.trauma < 1.0, "trauma decays")
	Feel.clear()

func test_hit_flash(t) -> void:
	var a := Actor.new()
	var ids: Array = Data.table("enemies").keys()
	a.setup_visual(str(Data.row("enemies", ids[0]).get("sprite", ids[0])) if not ids.is_empty() else "slime")
	var m := a.sprite.material as ShaderMaterial
	t.ok(m != null, "actor sprite has the flash shader")
	a.set_flash(1.0)
	t.eq(float(m.get_shader_parameter("flash")), 1.0, "flash on")
	a._flash = float(Feel.cfg()["flash_time"])
	a._update_flash(1.0)
	t.eq(float(m.get_shader_parameter("flash")), 0.0, "fades back to 0")
	a.free()

func test_squash_and_sparks(t) -> void:
	var s := Sprite2D.new()
	var host := Node2D.new()
	host.add_child(s)
	Engine.get_main_loop().root.add_child(host)
	Feel.squash(s, Vector2.RIGHT)
	t.ok(s.scale.y > 1.0 and s.scale.x < 1.0, "hit from the side: narrow and tall")
	Feel.squash(s, Vector2.DOWN)
	t.ok(s.scale.x > 1.0 and s.scale.y < 1.0, "hit from above: wide and short")
	var p: CPUParticles2D = Feel.sparks(host, Vector2(10, 10), Vector2.LEFT, "dead")
	t.ok(p != null and p.direction == Vector2.LEFT, "sparks fly along the knockback")
	t.eq(p.amount, int(Feel.cfg()["sparks"]["dead"]), "kill burst uses the dead count")
	host.free()
