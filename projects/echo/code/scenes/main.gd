extends Node2D
## One cave of the campaign (LVL-CAVES): the bat flies and pings in the dark (SYS-FLIGHT, SYS-ECHO), sleepers wake and
## chase sounds (SYS-SLEEPERS), crystals become checkpoints and the exit ends the cave with a results panel
## (SYS-CRYSTAL-EXIT). E on the results goes to the next cave; Esc returns to the title.
## Review args: cave=<n|id>, at=x,y (start cell), ping=short|long (ping once at 0.3s), demo, bot.

const CaveGrid = preload("res://systems/cave_grid.gd")
const EchoField = preload("res://systems/echo_field.gd")
const Rating = preload("res://systems/rating.gd")
const Bat = preload("res://entities/bat.gd")
const Sleeper = preload("res://entities/sleeper.gd")
const Crystal = preload("res://entities/crystal.gd")
const ExitSlit = preload("res://entities/exit_slit.gd")
const CaveView = preload("res://scenes/cave_view.gd")
const ResultPanel = preload("res://ui/result_panel.gd")
const BG := Color("181425")
const HUD_COLOR := Color("8b9bb4")

static var cave_index := 0
static var continuing := false   # set before reloading for the next cave

var campaign: Array = []
var cave_id := ""
var cave_row := {}
var grid: RefCounted
var field: RefCounted
var ce_cfg := {}
var bat: Node2D
var view: Node2D
var sleepers: Array = []
var crystals: Array = []
var exit_node: Node2D
var checkpoint := Vector2.ZERO
var wakes := 0
var caught_count := 0
var run_time := 0.0
var won := false
var pings_label: Label
var cave_label: Label
var hint: Label
var flash: ColorRect
var result: Control
var _args := {}
var _t := 0.0

func _ready() -> void:
	_ensure_ping_action()
	_parse_args()
	RenderingServer.set_default_clear_color(BG)
	campaign = Rating.campaign()
	if not continuing:
		cave_index = 0
	continuing = false
	cave_id = campaign[clampi(cave_index, 0, campaign.size() - 1)]
	if _args.has("cave"):
		var a: String = _args["cave"]
		cave_id = campaign[clampi(int(a) - 1, 0, campaign.size() - 1)] if a.is_valid_int() else a
		cave_index = max(campaign.find(cave_id), 0)
	cave_row = Data.row("caves", cave_id)
	_build_world()
	_build_hud()
	if _args.has("bot"):
		var b: Node = load("res://tests/bot_cave1.gd").new()
		add_child(b)
		b.run(self)

func _parse_args() -> void:
	for a in OS.get_cmdline_user_args():
		var kv: PackedStringArray = a.split("=", true, 1)
		_args[kv[0]] = kv[1] if kv.size() > 1 else ""

func _ensure_ping_action() -> void:
	if InputMap.has_action("ping"):
		return
	InputMap.add_action("ping")
	var ev := InputEventKey.new()
	ev.physical_keycode = KEY_SPACE
	InputMap.action_add_event("ping", ev)

func _build_world() -> void:
	grid = CaveGrid.from_cave(cave_id)
	field = EchoField.new()
	field.setup(grid)
	ce_cfg = EchoField.params("crystal_exit")
	var fade: float = field.cfg["glow_fade_time"]
	view = CaveView.new()
	view.setup(grid, field)
	add_child(view)
	if grid.exit_cell.x >= 0:
		exit_node = ExitSlit.new()
		add_child(exit_node)
		exit_node.setup(grid, grid.exit_cell, fade, ce_cfg["exit_wind_range"])
	for c in grid.crystals:
		var cr := Crystal.new()
		add_child(cr)
		cr.setup(grid, c, fade)
		crystals.append(cr)
	for s in grid.sleepers:
		var sl := Sleeper.new()
		add_child(sl)
		sl.setup(s["kind"], grid, s["cell"], fade)
		sl.woke.connect(func(_s): wakes += 1)
		sleepers.append(sl)
	bat = Bat.new()
	bat.setup(grid, field)
	add_child(bat)
	bat.bumped.connect(_on_bump)
	if _args.has("at"):
		var xy: PackedStringArray = str(_args["at"]).split(",")
		bat.position = grid.center_of(Vector2i(int(xy[0]), int(xy[1])))
	checkpoint = bat.position
	var cam := Camera2D.new()
	cam.limit_left = 0
	cam.limit_top = 0
	cam.limit_right = int(grid.size_px().x)
	cam.limit_bottom = int(grid.size_px().y)
	cam.position_smoothing_enabled = true
	cam.position_smoothing_speed = 6.0
	bat.add_child(cam)
	cam.make_current()
	cam.reset_smoothing.call_deferred()
	if _args.has("demo") or _args.has("ping"):
		bat.bot_move = Vector2.ZERO

func _build_hud() -> void:
	var hud := CanvasLayer.new()
	add_child(hud)
	flash = ColorRect.new()
	flash.color = Color(1, 1, 1, 0)
	flash.size = Vector2(320, 180)
	flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(flash)
	pings_label = _label(hud, Vector2(4, 2), Vector2(100, 12), HORIZONTAL_ALIGNMENT_LEFT)
	cave_label = _label(hud, Vector2(0, 14), Vector2(320, 12), HORIZONTAL_ALIGNMENT_CENTER)
	cave_label.text = tr("hud.cave") % [cave_index + 1, Loc.field(cave_row, "name")]
	cave_label.modulate = Color("2ce8f5")
	hint = _label(hud, Vector2(0, 164), Vector2(320, 12), HORIZONTAL_ALIGNMENT_CENTER)
	hint.text = tr("play.hint")
	hint.visible = cave_index == 0
	result = ResultPanel.new()
	result.visible = false
	hud.add_child(result)

func _label(parent: Node, pos: Vector2, sz: Vector2, align: HorizontalAlignment) -> Label:
	var l := Label.new()
	l.theme = Data.theme()
	l.position = pos
	l.size = sz
	l.horizontal_alignment = align
	l.modulate = HUD_COLOR
	parent.add_child(l)
	return l

func _physics_process(delta: float) -> void:
	_t += delta
	_script_step()
	field.update(delta)
	if not won:
		run_time += delta
	_listen()
	for s in sleepers:
		s.step(delta)
	for cr in crystals:
		cr.step(delta)
	if exit_node:
		exit_node.step(delta)
	if not won:
		if bat.grace <= 0.0:
			for s in sleepers:
				if s.touches(bat.hitbox()):
					_caught()
					break
		if exit_node and grid.cell_of(bat.position) == grid.exit_cell:
			_win()
	pings_label.text = tr("hud.pings") % bat.pings
	cave_label.modulate.a = clamp(4.0 - _t, 0.0, 1.0)
	hint.modulate.a = clamp(10.0 - _t, 0.0, 1.0)
	flash.color.a = max(flash.color.a - delta / max(ce_cfg["respawn_fade"], 0.01), 0.0)

## Who heard which wave this frame: crystals light (the first one a wave reaches becomes the checkpoint), sleepers wake
## and head for the wave's origin, the exit shows its light.
func _listen() -> void:
	for wave in field.waves:
		for cr in crystals:
			if field.hears_first(wave, cr, cr.position):
				cr.hear(field, ce_cfg)
				if not wave.get("checkpoint", false):
					wave["checkpoint"] = true
					checkpoint = cr.position
		for s in sleepers:
			if field.hears_first(wave, s, s.position):
				s.hear(wave["origin"])
		if exit_node and field.hears_first(wave, exit_node, exit_node.position):
			exit_node.hear()

func _on_bump(at: Vector2) -> void:
	for s in sleepers:
		if s.bump_wakes(at):
			s.hear(at)

func _caught() -> void:
	caught_count += 1
	Audio.play("caught", 0.0)
	Feel.add_trauma(0.4)
	flash.color.a = 1.0
	bat.respawn(checkpoint, ce_cfg["respawn_grace"])
	for s in sleepers:
		s.reset()

func _win() -> void:
	won = true
	bat.frozen = true
	hint.visible = false
	Audio.play("victory", 0.0)
	var last := cave_index >= campaign.size() - 1
	result.setup(Loc.field(cave_row, "name"), Rating.format_time(run_time), bat.pings, wakes,
		Rating.wings(bat.pings, cave_row), last)
	result.visible = true

## Review captures: "demo" drifts and pings on its own; "ping=short|long" pings once from the start cell.
func _script_step() -> void:
	if _args.has("ping") and bat.pings == 0 and _t >= 0.3:
		bat.ping_now(str(_args["ping"]))
	if not _args.has("demo"):
		return
	bat.bot_move = Vector2(0.6, 0.1) if _t < 2.2 else Vector2.ZERO
	if _t >= 0.3 and bat.pings == 0:
		bat.ping_now("short")
	if _t >= 0.9 and _t < 1.6 and not bat.held:
		bat.press_ping()
	if _t >= 1.6 and bat.held:
		bat.release_ping()

func _unhandled_input(e: InputEvent) -> void:
	if won and e.is_action_pressed("interact"):
		Audio.play("ui_confirm", 0.0)
		if cave_index >= campaign.size() - 1:
			Game.change_scene("res://scenes/title.tscn")
		else:
			cave_index += 1
			continuing = true
			Game.change_scene("res://scenes/main.tscn")
	elif e.is_action_pressed("ui_cancel"):
		Game.change_scene("res://scenes/title.tscn")
