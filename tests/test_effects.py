"""Tests of the effects."""

import pytest

from custom_components.zbt2_light.effects import EFFECTS, dim, frames

GOLD = (255, 176, 0)


def test_steady_light_is_one_color() -> None:
    assert frames(GOLD, 255, "off") == (GOLD,)
    assert frames(GOLD, 102, "off") == ((102, 70, 0),)


def test_blink_goes_dark() -> None:
    assert frames(GOLD, 255, "blink") == (GOLD, (0, 0, 0))


@pytest.mark.parametrize("effect", EFFECTS)
def test_every_effect_starts_with_the_color(effect: str) -> None:
    assert frames(GOLD, 255, effect)[0] == GOLD


def test_pulse_never_goes_dark() -> None:
    assert min(red for red, _, _ in frames(GOLD, 255, "pulse")) == 51


def test_darkest_pulse_still_glows() -> None:
    assert (0, 0, 0) not in frames(GOLD, 1, "pulse")


def test_breathe_goes_dark_in_the_middle() -> None:
    assert frames(GOLD, 255, "breathe")[6] == (0, 0, 0)


def test_dim_light_keeps_its_channels() -> None:
    assert dim((255, 10, 0), 1 / 255) == (1, 1, 0)
    assert dim((0, 0, 0), 1) == (0, 0, 0)
