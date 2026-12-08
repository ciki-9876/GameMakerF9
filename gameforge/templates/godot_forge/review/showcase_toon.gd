extends Node3D
## Toon showcase: every glTF under res://assets/toon in a row, Toon.apply() materials + outline, idle/walk animation
## playing, warm sun and soft sky. godot_screenshot scene=res://review/showcase_toon.tscn

var vp: SubViewport
var _frames := 0

func _ready() -> void:
	# toon is not a pixel style: render into a full-resolution SubViewport (the project window is a 320x180 pixel
	# viewport) and save it to <project>/review/toon_showcase.png after a short warm-up
	vp = SubViewport.new()
	vp.size = Vector2i(1280, 720)
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(vp)
	var tr := TextureRect.new()
	tr.texture = vp.get_texture()
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_SCALE
	tr.size = Vector2(320, 180)
	add_child(tr)
	_build(vp)

func _process(_d: float) -> void:
	_frames += 1
	if _frames == 40:
		var out := ProjectSettings.globalize_path("res://").path_join("../review/toon_showcase.png")
		vp.get_texture().get_image().save_png(out)
		print("SHOWCASE ", out)

func _build(world: Node) -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("bfe3f2")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color("aab8e8")
	e.ambient_light_energy = 0.7
	env.environment = e
	world.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -40, 0)
	sun.light_color = Color("fff1d8")
	sun.light_energy = 1.2
	sun.shadow_enabled = true
	world.add_child(sun)
	var ground := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(80, 80)
	ground.mesh = pm
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color("8fd16a")
	gm.diffuse_mode = BaseMaterial3D.DIFFUSE_TOON
	ground.material_override = gm
	world.add_child(ground)
	var files: Array = []
	var root := "res://assets/toon"
	for d in DirAccess.get_directories_at(root):
		for f in DirAccess.get_files_at(root + "/" + d):
			if f.ends_with(".gltf"):
				files.append(root + "/" + d + "/" + f)
	files.sort()
	var x := -(files.size() - 1) * 0.4
	for f in files:
		var m: Node3D = load(f).instantiate()
		m.position = Vector3(x, 0, 0)
		m.rotation_degrees.y = 15
		world.add_child(m)
		Toon.apply(m)
		var ap := Toon.player(m)
		if ap:
			for a in ["walk", "idle", "open"]:
				if ap.has_animation(a):
					ap.get_animation(a).loop_mode = Animation.LOOP_LINEAR
					ap.play(a)
					break
		x += 0.8
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = max(1.8, files.size() * 0.8 * 9.0 / 16.0 + 0.2)
	cam.position = Vector3(0, 4.1, 15)   # far back along the same view line so the ground fills the frame
	world.add_child(cam)
	cam.look_at(Vector3(0, 0.35, 0))
