"""Effects of the light.

The firmware knows only one command, "show this color". An effect is therefore
a list of brightness levels that the light sends one after another.
"""

from math import cos, pi
from typing import Final

from homeassistant.components.light import EFFECT_OFF

type Color = tuple[int, int, int]

# Seconds between two colors. The commands share the serial line with Zigbee,
# so the light never sends more than two of them per second.
FRAME: Final = 0.5


def _wave(frames: int, lowest: float) -> tuple[float, ...]:
    """Return a smooth wave that starts at full brightness."""
    middle = (1 + lowest) / 2
    return tuple(
        middle + (1 - middle) * cos(2 * pi * frame / frames) for frame in range(frames)
    )


EFFECTS: Final[dict[str, tuple[float, ...]]] = {
    EFFECT_OFF: (1,),
    "blink": (1, 0),
    "pulse": _wave(6, 0.2),
    "breathe": _wave(12, 0),
}


# Blinks of a short and a long flash, one per second.
FLASHES: Final = {"short": 2, "long": 10}

# The pulse that shows that new Zigbee devices can join, in the blue of Home
# Assistant.
JOINING_COLOR: Final[Color] = (3, 169, 244)
JOINING_EFFECT: Final = "pulse"


def flash(color: Color, brightness: int, length: str) -> list[Color]:
    """Return the colors of a flash."""
    on = dim(color, brightness / 255)
    return [on, (0, 0, 0)] * FLASHES.get(length, FLASHES["short"])


def fade(start: Color, end: Color, steps: int) -> list[Color]:
    """Return the colors between two colors, the last one included."""
    steps = max(1, steps)
    return [
        (
            round(start[0] + (end[0] - start[0]) * step / steps),
            round(start[1] + (end[1] - start[1]) * step / steps),
            round(start[2] + (end[2] - start[2]) * step / steps),
        )
        for step in range(1, steps + 1)
    ]


def frames(color: Color, brightness: int, effect: str) -> tuple[Color, ...]:
    """Return the colors to show, one after another and then again."""
    return tuple(
        dim(color, brightness / 255 * level) for level in EFFECTS.get(effect, (1,))
    )


def dim(color: Color, level: float) -> Color:
    """Return the color at a level from 0 to 1.

    A channel that should glow never falls to zero, otherwise a very dim light
    would go dark or change its color.
    """
    if level <= 0:
        return (0, 0, 0)
    red, green, blue = (
        max(1, round(channel * level)) if channel else 0 for channel in color
    )
    return red, green, blue
