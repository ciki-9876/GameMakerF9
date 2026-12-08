extends Node2D
## The way out (SYS-CRYSTAL-EXIT): a warm crack of light that shows when a wave reaches it and fades like the walls,
## and a looping wind that gets louder and pans as the bat (camera) comes closer.

var cell := Vector2i.ZERO
var seen := 0.0
var fade_time := 2.5
var wind: AudioStreamPlayer2D
var _sprite: AnimatedSprite2D

func setup(grid: RefCounted, cell_: Vector2i, fade_time_: float, wind_range: float) -> void:
	cell = cell_
	fade_time = fade_time_
	position = grid.center_of(cell)
	if ResourceLoader.exists("res://assets/exit_slit/exit_slit.tres"):
		_sprite = AnimatedSprite2D.new()
		_sprite.sprite_frames = load("res://assets/exit_slit/exit_slit.tres")
		add_child(_sprite)
	var path := "res://assets/sfx/exit_wind.wav"
	if ResourceLoader.exists(path):
		var st: AudioStreamWAV = load(path).duplicate()
		st.loop_mode = AudioStreamWAV.LOOP_FORWARD
		st.loop_end = int(st.get_length() * st.mix_rate)
		wind = AudioStreamPlayer2D.new()
		wind.stream = st
		wind.bus = "SFX"
		wind.max_distance = wind_range
		wind.attenuation = 1.0
		wind.volume_db = -4.0
		add_child(wind)
		wind.play.call_deferred()
	_show()

func hear() -> void:
	seen = 1.0

func step(delta: float) -> void:
	seen = max(seen - delta / fade_time, 0.0)
	_show()

func _show() -> void:
	if _sprite:
		_sprite.modulate.a = seen
	if _sprite:
		_sprite.visible = seen > 0.0
