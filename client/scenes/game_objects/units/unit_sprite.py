from functools import cache

from arcade import Sprite, Texture
from PIL import Image, ImageFilter

from ..board import Board
from shared.game.units.unit import Unit

# Imma be honest, i have no clue how this works, but it works
@cache # caching very important
def _outlined_texture(texture: Texture, color: tuple[int, int, int]) -> Texture:
    image = texture.image.convert("RGBA")
    outline = Image.new("RGBA", image.size, color)
    outline.putalpha(image.getchannel("A").filter(ImageFilter.MaxFilter(3)))
    return Texture(Image.alpha_composite(outline, image))

class UnitSprite(Sprite):
    def __init__(self, unit: Unit, outline_color: tuple[int, int, int] | None = None) -> None:
        x, y = Board.cell_to_pos(*unit.get_board_position())
        super().__init__(
            f"client/assets/{unit.unit_type.name.lower()}.png",
            scale=1.5,
            center_x=x,
            center_y=y,
        )
        self.unit = unit
        self.outline_color = outline_color
        self.base_texture = self.texture
        if outline_color is not None:
            self.texture = _outlined_texture(self.base_texture, outline_color)

