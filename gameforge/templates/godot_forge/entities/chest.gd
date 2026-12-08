extends StaticBody2D
## Interactable chest: opens once, spills loot.

var opened := false
var loot := {"coin": [4, 7], "heart": [0, 1]}
var spr: AnimatedSprite2D

func _ready() -> void:
	add_to_group("interactable")
	spr = AnimatedSprite2D.new()
	spr.sprite_frames = load("res://assets/chest/chest.tres")
	var meta: Variant = Data.load_json("res://assets/chest/chest.json")
	spr.centered = false
	spr.offset = -Vector2(meta["origin"][0], meta["origin"][1])
	add_child(spr)
	spr.play("closed")
	var cs := CollisionShape2D.new()
	var r := RectangleShape2D.new()
	r.size = Vector2(14, 8)
	cs.shape = r
	cs.position = Vector2(0, -4)
	add_child(cs)

func interact(_by: Node) -> void:
	if opened:
		return
	opened = true
	spr.play("open")
	Audio.play("chest")
	Events.log_event.emit("chest_opened", {})
	for kind in loot:
		var n := Game.rng.randi_range(loot[kind][0], loot[kind][1])
		for i in n:
			var p := Pickup.new()
			p.kind = kind
			p.position = position + Vector2(Game.rng.randf_range(-12, 12), Game.rng.randf_range(8, 16))
			get_parent().call_deferred("add_child", p)
