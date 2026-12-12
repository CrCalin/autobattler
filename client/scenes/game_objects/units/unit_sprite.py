from collections.abc import Iterable
from functools import cache

from arcade import LBWH, Sprite, Text, Texture, color, draw_rect_filled
from PIL import Image, ImageFilter, ImageOps

from ..board import Board
from shared.game.units.unit import Unit
from shared.utils import clamp

_HEALTH_BAR_WIDTH = 24

# Imma be honest, i have no clue how this works, but it works
@cache # caching very important
def _outlined_texture(texture: Texture, color: tuple[int, int, int]) -> Texture:
    image = texture.image.convert("RGBA")
    outline = Image.new("RGBA", image.size, color)
    outline.putalpha(image.getchannel("A").filter(ImageFilter.MaxFilter(3)))
    return Texture(Image.alpha_composite(outline, image))

@cache
def _mirrored_texture(texture: Texture) -> Texture:
    image = texture.image.convert("RGBA")
    flipped_image = ImageOps.mirror(image)
    return Texture(flipped_image)

class UnitSprite(Sprite):
    def __init__(self, unit: Unit, outline_color: tuple[int, int, int] | None = None, flipped: bool = False) -> None:
        center = Board.tile_to_position(unit.get_board_tile())
        super().__init__(
            f"client/assets/{unit.unit_type.name.lower()}.png",
            scale=1.5,
            center_x=center.x,
            center_y=center.y,
        )
        self.unit = unit
        self.outline_color = outline_color

        if flipped:
            self.texture = _mirrored_texture(self.texture)
        self.base_texture = self.texture
        if outline_color is not None:
            self.texture = _outlined_texture(self.base_texture, outline_color)


class UnitHealthBars:
    def __init__(self) -> None:
        self._level_label = Text("", 0, 0, font_name="Tiny5", font_size=6, anchor_y="center")

    def draw(self, sprites: Iterable[UnitSprite], default_color: tuple[int, int, int] | None = None) -> None:
        for sprite in sprites:
            fill_color = sprite.outline_color or default_color
            assert fill_color is not None
            left = round(sprite.center_x) - _HEALTH_BAR_WIDTH // 2
            bottom = round(sprite.center_y - sprite.height / 2) - 1
            fill = round((_HEALTH_BAR_WIDTH - 2) * clamp(sprite.unit.health_fraction, 0.0, 1.0))
            draw_rect_filled(LBWH(left, bottom, _HEALTH_BAR_WIDTH, 3), color.BLACK)
            if fill:
                draw_rect_filled(LBWH(left + 1, bottom + 1, fill, 1), fill_color)
            self._level_label.text = str(sprite.unit.level)
            self._level_label.x = left + _HEALTH_BAR_WIDTH + 1
            self._level_label.y = bottom + 1.5
            self._level_label.draw() # Yes, it's reused, sue me, i vehemently dislike this graphics library, i want my Godot nodes back

