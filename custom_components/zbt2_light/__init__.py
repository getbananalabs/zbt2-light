"""The light of Home Assistant Connect ZBT-2."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

PLATFORMS = [Platform.LIGHT]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Set up the light.

    There is nothing to wait for. The light is unavailable until ZHA runs.
    """
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Unload the light."""
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)
