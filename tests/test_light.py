"""Tests of the light."""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import timedelta
from typing import Any
from unittest.mock import Mock

from bellows.exception import EzspError
from bellows.ezsp import xncp
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.util import dt as dt_util

from custom_components.zbt2_light.const import DOMAIN
from custom_components.zbt2_light.light import Zbt2Light

from .conftest import ENTITY, FRAME, Adapter, until

type Setup = Callable[[], Awaitable[None]]

BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
QUIET = 8 * FRAME


async def turn_on(hass: HomeAssistant, **data: Any) -> None:
    await hass.services.async_call(
        "light", "turn_on", {"entity_id": ENTITY, **data}, blocking=True
    )


async def turn_off(hass: HomeAssistant) -> None:
    await hass.services.async_call(
        "light", "turn_off", {"entity_id": ENTITY}, blocking=True
    )


def state(hass: HomeAssistant) -> str:
    current = hass.states.get(ENTITY)
    assert current
    return current.state


async def ready(hass: HomeAssistant, adapter: Adapter, setup: Setup) -> None:
    adapter.start()
    await setup()
    await until(lambda: state(hass) != "unavailable")


async def test_new_light_leaves_the_adapter_alone(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await asyncio.sleep(QUIET)
    assert state(hass) == "unknown"
    assert adapter.sent == []


async def test_turn_on_and_off(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED, brightness=128)
    await until(lambda: adapter.sent == [(128, 0, 0)])
    assert state(hass) == "on"
    await turn_off(hass)
    await until(lambda: adapter.sent[-1] == BLACK)
    assert state(hass) == "off"
    # The color returns without asking for it again.
    await turn_on(hass)
    await until(lambda: adapter.sent[-1] == (128, 0, 0))


async def test_steady_light_sends_once(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED)
    await asyncio.sleep(QUIET)
    assert adapter.sent == [RED]
    # The adapter could have been reset without a new connection.
    await turn_on(hass)
    await asyncio.sleep(QUIET)
    assert adapter.sent == [RED, RED]


async def test_blink_repeats_until_the_effect_is_off(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED, effect="blink")
    await until(lambda: len(adapter.sent) >= 6)
    assert adapter.sent[:6] == [RED, BLACK] * 3
    await turn_on(hass, effect="off")
    await until(lambda: adapter.sent[-1] == RED)
    await asyncio.sleep(2 * FRAME)
    count = len(adapter.sent)
    await asyncio.sleep(QUIET)
    assert len(adapter.sent) == count
    assert adapter.sent[-1] == RED


async def test_quick_changes_are_merged(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    adapter.answer_after = FRAME
    for level in range(1, 100):
        await turn_on(hass, rgb_color=GREEN, brightness=level)
    await until(lambda: adapter.sent and adapter.sent[-1] == (0, 99, 0))
    assert len(adapter.sent) < 10
    assert not adapter.overlapped


async def test_unknown_effect(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    with pytest.raises(ServiceValidationError, match="rainbow"):
        await turn_on(hass, effect="rainbow")
    assert adapter.sent == []


async def test_color_returns_after_zha_restarts(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED)
    await until(lambda: adapter.sent == [RED])
    adapter.stop()
    await until(lambda: state(hass) == "unavailable")
    adapter.start()
    await until(lambda: adapter.sent == [RED, RED])
    await until(lambda: state(hass) == "on")


async def test_color_returns_when_zha_restarts_during_a_command(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    adapter.answer_after = 2 * FRAME
    await turn_on(hass, rgb_color=RED)
    await until(lambda: adapter.running)
    adapter.stop()
    adapter.start()
    await until(lambda: adapter.sent == [RED, RED])


async def test_light_waits_for_zha(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await setup()
    assert state(hass) == "unavailable"
    adapter.start()
    await until(lambda: state(hass) == "unknown")


async def test_failed_command_is_repeated(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    adapter.error = EzspError("EZSP is not running")
    await turn_on(hass, rgb_color=RED)
    await until(lambda: state(hass) == "unavailable")
    adapter.error = None
    await until(lambda: adapter.sent == [RED])
    await until(lambda: state(hass) == "on")


async def test_unsupported_firmware_opens_an_issue(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    issues = ir.async_get(hass)
    adapter.features = xncp.FirmwareFeatures.NONE
    adapter.start()
    await setup()
    await until(lambda: issues.async_get_issue(DOMAIN, "unsupported_firmware"))
    assert state(hass) == "unavailable"
    # The firmware gets updated.
    adapter.stop()
    adapter.features = xncp.FirmwareFeatures.LED_CONTROL
    adapter.start()
    await until(lambda: not issues.async_get_issue(DOMAIN, "unsupported_firmware"))


async def test_unknown_internals_open_an_issue(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    adapter.start()
    del adapter.ezsp._xncp_features
    await setup()
    issues = ir.async_get(hass)
    await until(lambda: issues.async_get_issue(DOMAIN, "incompatible"))
    assert state(hass) == "unavailable"


async def test_missing_command_in_bellows_opens_an_issue(
    hass: HomeAssistant,
    adapter: Adapter,
    setup: Setup,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delattr(xncp, "SetLedStateReq")
    adapter.start()
    await setup()
    issues = ir.async_get(hass)
    await until(lambda: issues.async_get_issue(DOMAIN, "incompatible"))


async def test_state_survives_a_reload(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, entry: MockConfigEntry
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED, brightness=20)
    await until(lambda: adapter.sent == [(20, 0, 0)])
    assert await hass.config_entries.async_reload(entry.entry_id)
    await until(lambda: adapter.sent == [(20, 0, 0)] * 2)
    assert state(hass) == "on"

    # The color is remembered even when the light is off.
    await turn_off(hass)
    await until(lambda: adapter.sent[-1] == BLACK)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await until(lambda: adapter.sent[-2:] == [BLACK] * 2)
    assert state(hass) == "off"
    await turn_on(hass)
    await until(lambda: adapter.sent[-1] == (20, 0, 0))


async def test_new_light_stays_untouched_after_a_reload(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, entry: MockConfigEntry
) -> None:
    await ready(hass, adapter, setup)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await until(lambda: state(hass) == "unknown")
    assert adapter.sent == []


async def test_unload_stops_the_effect(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, entry: MockConfigEntry
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED, effect="breathe")
    await until(lambda: len(adapter.sent) > 2)
    assert await hass.config_entries.async_unload(entry.entry_id)
    count = len(adapter.sent)
    await asyncio.sleep(QUIET)
    assert len(adapter.sent) == count
    assert not adapter.running


async def test_rename_keeps_the_light_working(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED)
    await until(lambda: adapter.sent == [RED])
    er.async_get(hass).async_update_entity(ENTITY, new_entity_id="light.status")
    await hass.async_block_till_done()
    await hass.services.async_call(
        "light",
        "turn_on",
        {"entity_id": "light.status", "rgb_color": GREEN},
        blocking=True,
    )
    await until(lambda: adapter.sent[-1] == GREEN)


@pytest.mark.parametrize(
    "error", [asyncio.CancelledError(), RuntimeError("unexpected"), TimeoutError()]
)
async def test_light_recovers_from_any_error(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, error: BaseException
) -> None:
    await ready(hass, adapter, setup)
    adapter.error = error
    await turn_on(hass, rgb_color=RED)
    await until(lambda: state(hass) == "unavailable")
    adapter.error = None
    await until(lambda: state(hass) == "on")
    assert adapter.sent == [RED]


async def test_unexpected_error_outside_of_a_command(
    hass: HomeAssistant,
    adapter: Adapter,
    setup: Setup,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    await ready(hass, adapter, setup)
    with monkeypatch.context() as patch:
        patch.setattr(
            "homeassistant.components.zha.helpers.get_zha_gateway",
            Mock(side_effect=RuntimeError("unexpected")),
        )
        await turn_on(hass, rgb_color=RED)
        await until(lambda: state(hass) == "unavailable")
    await until(lambda: adapter.sent == [RED])
    assert "Unexpected error" in caplog.text


async def test_hanging_command_does_not_block(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, entry: MockConfigEntry
) -> None:
    await ready(hass, adapter, setup)
    adapter.answer_after = 3600
    await turn_on(hass, rgb_color=RED)
    await until(lambda: state(hass) == "unavailable")
    async with asyncio.timeout(2):
        assert await hass.config_entries.async_unload(entry.entry_id)
    assert not adapter.running


async def test_moved_helper_in_zha_opens_an_issue(
    hass: HomeAssistant,
    adapter: Adapter,
    setup: Setup,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delattr("homeassistant.components.zha.helpers.get_zha_gateway")
    adapter.start()
    await setup()
    issues = ir.async_get(hass)
    await until(lambda: issues.async_get_issue(DOMAIN, "incompatible"))


async def test_other_radio_type_opens_an_issue(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    data = {**adapter.zha.data, "radio_type": "ziggurat"}
    hass.config_entries.async_update_entry(adapter.zha, data=data)
    adapter.start()
    await setup()
    issues = ir.async_get(hass)
    await until(lambda: issues.async_get_issue(DOMAIN, "unsupported_radio"))


async def test_replaced_adapter_opens_an_issue(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, entry: MockConfigEntry
) -> None:
    await ready(hass, adapter, setup)
    issues = ir.async_get(hass)
    old = dict(adapter.zha.data)
    data = {**old, "device": {"path": "/dev/ttyUSB0"}}
    hass.config_entries.async_update_entry(adapter.zha, data=data)
    await until(lambda: issues.async_get_issue(DOMAIN, "adapter_not_used"))
    assert state(hass) == "unavailable"
    hass.config_entries.async_update_entry(adapter.zha, data=old)
    await until(lambda: not issues.async_get_issue(DOMAIN, "adapter_not_used"))


async def test_disabled_entity_can_be_removed(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, entry: MockConfigEntry
) -> None:
    await ready(hass, adapter, setup)
    er.async_get(hass).async_update_entity(
        ENTITY, disabled_by=er.RegistryEntryDisabler.USER
    )
    await hass.async_block_till_done()
    assert hass.states.get(ENTITY) is None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_incomplete_stored_data(
    hass: HomeAssistant, adapter: Adapter, entry: MockConfigEntry
) -> None:
    light = Zbt2Light(entry)
    light._restore({"is_on": True, "effect": "from another version"})
    assert light.is_on
    assert light.rgb_color == (255, 255, 255)
    assert light.effect == "off"


async def test_slow_effects(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, entry: MockConfigEntry
) -> None:
    hass.config_entries.async_update_entry(entry, options={"effect_speed": "slowest"})
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=RED, effect="blink")
    await until(lambda: len(adapter.sent) >= 2)
    started = asyncio.get_running_loop().time()
    await until(lambda: len(adapter.sent) >= 4)
    # Two more steps at three times the normal length.
    assert asyncio.get_running_loop().time() - started >= 5 * FRAME


@pytest.mark.parametrize(
    ("start", "end", "now", "night"),
    [
        ("22:00:00", "07:00:00", "23:30:00", True),
        ("22:00:00", "07:00:00", "06:59:59", True),
        ("22:00:00", "07:00:00", "07:00:00", False),
        ("22:00:00", "07:00:00", "12:00:00", False),
        ("01:00:00", "05:00:00", "03:00:00", True),
        ("01:00:00", "05:00:00", "23:00:00", False),
    ],
)
def test_night_window(
    hass: HomeAssistant, start: str, end: str, now: str, night: bool
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"serial_number": "X"},
        options={"night_mode": True, "night_start": start, "night_end": end},
    )
    light = Zbt2Light(entry)
    moment = dt_util.now().replace(
        hour=int(now[:2]), minute=int(now[3:5]), second=int(now[6:])
    )
    assert light._is_night(moment) is night


async def test_night_mode_dims_and_restores(
    hass: HomeAssistant,
    adapter: Adapter,
    setup: Setup,
    entry: MockConfigEntry,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = [dt_util.now().replace(hour=21, minute=59, second=59, microsecond=0)]
    monkeypatch.setattr(
        "custom_components.zbt2_light.light.dt_util.now", lambda: clock[0]
    )
    hass.config_entries.async_update_entry(
        entry,
        options={
            "night_mode": True,
            "night_start": "22:00:00",
            "night_end": "07:00:00",
            "night_brightness": 10,
        },
    )
    await ready(hass, adapter, setup)
    await turn_on(hass, rgb_color=(255, 255, 255), brightness=255)
    await until(lambda: adapter.sent == [(255, 255, 255)])
    assert hass.states.get(ENTITY).attributes["night_mode"] is False

    clock[0] = clock[0].replace(hour=22, second=0)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=1))
    await until(lambda: adapter.sent[-1] == (26, 26, 26))
    state = hass.states.get(ENTITY)
    # The state keeps what the user asked for.
    assert state.attributes["brightness"] == 255
    assert state.attributes["night_mode"] is True

    # A light that is dim already is not dimmed by the night mode.
    await turn_on(hass, brightness=20)
    await until(lambda: adapter.sent[-1] == (20, 20, 20))
    assert hass.states.get(ENTITY).attributes["night_mode"] is False
    await turn_on(hass, brightness=255)
    await until(lambda: adapter.sent[-1] == (26, 26, 26))

    clock[0] = clock[0].replace(hour=7) + timedelta(days=1)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=2))
    await until(lambda: adapter.sent[-1] == (255, 255, 255))
    assert hass.states.get(ENTITY).attributes["night_mode"] is False


async def test_options_flow(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, entry: MockConfigEntry
) -> None:
    await ready(hass, adapter, setup)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert flow["type"] == "form"
    schema = {str(key): key for key in flow["data_schema"].schema}
    assert schema["effect_speed"].description["suggested_value"] == "normal"
    assert schema["show_joining"].description["suggested_value"] is True
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {
            "effect_speed": "slower",
            "show_joining": False,
            "night": {
                "night_mode": True,
                "night_start": "23:00:00",
                "night_end": "06:00:00",
                "night_brightness": 5,
            },
        },
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    assert entry.options == {
        "effect_speed": "slower",
        "show_joining": False,
        "night_mode": True,
        "night_start": "23:00:00",
        "night_end": "06:00:00",
        "night_brightness": 5,
    }
    # The light was reloaded with the night mode.
    await until(lambda: "night_mode" in hass.states.get(ENTITY).attributes)


async def test_options_need_different_times(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, entry: MockConfigEntry
) -> None:
    await ready(hass, adapter, setup)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {
            "effect_speed": "normal",
            "show_joining": True,
            "night": {
                "night_mode": True,
                "night_start": "22:00:00",
                "night_end": "22:00:00",
                "night_brightness": 10,
            },
        },
    )
    assert result["type"] == "form"
    assert result["errors"] == {"night": "same_times"}
