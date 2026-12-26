"""Tests of the blueprints with a real automation."""

import asyncio
from collections.abc import Awaitable, Callable
from pathlib import Path
import shutil
from typing import Any

import pytest
import yaml

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from .conftest import ENTITY, Adapter, until
from .test_light import QUIET, ready, state, turn_on

type Setup = Callable[[], Awaitable[None]]

BLUEPRINTS = Path(__file__).parent.parent / "blueprints/automation/zbt2_light"
GREEN = (0, 80, 24)
GOLD = (102, 70, 0)
RED = (102, 16, 0)


async def automation(
    hass: HomeAssistant, name: str, blueprint: str, inputs: dict[str, Any]
) -> None:
    folder = Path(hass.config.path("blueprints/automation/zbt2_light"))

    def copy() -> None:
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy(BLUEPRINTS / blueprint, folder)

    await hass.async_add_executor_job(copy)
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "id": name.lower(),
                "alias": name,
                "use_blueprint": {
                    "path": f"zbt2_light/{blueprint}",
                    "input": {"light": ENTITY, **inputs},
                },
            }
        },
    )
    await hass.async_block_till_done()


async def price_automation(hass: HomeAssistant, price: str) -> None:
    hass.states.async_set("sensor.price", price)
    await automation(
        hass,
        "Price",
        "electricity_price.yaml",
        {
            "price_entity": "sensor.price",
            "cheap_below": 0.1,
            "expensive_above": 0.3,
            "transition": 0,
        },
    )


def shown(hass: HomeAssistant) -> tuple[Any, Any]:
    light = hass.states.get(ENTITY)
    assert light
    return light.attributes.get("effect"), light.attributes.get("rgb_color")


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


URGENT = ("blink", (255, 0, 0))
ATTENTION = ("pulse", (255, 90, 0))
RUNNING = ("breathe", (0, 80, 255))
CALM = ("off", (255, 176, 0))


async def home_automation(hass: HomeAssistant) -> None:
    await automation(
        hass,
        "Home",
        "home_status.yaml",
        {
            "urgent_entities": ["binary_sensor.garage", "binary_sensor.leak"],
            "attention_entities": ["binary_sensor.parcel"],
            "running_entities": ["switch.washer"],
        },
    )


async def test_home_status_shows_the_most_important_thing(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    for entity in ("garage", "leak", "parcel"):
        hass.states.async_set(f"binary_sensor.{entity}", "off")
    hass.states.async_set("switch.washer", "off")
    await home_automation(hass)
    hass.states.async_set("switch.washer", "on")
    await until(lambda: shown(hass) == RUNNING)
    hass.states.async_set("binary_sensor.parcel", "on")
    await until(lambda: shown(hass) == ATTENTION)
    hass.states.async_set("binary_sensor.garage", "on")
    await until(lambda: shown(hass) == URGENT)
    hass.states.async_set("binary_sensor.garage", "off")
    hass.states.async_set("binary_sensor.parcel", "off")
    hass.states.async_set("switch.washer", "off")
    await until(lambda: shown(hass) == CALM)


@pytest.mark.parametrize("lost", ["unavailable", "unknown", None])
async def test_lost_urgent_entity_is_never_calm(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, lost: str | None
) -> None:
    await ready(hass, adapter, setup)
    for entity in ("garage", "leak", "parcel"):
        hass.states.async_set(f"binary_sensor.{entity}", "off")
    hass.states.async_set("switch.washer", "on")
    await home_automation(hass)
    hass.states.async_set("switch.washer", "off")
    await until(lambda: shown(hass) == CALM)
    if lost:
        hass.states.async_set("binary_sensor.leak", lost)
    else:
        hass.states.async_remove("binary_sensor.leak")
    await until(lambda: shown(hass) == ATTENTION)
    # A real problem still wins over a sensor that does not answer.
    hass.states.async_set("binary_sensor.garage", "on")
    await until(lambda: shown(hass) == URGENT)
    hass.states.async_set("binary_sensor.garage", "off")
    hass.states.async_set("binary_sensor.leak", "off")
    await until(lambda: shown(hass) == CALM)


async def test_lost_appliance_is_calm(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    for entity in ("garage", "leak", "parcel"):
        hass.states.async_set(f"binary_sensor.{entity}", "off")
    hass.states.async_set("switch.washer", "on")
    await home_automation(hass)
    hass.states.async_set("switch.washer", "unavailable")
    await until(lambda: shown(hass) == CALM)


async def test_voice_assistant_returns_to_the_color_before(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    assert await async_setup_component(hass, "scene", {})
    await turn_on(hass, rgb_color=(255, 0, 0))
    satellite = "assist_satellite.kitchen"
    hass.states.async_set(satellite, "idle")
    await automation(hass, "Voice", "voice_assistant.yaml", {"satellite": satellite})
    hass.states.async_set(satellite, "listening")
    await until(lambda: shown(hass) == ("breathe", (0, 160, 255)))
    hass.states.async_set(satellite, "responding")
    await until(lambda: shown(hass) == ("breathe", (0, 220, 120)))
    hass.states.async_set(satellite, "idle")
    await until(lambda: shown(hass) == ("off", (255, 0, 0)))


@pytest.mark.parametrize("lost", ["unavailable", "unknown", None])
async def test_entity_lost_before_the_automation_loads(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, lost: str | None
) -> None:
    await ready(hass, adapter, setup)
    hass.states.async_set("binary_sensor.garage", "off")
    if lost:
        hass.states.async_set("binary_sensor.leak", lost)
    await turn_on(hass, rgb_color=CALM[1], brightness=102)
    await home_automation(hass)
    hass.bus.async_fire("automation_reloaded")
    await until(lambda: shown(hass) == ATTENTION)


async def test_home_status_without_entities_is_calm(
    hass: HomeAssistant, adapter: Adapter, setup: Setup
) -> None:
    await ready(hass, adapter, setup)
    await automation(hass, "Home", "home_status.yaml", {})
    hass.bus.async_fire("automation_reloaded")
    await until(lambda: shown(hass) == CALM)


@pytest.mark.parametrize("lost", ["unavailable", "unknown", None])
async def test_example_in_the_readme(
    hass: HomeAssistant, adapter: Adapter, setup: Setup, lost: str | None
) -> None:
    readme = Path(__file__).parent.parent / "README.md"
    text = await hass.async_add_executor_job(readme.read_text)
    example = next(
        block.split("```")[0]
        for block in text.split("```yaml\n")[1:]
        if block.startswith("alias: State of the home")
    )
    await ready(hass, adapter, setup)
    if lost:
        hass.states.async_set("binary_sensor.garage_door", lost)
    assert await async_setup_component(
        hass, "automation", {"automation": yaml.safe_load(example)}
    )
    await hass.async_block_till_done()
    hass.bus.async_fire("automation_reloaded")
    await until(lambda: shown(hass) == ATTENTION)
    hass.states.async_set("binary_sensor.garage_door", "on")
    await until(lambda: shown(hass) == URGENT)
    hass.states.async_set("binary_sensor.garage_door", "off")
    await until(lambda: shown(hass) == CALM)
