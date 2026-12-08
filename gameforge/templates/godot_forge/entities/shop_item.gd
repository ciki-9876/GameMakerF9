class_name ShopItem
extends StaticBody2D
## Shop pedestal (layout `$`): shows an item icon and its price; interact (E) to buy with coins.

var item_id := ""
var price := 0
var sold := false
var icon: Sprite2D
var label: Label
var _t := 0.0

func setup(id: String) -> ShopItem:
	item_id = id
	price = int(Data.row("items", id).get("price", 10))
	return self

func _ready() -> void:
	add_to_group("interactable")
	add_to_group("shop_items")
	var ped := Sprite2D.new()
	ped.texture = load(Data.ui("slot.png"))
	ped.offset = Vector2(0, -6)
	add_child(ped)
	var it: Dictionary = Data.row("items", item_id)
	icon = Sprite2D.new()
	icon.texture = load(Data.ui("icon_%s.png" % it.get("icon", "potion")))
	icon.offset = Vector2(0, -8)
	add_child(icon)
	label = Label.new()
	label.theme = Data.theme()
	label.text = "%d" % price
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.position = Vector2(-16, 2)
	label.size = Vector2(32, 12)
	add_child(label)
	var cs := CollisionShape2D.new()
	var r := RectangleShape2D.new()
	r.size = Vector2(12, 6)
	cs.shape = r
	cs.position = Vector2(0, -3)
	add_child(cs)

func _process(delta: float) -> void:
	_t += delta
	if icon and not sold:
		icon.position.y = -abs(sin(_t * 3.0)) * 2.0
	if label and not sold:
		label.modulate = Color.WHITE if Game.coins >= price else Color(1, 0.45, 0.4)

func interact(_by: Node) -> void:
	if sold:
		return
	if not Game.buy(item_id, price):
		Audio.play("ui_click")
		Events.log_event.emit("shop_too_poor", {"item": item_id, "price": price, "coins": Game.coins})
		return
	sold = true
	Audio.play("powerup")
	Game.spawn_vfx("fx_sparkle", global_position + Vector2(0, -8), get_parent())
	Events.toast.emit(Loc.field(Data.row("items", item_id), "name"))
	Events.log_event.emit("shop_bought", {"item": item_id, "price": price})
	icon.queue_free()
	icon = null
	label.text = ""
	remove_from_group("interactable")
