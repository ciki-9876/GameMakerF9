class_name Toon
extends RefCounted
## Cartoon look for imported 3D models: cel (toon) diffuse + toon specular + rim light, and an ink outline drawn with
## an inverted-hull second pass. Usage: Toon.apply(model_root)  (then play animations from its AnimationPlayer).

static func apply(root: Node, outline_width := 0.012, ink := Color("1c1424"), rim := 0.35) -> void:
	var stack: Array = [root]
	while stack.size() > 0:
		var n: Node = stack.pop_back()
		stack.append_array(n.get_children())
		if not (n is MeshInstance3D):
			continue
		var mi := n as MeshInstance3D
		for i in mi.mesh.get_surface_count():
			var src := mi.get_active_material(i)
			var m := StandardMaterial3D.new()
			m.albedo_color = src.albedo_color if src is BaseMaterial3D else Color.WHITE
			if src is BaseMaterial3D and src.albedo_texture:
				m.albedo_texture = src.albedo_texture
				m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
			m.diffuse_mode = BaseMaterial3D.DIFFUSE_TOON
			m.specular_mode = BaseMaterial3D.SPECULAR_TOON
			m.roughness = 0.6
			m.rim_enabled = true
			m.rim = rim
			m.rim_tint = 0.4
			var ol := StandardMaterial3D.new()
			ol.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			ol.albedo_color = ink
			ol.cull_mode = BaseMaterial3D.CULL_FRONT
			ol.grow = true
			ol.grow_amount = outline_width
			m.next_pass = ol
			mi.set_surface_override_material(i, m)

## First AnimationPlayer under root (glTF imports put one at the top), or null.
static func player(root: Node) -> AnimationPlayer:
	var stack: Array = [root]
	while stack.size() > 0:
		var n: Node = stack.pop_back()
		if n is AnimationPlayer:
			return n
		stack.append_array(n.get_children())
	return null
