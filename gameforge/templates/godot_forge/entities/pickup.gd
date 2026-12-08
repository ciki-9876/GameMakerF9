class_name Pickup
extends Area2D
## coin / heart / key. Bobs, gets pulled toward the player when close.

var kind := "coin"
var amount := 1
var _t := 0.0
var spr: Sprite2D

func _ready() -> void:
	add_to_group("pickups")
	collision_layer = 0
	collision_mask = 2
	var cs := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = 5
	cs.shape = c
	add_child(cs)
	spr = Sprite2D.new()
	spr.texture = load(Data.ui("icon_%s.png" % kind))
	spr.offset = Vector2(0, -6)
	add_child(spr)
	body_entered.connect(_on_body)
	_t = randf() * 3.0

func _physics_process(delta: float) -> void:
	_t += delta
	spr.position.y = -abs(sin(_t * 5.0)) * 2.0
	var p = Game.player
	if p and is_instance_valid(p) and _t > 0.4:
		var d: Vector2 = p.global_position - global_position
		if d.length() < 28.0:
			global_position += d.normalized() * 140.0 * delta

func _on_body(b: Node) -> void:
	if b != Game.player or _t < 0.3:
		return
	match kind:
		"coin":
			Game.add_coins(amount)
		"heart":
			b.health.heal(1)
		"key":
			Game.keys += 1
	Events.pickup_collected.emit(kind, amount)
	Events.player_stats_changed.emit()
	Game.spawn_vfx("fx_sparkle", global_position + Vector2(0, -6), get_parent())
	Audio.play("pickup")
	queue_free()
