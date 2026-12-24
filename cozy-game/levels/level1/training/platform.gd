# A floating islet Lumi can jump onto from below. The node sits on the middle of
# its grassy top; move it anywhere. "half_width" is how far she can stand to each side.
@tool
class_name Islet
extends Sprite2D

@export var half_width := 60.0
@export var grab := true          # can she catch its edge and pull herself up?
