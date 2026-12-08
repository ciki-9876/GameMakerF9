extends Node2D
## Starter scene for a free-creation project: the hero (assets/hero if it exists, else a placeholder block) walks
## around a 320x180 room with WASD; Esc returns to the title. It is a place to grow the real game from: replace it
## with the game's own scenes as the design (VISION, CORE-LOOP) takes shape, and keep tests/test_smoke.gd green.

const SPEED := 90.0
var hero: Node2D
var hint: Label

func _ready() -> void:
	var bg := ColorRect.new()
	bg.color = Color("262b44")
	bg.size = Vector2(320, 180)
	add_child(bg)
	hero = Node2D.new()
	hero.position = Vector2(160, 100)
	add_child(hero)
	var path := "res://assets/hero/hero.tres"
	if ResourceLoader.exists(path):
		var spr := AnimatedSprite2D.new()
		spr.sprite_frames = load(path)
		var names := spr.sprite_frames.get_animation_names()
		if not names.is_empty():
			spr.play(names[0])
		hero.add_child(spr)
	else:
		var block := ColorRect.new()
		block.color = Color("f77622")
		block.size = Vector2(10, 14)
		block.position = Vector2(-5, -14)
		hero.add_child(block)
	hint = Label.new()
	hint.theme = Data.theme()
	hint.text = tr("start.hint")
	hint.position = Vector2(0, 160)
	hint.size = Vector2(320, 12)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(hint)

func _process(delta: float) -> void:
	var v := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	hero.position = (hero.position + v * SPEED * delta).clamp(Vector2(8, 16), Vector2(312, 176))

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel"):
		Game.change_scene("res://scenes/title.tscn")
