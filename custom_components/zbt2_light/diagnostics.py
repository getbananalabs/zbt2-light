"""Diagnostics that are safe to share."""

from importlib.metadata import version
from typing import Any

from homeassistant.components.light import ATTR_BRIGHTNESS, ATTR_EFFECT, ATTR_RGB_COLOR
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import adapter
from .const import CONF_SERIAL_NUMBER

# Only attributes known to be harmless. The name of the light is the user's own.
ATTRIBUTES = (ATTR_BRIGHTNESS, ATTR_RGB_COLOR, ATTR_EFFECT, "night_mode")


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return what helps to find a problem, without the serial number."""
    problem: str | None = None
    try:
        adapter.connection(hass, entry.data[CONF_SERIAL_NUMBER])
    except adapter.AdapterError as err:
        problem = f"{type(err).__name__}: {err}"
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    states = [hass.states.get(entity.entity_id) for entity in entities]
    return {
        "bellows": await hass.async_add_executor_job(version, "bellows"),
        "problem": problem,
        "states": [
            {
                "state": state.state,
                "attributes": {
                    name: state.attributes[name]
                    for name in ATTRIBUTES
                    if name in state.attributes
                },
            }
            for state in states
            if state is not None
        ],
    }
