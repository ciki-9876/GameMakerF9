class_name Hitbox
extends Area2D
## Deals damage to Hurtboxes of the other team. continuous = contact damage every frame (with victim i-frames).

@export var team := "player"
@export var damage := 1
@export var knockback := 120.0
@export var continuous := false
var _already := {}

func _init() -> void:
	collision_layer = 0
	collision_mask = 4
	monitoring = true
	monitorable = false

func _physics_process(_delta: float) -> void:
	if not monitoring:
		return
	for a in get_overlapping_areas():
		if a is Hurtbox and a.team != team:
			if continuous or not _already.has(a.get_instance_id()):
				_already[a.get_instance_id()] = true
				a.hit.emit(self)

func reset() -> void:
	_already.clear()
