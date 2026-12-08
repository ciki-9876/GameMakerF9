extends Node
## Global signal bus. Systems talk through these signals instead of holding references to each other.

signal damage_dealt(target: Node, amount: int, source: Node)
signal actor_died(actor: Node)
signal pickup_collected(kind: String, amount: int)
signal item_gained(item_id: String)
signal toast(text: String)          ## short on-screen message (e.g. tr("toast.too_poor"))
signal dialogue_requested(dialogue_id: String, speaker: Node)
signal dialogue_finished(dialogue_id: String)
signal room_cleared(room: Node)
signal player_stats_changed()
signal game_over()
signal victory()
signal log_event(kind: String, data: Dictionary)  ## for playtest bots and analytics
# side-view platformer genre (templates/genres/platformer)
signal checkpoint_reached(pos: Vector2)
signal player_respawned()
signal level_completed(index: int)
signal stomped(enemy: Node)
