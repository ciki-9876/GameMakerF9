class_name Hurtbox
extends Area2D
## Receives hits. team: "player" or "enemy".

signal hit(hitbox: Area2D)
@export var team := "enemy"

func _init() -> void:
	collision_layer = 4
	collision_mask = 0
	monitoring = false
	monitorable = true
