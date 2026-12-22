"""Tests of the blueprints with a real automation."""

import asyncio
from collections.abc import Awaitable, Callable
from pathlib import Path
import shutil

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from .conftest import ENTITY, Adapter, until
from .test_light import QUIET, ready, state

type Setup = Callable[[], Awaitable[None]]

BLUEPRINTS = Path(__file__).parent.parent / "blueprints/automation/zbt2_light"
GREEN = (0, 80, 24)
GOLD = (102, 70, 0)
RED = (102, 16, 0)


async def price_automation(hass: HomeAssistant, price: str) -> None:
    folder = Path(hass.config.path("blueprints/automation/zbt2_light"))

    def copy() -> None:
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy(BLUEPRINTS / "electricity_price.yaml", folder)

    await hass.async_add_executor_job(copy)
    hass.states.async_set("sensor.price", price)
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "id": "price",
                "alias": "Price",
                "use_blueprint": {
                    "path": "zbt2_light/electricity_price.yaml",
                    "input": {
                        "light": ENTITY,
                        "price_entity": "sensor.price",
                        "cheap_below": 0.1,
                        "expensive_above": 0.3,
                        "transition": 0,
                    },
                },
            }
        },
    )
    await hass.async_block_till_done()


async def test_price_colors(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await price_automation(hass, "0.2")
    hass.states.async_set("sensor.price", "0.05")
    await until(lambda: adapter.sent and adapter.sent[-1] == GREEN)
    hass.states.async_set("sensor.price", "0.2")
    await until(lambda: adapter.sent[-1] == GOLD)
    hass.states.async_set("sensor.price", "0.5")
    await until(lambda: adapter.sent[-1] == RED)
    assert hass.states.get(ENTITY).attributes["rgb_color"] == (255, 40, 0)


async def test_same_level_is_not_sent_again(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await price_automation(hass, "0.2")
    hass.states.async_set("sensor.price", "0.5")
    await until(lambda: adapter.sent and adapter.sent[-1] == RED)
    count = len(adapter.sent)
    hass.states.async_set("sensor.price", "0.6")
    await asyncio.sleep(QUIET)
    assert len(adapter.sent) == count


async def test_unknown_price_keeps_the_color(
    hass: HomeAssistant,
    adapter: Adapter,
    setup: Setup,
    caplog: pytest.LogCaptureFixture,
) -> None:
    await ready(hass, adapter, setup)
    await price_automation(hass, "0.2")
    hass.states.async_set("sensor.price", "0.05")
    await until(lambda: adapter.sent and adapter.sent[-1] == GREEN)
    hass.states.async_set("sensor.price", "unavailable")
    # Run it the way another automation would, without its conditions.
    await hass.services.async_call(
        "automation",
        "trigger",
        {"entity_id": "automation.price", "skip_condition": True},
        blocking=True,
    )
    await asyncio.sleep(QUIET)
    assert adapter.sent[-1] == GREEN
    assert state(hass) == "on"
    assert "Error" not in caplog.text
