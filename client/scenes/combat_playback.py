import math
import random
from dataclasses import dataclass
from functools import cache
from random import Random
from typing import NamedTuple

from arcade import XYWH, SpriteList, Text, Texture, color, draw_circle_filled, draw_circle_outline, draw_line, draw_texture_rect, draw_triangle_filled, load_texture
from arcade.key import Q
from arcade.math import get_angle_degrees
from PIL import Image

from client import sounds
from client.constants import ENEMY_OUTLINE, FRIENDLY_OUTLINE
from client.scenes.game_objects.board import TILE_WIDTH, Board
from client.scenes.game_objects.units.unit_sprite import UnitHealthBars, UnitSprite
from client.sounds import Sound
from shared.game.constants import COMBAT_TICK_LIMIT, COMBAT_TICKS_PER_SECOND
from shared.game.game_state import Attack, GameState
from shared.game.geometry import Position, Tile
from shared.game.units import Mage, Unit, UnitType
from shared.network import FormationUnit, RoundOutcome, RoundResultEvent
from shared.utils import clamp


_TIME_PER_TICK = 1 / COMBAT_TICKS_PER_SECOND
_HIT_LIFETIME = 1
_CASTLE_HIT_LIFETIME = 1
_CASTLE_HIT_FADE_TIME = 0.5
_CASTLE_HIT_INTERVAL = 0.2
_CASTLE_SHAKE_TIME = 0.2
_CASTLE_ARROW_WIDTH = 3
_CASTLE_ARROW_BASE_TINT = 0.55
_CASTLE_ARROW_FULL_TINT_LEVEL = 5
_ARROW_WIDTH = 1
_ARROW_HEAD_LENGTH = 6
_ARROW_HEAD_HALF_WIDTH = 3

_DAMAGE_RISE_SPEED = 30
_DAMAGE_UNIT_OFFSET = 3

_PROJECTILE_FLIGHT_TIME = 0.15


class Lunge(NamedTuple):
    distance: float # in pixels
    duration: float # in seconds, there and back


_LUNGES = {
    UnitType.FIGHTER: Lunge(distance=6, duration=0.15),
    UnitType.TANK: Lunge(distance=10, duration=0.3),
}

_ATTACK_SOUNDS = {
    UnitType.FIGHTER: Sound.SLASH,
    UnitType.TANK: Sound.SLAM,
    UnitType.MAGE: Sound.FIREBALL,
    UnitType.RANGER: Sound.ARROW,
}

_SLASH_DURATION = 0.2
_SLASH_LENGTH = 26
_SLASH_WIDTH = 2
_SHOCKWAVE_DURATION = 0.35
_SHOCKWAVE_START_RADIUS = 5
_SHOCKWAVE_END_RADIUS = 20
_SHOCKWAVE_WIDTH = 2
_EXPLOSION_DURATION = 0.3
_EXPLOSION_COLOR = (255, 140, 40)

_HEAL_BEAM_DURATION = 0.4
_HEAL_COLOR = (140, 255, 140)


# I dont have to deal with shaders yippie
@cache # this caching is important
def _flash_texture(texture: Texture) -> Texture:
    image = Image.new("RGBA", texture.image.size, "white")
    image.putalpha(texture.image.convert("RGBA").getchannel("A"))
    return Texture(image)


@dataclass
class Hit:
    tick: int
    attacker: UnitSprite
    target: UnitSprite
    damage: int
    drift: int
    swing: int # 1 or -1, which way a slash goes
    start: Position
    end: Position
    is_splash: bool
    is_heal: bool = False


class CombatPlayback:
    def __init__(self, result: RoundResultEvent) -> None:
        self.result = result
        self._game_state = GameState()
        self._sprites = SpriteList[UnitSprite]()
        self._unit_sprites: dict[Unit, UnitSprite] = {}
        self._health_bars = UnitHealthBars()

        self._hits: list[Hit] = []

        self._elapsed = 0.0
        self._ticks = 0
        self.mismatch_tick: int | None = None
        self.castle_hit_started: float | None = None
        self._castle_attackers: list[Unit] = []
        self._castle_strikes_heard = 0

        # Load only once at the start of a round
        for index, units in enumerate(result.units):
            self._load_units(index, units)
        self.buildings = tuple(
            {slot: entry.to_building() for slot, entry in side.items()}
            for side in result.buildings
        )
        self._damage_text = Text(
            "", 0, 0, font_size=6,
            font_name="Tiny5", anchor_x="center", anchor_y="center",
        )
        self._unit_projectiles: dict[UnitType, Texture] = {
            UnitType.RANGER: load_texture("client/assets/arrow.png"),
            UnitType.MAGE: load_texture("client/assets/fireball.png"),
        }

    def _load_units(self, player_index: int, units: list[FormationUnit]) -> None:
        player = self._game_state.player(player_index)
        outline = FRIENDLY_OUTLINE if player_index == self.result.player_index else ENEMY_OUTLINE
        flipped = False if player_index == self.result.player_index else True
        for entry in units:
            unit = entry.to_unit(self._game_state)
            self._game_state.add_unit(player, unit)
            sprite = UnitSprite(unit, outline, flipped)
            self._unit_sprites[unit] = sprite
            self._sprites.append(sprite)

    def _tile_to_position(self, tile: Tile) -> Position:
        if self.result.player_index == 1:
            tile = tile.mirrored()
        return Board.tile_to_position(tile)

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
            sounds.play(_ATTACK_SOUNDS[attacker.unit_type])
            start = self._tile_to_position(attacker.get_board_tile())
            end = self._tile_to_position(target.get_board_tile())

            if isinstance(attacker, Mage):
                if attacker.healed_ally is not None:
                    self._hits.append(
                        Hit(
                        self._ticks, self._unit_sprites[attacker], self._unit_sprites[attacker.healed_ally],
                        attacker.heal_amount, round(random.uniform(-20, 20)), random.choice((-1, 1)),
                        start, self._tile_to_position(attacker.healed_ally.get_board_tile()), True, True
                        )
                    )
                
                for splash_target in attacker.splash_hits:
                    self._hits.append(
                        Hit(
                        self._ticks, self._unit_sprites[attacker], self._unit_sprites[splash_target.unit],
                        splash_target.damage, round(random.uniform(-20, 20)), random.choice((-1, 1)),
                        start, self._tile_to_position(splash_target.unit.get_board_tile()), True
                        )
                    )

            self._hits.append(
                Hit(
                self._ticks, self._unit_sprites[attacker], self._unit_sprites[target],
                attacker.damage_to(target), round(random.uniform(-20, 20)), random.choice((-1, 1)),
                start, end, False
                )
            )

    def _remove_defeated_sprites(self) -> None:
        for sprite in tuple(self._sprites):
            if not sprite.unit.alive:
                sprite.position = self._tile_to_position(sprite.unit.get_board_tile())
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
        elapsed = self._elapsed - self.castle_hit_started
        if self._castle_strikes_heard < len(self._castle_attackers) and elapsed >= self._castle_strikes_heard * _CASTLE_HIT_INTERVAL:
            sounds.play(Sound.CASTLE_HIT)
            self._castle_strikes_heard += 1
        last_strike_delay = (len(self._castle_attackers) - 1) * _CASTLE_HIT_INTERVAL
        return elapsed >= last_strike_delay + _CASTLE_HIT_LIFETIME

    def castle_damage_shown(self) -> int:
        if self.castle_hit_started is None:
            return 0
        elapsed = self._elapsed - self.castle_hit_started
        damage = 0
        for index, attacker in enumerate(self._castle_attackers):
            if elapsed < index * _CASTLE_HIT_INTERVAL:
                break
            damage += attacker.level
        return damage

    def shake_strength(self) -> float:
        """How hard the screen shakes: 1 when a castle is struck, fading to 0."""
        if self.castle_hit_started is None:
            return 0.0
        elapsed = self._elapsed - self.castle_hit_started
        last_strike = min(int(elapsed / _CASTLE_HIT_INTERVAL), len(self._castle_attackers) - 1)
        age = elapsed - last_strike * _CASTLE_HIT_INTERVAL
        return max(0.0, 1 - age / _CASTLE_SHAKE_TIME)

    def draw(self, castle_center: Position, enemy_castle_center: Position) -> None:
        self._position_unit_sprites()
        self._sprites.draw(pixelated=True)
        self._draw_unit_hits()
        self._health_bars.draw(self._sprites)
        self._draw_damage_numbers()
        self._draw_castle_hits(castle_center, enemy_castle_center)

    def _position_unit_sprites(self) -> None:
        running = self._running() and self.castle_hit_started is None
        fraction = clamp(self._elapsed / _TIME_PER_TICK - self._ticks, 0.0, 1.0)
        for sprite in self._sprites:
            position = self._tile_to_position(sprite.unit.get_board_tile())
            movement = sprite.unit.get_movement() if running else None
            if movement is not None:
                destination, remaining, total = movement
                target = self._tile_to_position(destination)
                # A move commits on the tick after its countdown reaches zero, so we're off by one with "total"
                progress = (total - remaining + fraction) / (total + 1)
                position = self._get_point_on_line(position, target, progress)
            sprite.position = position
        self._apply_lunges()

    def _apply_lunges(self) -> None:
        """Draw melee attackers closer to their target for a moment. Only the sprite moves, not the unit."""
        for hit in self._hits:
            lunge = _LUNGES.get(hit.attacker.unit.unit_type)
            age = self._hit_age(hit)
            if lunge is None or age >= lunge.duration or not hit.attacker.unit.alive:
                continue
            # goes 0 -> 1 -> 0, so the unit jumps forward and slides back
            offset = lunge.distance * math.sin(math.pi * age / lunge.duration)
            distance = math.dist(hit.start, hit.end)
            hit.attacker.center_x += (hit.end.x - hit.start.x) / distance * offset
            hit.attacker.center_y += (hit.end.y - hit.start.y) / distance * offset

    def _hit_age(self, hit: Hit) -> float:
        """Seconds since the hit happened."""
        return max(0.0, self._elapsed - hit.tick * _TIME_PER_TICK)

    @staticmethod
    def _get_point_on_line(start_position: Position, end_position: Position, progress: float) -> Position:
        """progress is a value from 0 to 1 depending on where the point is on the line from start to end"""
        return Position(
            start_position.x + (end_position.x - start_position.x) * progress, # linear interpolation,
            start_position.y + (end_position.y - start_position.y) * progress, # based on the progress of the movement
        )

    def _draw_unit_hits(self) -> None:
        for hit in self._hits:
            age = self._hit_age(hit)
            MAX_OPACITY = 255 * 0.8
            FADE_TIME = 0.07 # the time it takes the expoential decay to reach 1/e * MAX_OPACITY
                             # higher means slower decay
            alpha = round(MAX_OPACITY * math.exp(-age / FADE_TIME))

            #flash target
            target = hit.target
            target_rect = XYWH(target.center_x, target.center_y, target.width, target.height)

            if hit.is_heal:
                target_color = color.GREEN
            else:
                target_color = color.RED
            draw_texture_rect(_flash_texture(target.base_texture), target_rect, color=target_color, alpha=alpha, pixelated=True)

            if hit.is_heal:
                self._draw_heal_beam(hit, age)

            if hit.is_splash:
                continue # the main hit already draws the Mage's flash and fireball

            # flash attacker
            attacker = hit.attacker
            attacker_rect = XYWH(attacker.center_x, attacker.center_y, attacker.width, attacker.height)
            draw_texture_rect(_flash_texture(attacker.base_texture), attacker_rect, color=color.WHITE, alpha=alpha, pixelated=True)

            # draw the attack itself
            match attacker.unit.unit_type:
                case UnitType.FIGHTER:
                    self._draw_slash(hit, age)
                case UnitType.TANK:
                    self._draw_shockwave(hit, age)
                case ranged:
                    self._draw_projectile(hit, age, self._unit_projectiles[ranged])
                    if isinstance(attacker.unit, Mage) and attacker.unit.has_splash:
                        self._draw_explosion(hit, age - _PROJECTILE_FLIGHT_TIME, attacker.unit.splash_radius)

    def _draw_damage_numbers(self) -> None:
        for hit in self._hits:
            age = self._hit_age(hit)

            x = hit.end.x + hit.drift * age
            y = (hit.end.y + _DAMAGE_UNIT_OFFSET) + _DAMAGE_RISE_SPEED * age
            # alpha goes form 255 to 0, hit is removed once age reaches _HIT_LIFETIME
            alpha = round((1 - age / _HIT_LIFETIME) * 255)

            if hit.is_heal:
                self._damage_text.text = f"+{hit.damage}"
                self._damage_text.color = (*_HEAL_COLOR, alpha)
            else:
                self._damage_text.text = f"-{hit.damage}"
                self._damage_text.color = (100, 0, 0, alpha)
            self._damage_text.x = x
            self._damage_text.y = y
            self._damage_text.draw()

    def _draw_castle_hits(self, castle_center: Position, enemy_castle_center: Position) -> None:
        if self.castle_hit_started is None:
            return
        destination = enemy_castle_center if self.result.outcome is RoundOutcome.WIN else castle_center
        team_color = FRIENDLY_OUTLINE if self.result.outcome is RoundOutcome.WIN else ENEMY_OUTLINE
        for index, attacker in enumerate(self._castle_attackers):
            age = self._elapsed - self.castle_hit_started - index * _CASTLE_HIT_INTERVAL
            if age < 0:
                break
            if age < _CASTLE_HIT_LIFETIME:
                alpha = round(255 * math.exp(-age / _CASTLE_HIT_FADE_TIME))
                start = self._tile_to_position(attacker.get_board_tile())
                level_progress = clamp((attacker.level - 1) / (_CASTLE_ARROW_FULL_TINT_LEVEL - 1), 0.0, 1.0)
                tint = _CASTLE_ARROW_BASE_TINT + (1 - _CASTLE_ARROW_BASE_TINT) * level_progress
                red, green, blue = (round(255 + (channel - 255) * tint) for channel in team_color)
                self._draw_arrow(start, destination, (red, green, blue), alpha, line_width=_CASTLE_ARROW_WIDTH)

    @staticmethod
    def _draw_arrow(start: Position, end: Position, color: tuple[int, int, int], alpha: int, line_width: float = _ARROW_WIDTH) -> None:
        x, y = end
        distance = math.dist(start, end)
        dx, dy = (x - start.x) / distance, (y - start.y) / distance
        head_half_width = _ARROW_HEAD_HALF_WIDTH + line_width - _ARROW_WIDTH
        head_length = _ARROW_HEAD_LENGTH * head_half_width / _ARROW_HEAD_HALF_WIDTH
        base_x, base_y = x - dx * head_length, y - dy * head_length
        tint = (*color, alpha)
        draw_line(*start, base_x, base_y, tint, line_width=line_width)
        draw_triangle_filled(x, y, base_x - dy * head_half_width, base_y + dx * head_half_width,
                             base_x + dy * head_half_width, base_y - dx * head_half_width, tint) # math i did not do myself (wink wink)

    @staticmethod
    def _draw_projectile(hit: Hit, age: float, texture: Texture) -> None:
        if age > _PROJECTILE_FLIGHT_TIME:
            return

        # Aim at where the target is drawn now, since it might be moving between tiles
        end = Position(*hit.target.position)
        projectile_position = CombatPlayback._get_point_on_line(hit.start, end, age / _PROJECTILE_FLIGHT_TIME)
        projectile_angle = get_angle_degrees(*hit.start, *end)

        draw_texture_rect(texture, XYWH(*projectile_position, texture.width, texture.height), angle = projectile_angle, pixelated = True)

    @staticmethod
    def _draw_slash(hit: Hit, age: float) -> None:
        """A diagonal line that sweeps down across the target, then fades."""
        if age >= _SLASH_DURATION:
            return

        progress = age / _SLASH_DURATION
        x, y = hit.target.position
        half = _SLASH_LENGTH / 2 * math.sqrt(0.5) # it's diagonal, so this is its size on each axis
        start = Position(x - half * hit.swing, y + half)
        end = Position(x + half * hit.swing, y - half)
        tip = CombatPlayback._get_point_on_line(start, end, min(1.0, progress * 2)) # fully drawn halfway through
        draw_line(*start, *tip, (255, 255, 255, round(255 * (1 - progress))), line_width=_SLASH_WIDTH)

    @staticmethod
    def _draw_shockwave(hit: Hit, age: float) -> None:
        """A ring that grows from the target and fades."""
        if age >= _SHOCKWAVE_DURATION:
            return

        progress = age / _SHOCKWAVE_DURATION
        radius = _SHOCKWAVE_START_RADIUS + (_SHOCKWAVE_END_RADIUS - _SHOCKWAVE_START_RADIUS) * progress
        tint = (255, 255, 255, round(255 * (1 - progress)))
        draw_circle_outline(*hit.target.position, radius, tint, _SHOCKWAVE_WIDTH, num_segments=32) # arcade uses too few by default

    @staticmethod
    def _draw_heal_beam(hit: Hit, age: float) -> None:
        """A green beam from the Mage to the healed ally, so it's clear who healed whom."""
        if age >= _HEAL_BEAM_DURATION or hit.attacker is hit.target:
            return

        fade = 1 - age / _HEAL_BEAM_DURATION
        start, end = hit.attacker.position, hit.target.position
        draw_line(*start, *end, (*_HEAL_COLOR, round(100 * fade)), line_width=6) # soft glow
        draw_line(*start, *end, (*_HEAL_COLOR, round(255 * fade)), line_width=2)

    @staticmethod
    def _draw_explosion(hit: Hit, age: float, splash_radius: float) -> None:
        """A fiery circle that grows to the size of the splash area once the fireball lands."""
        if not 0 <= age < _EXPLOSION_DURATION:
            return

        progress = age / _EXPLOSION_DURATION
        radius = splash_radius * TILE_WIDTH * math.sqrt(progress) # grows fast at first, then slows down
        fade = 1 - progress
        draw_circle_filled(*hit.target.position, radius, (*_EXPLOSION_COLOR, round(110 * fade)), num_segments=32)
        draw_circle_outline(*hit.target.position, radius, (*_EXPLOSION_COLOR, round(255 * fade)), 2, num_segments=32)
