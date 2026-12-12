import time
from enum import Enum
from functools import cache

from arcade import Sound as ArcadeSound, load_sound, play_sound

_VOLUME = 0.4
_MIN_INTERVAL = 0.08 # in seconds, so many units attacking at once don't turn into noise


class Sound(Enum):
    """The value is the name of the file in client/assets/sounds."""
    ARROW = "arrow"
    FIREBALL = "fireball"
    SLASH = "slash"
    SLAM = "slam"
    CASTLE_HIT = "castle_hit"
    BUY = "buy"
    VICTORY = "victory"
    DEFEAT = "defeat"


_last_played: dict[Sound, float] = {}


@cache # load each file only once
def _load(sound: Sound) -> ArcadeSound:
    return load_sound(f"client/assets/sounds/{sound.value}.wav")


def play(sound: Sound) -> None:
    """Play a sound, unless the same one started a moment ago."""
    now = time.perf_counter()
    if now - _last_played.get(sound, -_MIN_INTERVAL) < _MIN_INTERVAL:
        return
    _last_played[sound] = now
    play_sound(_load(sound), volume=_VOLUME)
