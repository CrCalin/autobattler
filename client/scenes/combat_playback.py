import math
from dataclasses import dataclass
from functools import cache
from random import Random

import arcade
from PIL import Image

from client.scenes.game_objects.board import Board
from client.scenes.game_objects.units.unit_sprite import UnitSprite
from shared.game.constants import BOARD_SIZE_X, COMBAT_TICK_LIMIT, COMBAT_TICKS_PER_SECOND
from shared.game.game_state import Attack, GameState
from shared.game.units import UNIT_TYPES
from shared.game.units.unit import Unit
from shared.network import FormationUnit, RoundOutcome, RoundResultEvent
from shared.utils import clamp


_TIME_PER_TICK = 1 / COMBAT_TICKS_PER_SECOND
_HIT_LIFETIME = 0.4
_CASTLE_HIT_LIFETIME = 1
_CASTLE_HIT_FADE_TIME = 0.5
_CASTLE_HIT_INTERVAL = 0.2
_CASTLE_ARROW_WIDTH = 3
_CASTLE_ARROW_BASE_TINT = 0.55 # TODO: Interpolate to the full team color at max unit level.
_ARROW_WIDTH = 1
_ARROW_HEAD_LENGTH = 6
_ARROW_HEAD_HALF_WIDTH = 3
FRIENDLY_OUTLINE = (65, 155, 255)
ENEMY_OUTLINE = (255, 70, 70)
_HEALTH_BAR_WIDTH = 24


# I dont have to deal with shaders yippie
@cache # this caching is important
def _flash_texture(texture: arcade.Texture) -> arcade.Texture:
    image = Image.new("RGBA", texture.image.size, "white")
    image.putalpha(texture.image.convert("RGBA").getchannel("A"))
    return arcade.Texture(image)


@dataclass
class Hit:
    tick: int
    attacker: UnitSprite
    target: UnitSprite
    start: tuple[float, float]
    end: tuple[float, float]


class CombatPlayback:
    def __init__(self, result: RoundResultEvent) -> None:
        self.result = result
        self._game_state = GameState()
        self._sprites = arcade.SpriteList[UnitSprite]()
        self._unit_sprites: dict[Unit, UnitSprite] = {}

        self._hits: list[Hit] = []

        self._elapsed = 0.0
        self._ticks = 0
        self.mismatch_tick: int | None = None
        self.castle_hit_started: float | None = None
        self._castle_attackers: list[Unit] = []

        for index, formation in enumerate(result.formations):
            self._load_formation(index, formation)

    def _load_formation(self, player_index: int, formation: list[FormationUnit]) -> None:
        player = self._game_state.player(player_index)
        outline = FRIENDLY_OUTLINE if player_index == self.result.player_index else ENEMY_OUTLINE
        for entry in formation:
            unit = UNIT_TYPES[entry.unit_type](entry.cell, self._game_state)
            unit.apply_upgrades(entry.upgrades)
            self._game_state.add_unit(player, unit)
            sprite = UnitSprite(unit, outline)
            self._unit_sprites[unit] = sprite
            self._sprites.append(sprite)

    def _cell_position(self, cell: tuple[int, int]) -> tuple[float, float]:
        x, y = cell
        if self.result.player_index == 1:
            x = BOARD_SIZE_X - 1 - x
        return Board.cell_to_pos(x, y)

    def _running(self) -> bool:
        return self._ticks < COMBAT_TICK_LIMIT and all(self._game_state.player(index).units for index in range(2))

    def update(self, delta_time: float) -> bool:
        """Advance playback and report when combat and the castle hit have finished."""
        self._elapsed += delta_time
        expected_ticks = len(self.result.tick_hashes)
        while self._ticks < expected_ticks and self._elapsed >= (self._ticks + 1) * _TIME_PER_TICK:
            self._advance_tick()
        if self._ticks == expected_ticks:
            return self._finish_playback()
        self._hits = [hit for hit in self._hits if self._elapsed - hit.tick * _TIME_PER_TICK < _HIT_LIFETIME]
        return False

    def _advance_tick(self) -> None:
        if self.mismatch_tick is None and not self._running():
            self.mismatch_tick = self._ticks + 1
        self._ticks += 1
        self._record_unit_hits(self._game_state.tick())
        self._remove_defeated_sprites()
        if self.mismatch_tick is None and self._game_state.combat_hash() != self.result.tick_hashes[self._ticks - 1]:
            self.mismatch_tick = self._ticks

    def _record_unit_hits(self, attacks: list[Attack]) -> None:
        for attacker, target in attacks:
            start = self._cell_position(attacker.get_board_position())
            end = self._cell_position(target.get_board_position())
            self._hits.append(Hit(self._ticks, self._unit_sprites[attacker], self._unit_sprites[target], start, end))

    def _remove_defeated_sprites(self) -> None:
        for sprite in tuple(self._sprites):
            if not sprite.unit.alive:
                sprite.position = self._cell_position(sprite.unit.get_board_position())
                self._sprites.remove(sprite)

    def _finish_playback(self) -> bool:
        if self.mismatch_tick is None and self._running():
            self.mismatch_tick = self._ticks + 1
        self._hits.clear()
        if not self.result.castle_damage or self.mismatch_tick is not None:
            return True
        return self._update_castle_hit_animation()

    def _update_castle_hit_animation(self) -> bool:
        if self.castle_hit_started is None:
            winner = self.result.player_index if self.result.outcome is RoundOutcome.WIN else 1 - self.result.player_index
            self._castle_attackers = self._game_state.player(winner).units.copy()
            Random(self.result.round_number).shuffle(self._castle_attackers)
            self.castle_hit_started = self._elapsed
        last_strike_delay = (len(self._castle_attackers) - 1) * _CASTLE_HIT_INTERVAL
        return self._elapsed - self.castle_hit_started >= last_strike_delay + _CASTLE_HIT_LIFETIME

    def castle_damage_shown(self) -> int:
        if self.castle_hit_started is None:
            return 0
        count = int((self._elapsed - self.castle_hit_started) / _CASTLE_HIT_INTERVAL) + 1
        return min(count, len(self._castle_attackers))

    def draw(self, castle_center: tuple[float, float], enemy_castle_center: tuple[float, float]) -> None:
        self._position_unit_sprites()
        self._sprites.draw(pixelated=True)
        self._draw_unit_hits()
        self._draw_health_bars()
        self._draw_castle_hits(castle_center, enemy_castle_center)

    def _position_unit_sprites(self) -> None:
        running = self._running() and self.castle_hit_started is None
        fraction = clamp(self._elapsed / _TIME_PER_TICK - self._ticks, 0.0, 1.0)
        for sprite in self._sprites:
            x, y = self._cell_position(sprite.unit.get_board_position())
            movement = sprite.unit.get_movement() if running else None
            if movement is not None:
                destination, remaining, total = movement
                target_x, target_y = self._cell_position(destination)
                # A move commits on the tick after its countdown reaches zero, so we're off by one with "total"
                progress = (total - remaining + fraction) / (total + 1)
                x += (target_x - x) * progress # linear interpolation,
                y += (target_y - y) * progress # based on the progress of the movement
            sprite.position = (x, y)

    def _draw_unit_hits(self) -> None:
        for hit in self._hits:
            age = max(0.0, self._elapsed - hit.tick * _TIME_PER_TICK)
            MAX_OPACITY = 255 * 0.8
            FADE_TIME = 0.07 # the time it takes the expoential decay to reach 1/e * MAX_OPACITY
                             # higher means slower decay
            alpha = round(MAX_OPACITY * math.exp(-age / FADE_TIME))
            attacker = hit.attacker
            attacker_rect = arcade.XYWH(attacker.center_x, attacker.center_y, attacker.width, attacker.height)
            arcade.draw_texture_rect(_flash_texture(attacker.base_texture), attacker_rect, color=arcade.color.WHITE, alpha=alpha, pixelated=True)
            target = hit.target
            target_rect = arcade.XYWH(target.center_x, target.center_y, target.width, target.height)
            arcade.draw_texture_rect(_flash_texture(target.base_texture), target_rect, color=arcade.color.RED, alpha=alpha, pixelated=True)
            assert attacker.outline_color is not None
            self._draw_arrow(hit.start, hit.end, attacker.outline_color, alpha)

    def _draw_health_bars(self) -> None:
        for sprite in self._sprites:
            assert sprite.outline_color is not None
            left = round(sprite.center_x) - _HEALTH_BAR_WIDTH // 2
            bottom = round(sprite.center_y - sprite.height / 2) - 1
            fill = round((_HEALTH_BAR_WIDTH - 2) * clamp(sprite.unit.health_fraction, 0.0, 1.0))
            arcade.draw_rect_filled(arcade.LBWH(left, bottom, _HEALTH_BAR_WIDTH, 3), arcade.color.BLACK)
            if fill:
                arcade.draw_rect_filled(arcade.LBWH(left + 1, bottom + 1, fill, 1), sprite.outline_color)

    def _draw_castle_hits(self, castle_center: tuple[float, float], enemy_castle_center: tuple[float, float]) -> None:
        if self.castle_hit_started is None:
            return
        destination = enemy_castle_center if self.result.outcome is RoundOutcome.WIN else castle_center
        team_color = FRIENDLY_OUTLINE if self.result.outcome is RoundOutcome.WIN else ENEMY_OUTLINE
        red, green, blue = (round(255 + (channel - 255) * _CASTLE_ARROW_BASE_TINT) for channel in team_color)
        for index, attacker in enumerate(self._castle_attackers):
            age = self._elapsed - self.castle_hit_started - index * _CASTLE_HIT_INTERVAL
            if age < 0:
                break
            if age < _CASTLE_HIT_LIFETIME:
                alpha = round(255 * math.exp(-age / _CASTLE_HIT_FADE_TIME))
                start = self._cell_position(attacker.get_board_position())
                self._draw_arrow(start, destination, (red, green, blue), alpha, line_width=_CASTLE_ARROW_WIDTH)

    @staticmethod
    def _draw_arrow(start: tuple[float, float], end: tuple[float, float], color: tuple[int, int, int], alpha: int, line_width: float = _ARROW_WIDTH) -> None:
        x, y = end
        distance = math.dist(start, end)
        dx, dy = (x - start[0]) / distance, (y - start[1]) / distance
        head_half_width = _ARROW_HEAD_HALF_WIDTH + line_width - _ARROW_WIDTH
        head_length = _ARROW_HEAD_LENGTH * head_half_width / _ARROW_HEAD_HALF_WIDTH
        base_x, base_y = x - dx * head_length, y - dy * head_length
        tint = (*color, alpha)
        arcade.draw_line(*start, base_x, base_y, tint, line_width=line_width)
        arcade.draw_triangle_filled(x, y, base_x - dy * head_half_width, base_y + dx * head_half_width,
                                    base_x + dy * head_half_width, base_y - dx * head_half_width, tint) # math i did not do myself (wink wink)
