# A bed of sharpened stakes -- wooden, stone or crystal (same script, swap the
# texture: wood_spikes.png / spikes_stone.png / spikes_crystal.png). The node
# sits on the ground in the middle; running into the tips costs a heart,
# jumping clean over them does not. All variants hurt the same.
@tool
class_name WoodSpikes
extends Sprite2D

@export var half_width := 78.0     # how far left and right the tips reach
@export var damage_height := 24.0   # feet higher than this over the ground are safe
