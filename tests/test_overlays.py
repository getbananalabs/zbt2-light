"""Tests of the flash, the transitions and the pulse while devices can join."""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import timedelta
from typing import Any
from unittest.mock import Mock

import bellows.types as t
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.zbt2_light import effects, light

from .conftest import ENTITY, FRAME, Adapter, until
from .test_light import BLACK, QUIET, RED, ready, state, turn_off, turn_on

type Setup = Callable[[], Awaitable[None]]

GREEN = (0, 255, 0)
BLUE = effects.JOINING_COLOR


def network(adapter: Adapter, status: Any) -> None:
    """Simulate a message of the adapter about the network."""
    adapter.ezsp.handle_callback("stackStatusHandler", [status])


async def test_short_flash_returns_to_the_state(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED)
    await until(lambda: adapter.sent == [RED])
    await turn_on(hass, flash="short", rgb_color=GREEN)
    await until(lambda: len(adapter.sent) >= 6)
    assert adapter.sent[:6] == [RED, GREEN, BLACK, GREEN, BLACK, RED]
    current = hass.states.get(ENTITY)
    assert current.attributes["rgb_color"] == RED
    await asyncio.sleep(QUIET)
    assert len(adapter.sent) == 6


async def test_long_flash(hass: HomeAssistant, adapter: Adapter, setup: Setup) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED)
    await turn_on(hass, flash="long")
    # The first red of the flash is already shown, so it is not sent again.
    await until(lambda: adapter.sent.count(BLACK) == effects.FLASHES["long"])
    await until(lambda: adapter.sent[-1] == RED)
    assert len(adapter.sent) == 1 + 2 * effects.FLASHES["long"]


async def test_flash_of_a_light_that_is_off(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, flash="short", rgb_color=GREEN)
    await until(lambda: len(adapter.sent) >= 4)
    await asyncio.sleep(QUIET)
    assert adapter.sent == [GREEN, BLACK, GREEN, BLACK]
    # A light that was never used keeps its unknown state.
    assert state(hass) == "unknown"


async def test_flash_continues_an_effect(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED, effect="blink")
    await until(lambda: len(adapter.sent) >= 2)
    await turn_on(hass, flash="short", rgb_color=GREEN)
    await until(lambda: GREEN in adapter.sent)
    await until(lambda: adapter.sent.count(RED) >= 3)
    assert hass.states.get(ENTITY).attributes["effect"] == "blink"


async def test_transition_fades_between_steady_colors(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=(200, 0, 0))
    await until(lambda: adapter.sent == [(200, 0, 0)])
    await turn_on(hass, rgb_color=(0, 0, 200), transition=4 * FRAME)
    await until(lambda: adapter.sent[-1] == (0, 0, 200))
    await asyncio.sleep(QUIET)
    assert adapter.sent == [
        (200, 0, 0),
        (150, 0, 50),
        (100, 0, 100),
        (50, 0, 150),
        (0, 0, 200),
    ]


async def test_transition_to_off_and_back(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=(200, 0, 0))
    await until(lambda: adapter.sent == [(200, 0, 0)])
    await hass.services.async_call(
        "light",
        "turn_off",
        {"entity_id": ENTITY, "transition": 2 * FRAME},
        blocking=True,
    )
    await until(lambda: adapter.sent[-1] == BLACK)
    assert adapter.sent == [(200, 0, 0), (100, 0, 0), BLACK]
    assert state(hass) == "off"
    await turn_on(hass, transition=2 * FRAME)
    await until(lambda: adapter.sent[-1] == (200, 0, 0))
    assert adapter.sent[-2] == (100, 0, 0)


async def test_transition_into_an_effect_starts_it_at_once(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=GREEN)
    await until(lambda: adapter.sent == [GREEN])
    await turn_on(hass, rgb_color=RED, effect="blink", transition=10 * FRAME)
    await until(lambda: len(adapter.sent) >= 3)
    assert adapter.sent[1:3] == [RED, BLACK]


async def test_change_during_a_transition_starts_where_it_is(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=(200, 0, 0))
    await until(lambda: adapter.sent == [(200, 0, 0)])
    await turn_on(hass, rgb_color=(0, 0, 200), transition=40 * FRAME)
    await until(lambda: len(adapter.sent) >= 3)
    await turn_on(hass, rgb_color=(200, 0, 0), transition=2 * FRAME)
    await until(lambda: adapter.sent[-1] == (200, 0, 0))
    # No jump back to blue: the fade starts from the color shown last.
    assert all(color[2] < 30 for color in adapter.sent[1:])


@pytest.mark.parametrize(
    ("opened", "closed"),
    [
        (t.EmberStatus.NETWORK_OPENED, t.EmberStatus.NETWORK_CLOSED),
        (t.sl_Status.ZIGBEE_NETWORK_OPENED, t.sl_Status.ZIGBEE_NETWORK_CLOSED),
    ],
)
async def test_pulse_while_devices_can_join(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, opened: Any, closed: Any
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED)
    await until(lambda: adapter.sent == [RED])
    network(adapter, opened)
    await until(lambda: len(adapter.sent) >= 8)
    pulse = effects.frames(BLUE, 255, effects.JOINING_EFFECT)
    assert adapter.sent[1:8] == [*pulse, pulse[0]]
    network(adapter, closed)
    await until(lambda: adapter.sent[-1] == RED)
    count = len(adapter.sent)
    await asyncio.sleep(QUIET)
    assert len(adapter.sent) == count
    assert hass.states.get(ENTITY).attributes["rgb_color"] == RED


async def test_other_messages_are_ignored(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED)
    await until(lambda: adapter.sent == [RED])
    network(adapter, t.EmberStatus.NETWORK_UP)
    adapter.ezsp.handle_callback("stackStatusHandler", [])
    adapter.ezsp.handle_callback("incomingMessageHandler", [1, 2, 3])
    await asyncio.sleep(QUIET)
    assert adapter.sent == [RED]


async def test_pulse_ends_by_itself(
    hass: HomeAssistant,
    adapter: Adapter,
    setup: Setup,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(light, "JOINING_LIMIT", 4 * FRAME)
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED)
    network(adapter, t.sl_Status.ZIGBEE_NETWORK_OPENED)
    await until(lambda: BLUE in adapter.sent)
    await until(lambda: adapter.sent[-1] == RED)


async def test_pulse_ends_when_zha_restarts(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED)
    first = adapter.ezsp
    network(adapter, t.sl_Status.ZIGBEE_NETWORK_OPENED)
    await until(lambda: BLUE in adapter.sent)
    adapter.stop()
    adapter.start()
    await until(lambda: adapter.sent[-1] == RED)
    # The old connection is not watched any more.
    first.handle_callback("stackStatusHandler", [t.sl_Status.ZIGBEE_NETWORK_OPENED])
    count = len(adapter.sent)
    await asyncio.sleep(QUIET)
    assert len(adapter.sent) == count
    # The new one is.
    network(adapter, t.sl_Status.ZIGBEE_NETWORK_OPENED)
    await until(lambda: adapter.sent[-1] != RED)


async def test_pulse_on_a_new_light_ends_dark(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    network(adapter, t.sl_Status.ZIGBEE_NETWORK_OPENED)
    await until(lambda: BLUE in adapter.sent)
    network(adapter, t.sl_Status.ZIGBEE_NETWORK_CLOSED)
    await until(lambda: adapter.sent[-1] == BLACK)
    await asyncio.sleep(QUIET)
    assert adapter.sent[-1] == BLACK
    assert state(hass) == "unknown"


async def test_pulse_can_be_turned_off(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, entry: MockConfigEntry
) -> None:
    hass.config_entries.async_update_entry(entry, options={"show_joining": False})
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED)
    network(adapter, t.sl_Status.ZIGBEE_NETWORK_OPENED)
    await asyncio.sleep(QUIET)
    assert adapter.sent == [RED]


async def test_pulse_and_flash_respect_the_night(
    hass: HomeAssistant,
    adapter: Adapter,
    setup: Setup,
    entry: MockConfigEntry,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(light.Zbt2Light, "_is_night", lambda self, now=None: True)
    hass.config_entries.async_update_entry(
        entry, options={"night_mode": True, "night_brightness": 10}
    )
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED, brightness=255)
    await turn_on(hass, flash="short", rgb_color=(255, 255, 255), brightness=255)
    await until(lambda: (26, 26, 26) in adapter.sent)
    network(adapter, t.sl_Status.ZIGBEE_NETWORK_OPENED)
    await until(lambda: len(adapter.sent) >= 10)
    assert max(max(color) for color in adapter.sent) <= 26


async def test_bellows_without_callbacks(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    adapter.start()
    adapter.ezsp.add_callback = Mock(side_effect=AttributeError)
    await setup()
    await until(lambda: state(hass) != "unavailable")
    await turn_on(hass, rgb_color=RED)
    await until(lambda: adapter.sent == [RED])


async def test_newest_command_stops_a_flash(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED)
    await until(lambda: adapter.sent == [RED])
    await turn_on(hass, flash="long", rgb_color=GREEN)
    await until(lambda: GREEN in adapter.sent)
    await turn_off(hass)
    await until(lambda: adapter.sent[-1] == BLACK)
    count = len(adapter.sent)
    await asyncio.sleep(QUIET)
    assert len(adapter.sent) == count
    assert count < 6


async def test_turn_off_with_a_flash(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED)
    await until(lambda: adapter.sent == [RED])
    await hass.services.async_call(
        "light", "turn_off", {"entity_id": ENTITY, "flash": "short"}, blocking=True
    )
    await until(lambda: len(adapter.sent) >= 5)
    await asyncio.sleep(QUIET)
    assert adapter.sent == [RED, RED, BLACK, RED, BLACK]
    assert state(hass) == "off"


async def test_flash_checks_the_effect(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    with pytest.raises(ServiceValidationError):
        await turn_on(hass, flash="short", effect="rainbow")


async def test_first_command_has_no_fade(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED, transition=10 * FRAME)
    await until(lambda: adapter.sent == [RED])


async def test_night_during_a_fade(
    hass: HomeAssistant,
    adapter: Adapter,
    setup: Setup,
    entry: MockConfigEntry,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    night = [False]
    monkeypatch.setattr(light.Zbt2Light, "_is_night", lambda self, now=None: night[0])
    hass.config_entries.async_update_entry(
        entry, options={"night_mode": True, "night_brightness": 10}
    )
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=(0, 0, 10), brightness=255)
    await until(lambda: adapter.sent == [(0, 0, 10)])
    await turn_on(hass, rgb_color=(0, 0, 255), transition=60 * FRAME)
    await until(lambda: len(adapter.sent) >= 3)
    night[0] = True
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=1))
    await asyncio.sleep(2 * FRAME)
    start = len(adapter.sent)
    await until(lambda: adapter.sent[-1] == (0, 0, 26), limit=5)
    assert all(
        color[2] <= max(adapter.sent[start - 1][2], 26)
        for color in adapter.sent[start:]
    )


async def test_pulse_follows_the_effect_speed(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, entry: MockConfigEntry
) -> None:
    hass.config_entries.async_update_entry(entry, options={"effect_speed": "slowest"})
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED)
    await until(lambda: adapter.sent == [RED])
    network(adapter, t.sl_Status.ZIGBEE_NETWORK_OPENED)
    await asyncio.sleep(12 * FRAME)
    assert len(adapter.sent) <= 6


async def test_unload_stops_watching_the_network(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, entry: MockConfigEntry
) -> None:
    await ready(hass, adapter, setup)
    before = len(adapter.ezsp._callbacks)
    await turn_on(hass, rgb_color=RED)
    await until(lambda: adapter.sent == [RED])
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert len(adapter.ezsp._callbacks) == before - 1
