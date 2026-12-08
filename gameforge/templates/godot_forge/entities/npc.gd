extends StaticBody2D
## Talkable NPC: plays idle, opens a dialogue (data/dialogue/<id>.json) on interact.

var sprite_name := "keeper"
var dialogue_id := "keeper_intro"
var spr: AnimatedSprite2D

func _ready() -> void:
	add_to_group("interactable")
	spr = AnimatedSprite2D.new()
	spr.sprite_frames = load("res://assets/%s/%s.tres" % [sprite_name, sprite_name])
	var meta: Variant = Data.load_json("res://assets/%s/%s.json" % [sprite_name, sprite_name])
	spr.centered = false
	spr.offset = -Vector2(meta["origin"][0], meta["origin"][1])
	add_child(spr)
	spr.play("idle_s")
	var cs := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = 5
	cs.shape = c
	add_child(cs)

func interact(_by: Node) -> void:
	spr.play("cast_s")
	spr.animation_finished.connect(func(): spr.play("idle_s"), CONNECT_ONE_SHOT)
	Events.dialogue_requested.emit(dialogue_id, self)
