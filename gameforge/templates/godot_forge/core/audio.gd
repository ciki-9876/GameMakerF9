extends Node
## Sound effects by name: res://assets/sfx/<name>.wav. A small pool of players so sounds overlap.

var _pool: Array[AudioStreamPlayer] = []
var _cache := {}
var volume_db := -6.0

func _ready() -> void:
	for b in ["Music", "SFX"]:
		if AudioServer.get_bus_index(b) < 0:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, b)
			AudioServer.set_bus_send(AudioServer.bus_count - 1, "Master")
	for i in 8:
		var p := AudioStreamPlayer.new()
		p.bus = "SFX"
		add_child(p)
		_pool.append(p)

func play(sfx_name: String, pitch_jitter: float = 0.05) -> void:
	var path := "res://assets/sfx/%s.wav" % sfx_name
	if not _cache.has(sfx_name):
		_cache[sfx_name] = load(path) if ResourceLoader.exists(path) else null
	var stream: AudioStream = _cache[sfx_name]
	if stream == null:
		return
	for p in _pool:
		if not p.playing:
			p.stream = stream
			p.volume_db = volume_db
			p.pitch_scale = 1.0 + randf_range(-pitch_jitter, pitch_jitter)
			p.play()
			return

var _music: AudioStreamPlayer
var _music_old: AudioStreamPlayer
var music_name := ""

## Looping background music: res://assets/sfx/<name>.wav. Same track keeps playing; a new one crossfades.
func play_music(music_name_: String, db: float = -10.0, fade := 0.8) -> void:
	if music_name_ == music_name and _music and _music.playing:
		return
	var path := "res://assets/sfx/%s.wav" % music_name_
	if not ResourceLoader.exists(path):
		return
	music_name = music_name_
	if _music_old:
		_music_old.queue_free()
	_music_old = _music
	_music = AudioStreamPlayer.new()
	_music.bus = "Music"
	_music.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(_music)
	var st: AudioStreamWAV = load(path)
	st.loop_mode = AudioStreamWAV.LOOP_FORWARD
	st.loop_end = int(st.get_length() * st.mix_rate)
	_music.stream = st
	_music.volume_db = -40.0 if _music_old else db
	_music.play()
	if _music_old:
		var tw := create_tween().set_parallel(true)
		tw.tween_property(_music, "volume_db", db, fade)
		tw.tween_property(_music_old, "volume_db", -40.0, fade)
		var old := _music_old
		tw.chain().tween_callback(func():
			if is_instance_valid(old):
				old.queue_free())

## Settings: 0..1 linear level for a bus (0 mutes).
func set_bus_level(bus: String, level: float) -> void:
	var i := AudioServer.get_bus_index(bus)
	if i < 0:
		return
	AudioServer.set_bus_mute(i, level <= 0.001)
	AudioServer.set_bus_volume_db(i, linear_to_db(max(level, 0.001)))

func bus_level(bus: String) -> float:
	var i := AudioServer.get_bus_index(bus)
	return 0.0 if i < 0 or AudioServer.is_bus_mute(i) else db_to_linear(AudioServer.get_bus_volume_db(i))
