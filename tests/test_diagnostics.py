"""Tests of the diagnostics."""

import json

from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.core import HomeAssistant

from custom_components.zbt2_light.diagnostics import (
    ATTRIBUTES,
    async_get_config_entry_diagnostics,
)

from .conftest import SERIAL_NUMBER, Adapter
from .test_light import Setup, ready


async def test_diagnostics(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, entry: MockConfigEntry
) -> None:
    await ready(hass, adapter, setup)
    data = await async_get_config_entry_diagnostics(hass, entry)
    assert data["problem"] is None
    assert data["states"][0]["state"] == "unknown"
    assert SERIAL_NUMBER not in json.dumps(data)
    # The attribute night_mode exists only with a night mode.
    assert set(data["states"][0]["attributes"]) == set(ATTRIBUTES) - {"night_mode"}

    adapter.stop()
    data = await async_get_config_entry_diagnostics(hass, entry)
    assert data["problem"] == "AdapterError: ZHA is not running"
