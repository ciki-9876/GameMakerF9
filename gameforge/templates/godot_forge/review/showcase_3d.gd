extends Node3D
## Turntable showcase for 3D assets (low-poly / voxel glTF): every *.gltf under res://assets/lowpoly in a row,
## soft sun + sky ambient, orthographic camera. Used by godot_screenshot scene=res://review/showcase_3d.tscn.

func _ready() -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("eee8dc")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color("b8c4e0")
	e.ambient_light_energy = 0.9
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.environment = e
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -35, 0)
	sun.light_energy = 1.1
	sun.shadow_enabled = true
	add_child(sun)
	var ground := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(20, 8)
	ground.mesh = pm
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color("c9d99a")
	ground.material_override = gm
	add_child(ground)
	var files: Array = []
	var root := "res://assets/lowpoly"
	for d in DirAccess.get_directories_at(root):
		for f in DirAccess.get_files_at(root + "/" + d):
			if f.ends_with(".gltf"):
				files.append(root + "/" + d + "/" + f)
	files.sort()
	var x := -(files.size() - 1) * 0.8
	for f in files:
		var m: Node3D = load(f).instantiate()
		m.position = Vector3(x, 0, 0)
		m.rotation_degrees.y = 20
		add_child(m)
		x += 1.6
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = max(3.0, files.size() * 1.6 * 0.6)
	cam.position = Vector3(0, 4, 6)
	add_child(cam)
	cam.look_at(Vector3(0, 0.6, 0))
