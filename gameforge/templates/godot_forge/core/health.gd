class_name Health
extends Node
## Hit points with invulnerability window.

signal changed(hp: int, max_hp: int)
signal died()
signal hurt(amount: int, source: Node)

@export var max_hp := 3
@export var invuln_time := 0.0
var hp := 3
var invulnerable := false
var _t := 0.0

func _ready() -> void:
	hp = max_hp

func _process(delta: float) -> void:
	if _t > 0.0:
		_t -= delta
		if _t <= 0.0:
			invulnerable = false

func set_invulnerable(seconds: float) -> void:
	invulnerable = true
	_t = max(_t, seconds)

func damage(amount: int, source: Node = null) -> bool:
	if invulnerable or hp <= 0 or amount <= 0:
		return false
	hp = max(0, hp - amount)
	changed.emit(hp, max_hp)
	hurt.emit(amount, source)
	Events.damage_dealt.emit(get_parent(), amount, source)
	if invuln_time > 0.0:
		set_invulnerable(invuln_time)
	if hp == 0:
		died.emit()
	return true

func heal(amount: int) -> void:
	hp = min(max_hp, hp + amount)
	changed.emit(hp, max_hp)
