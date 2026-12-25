# A bed of sharpened wooden stakes. The node sits on the ground in the middle;
# running into the tips costs a heart, jumping clean over them does not.
@tool
class_name WoodSpikes
extends Sprite2D

@export var half_width := 100.0     # how far left and right the tips reach
@export var damage_height := 34.0   # feet higher than this over the ground are safe
