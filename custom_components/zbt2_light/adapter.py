"""Access to the light of the adapter.

This is the only module that touches the internals of ZHA and bellows. ZHA
holds the serial port, so the command has to go through its connection. bellows
has a command for the light since version 1.3.0, but ZHA has no public way to
reach it. Everything that could change is translated to an `AdapterError`.
"""

import asyncio
from collections.abc import Callable
import contextlib
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant

from .const import CONF_SERIAL_NUMBER, ZBT2_DOMAIN, ZHA_DOMAIN

if TYPE_CHECKING:
    from .effects import Color

_LOGGER = logging.getLogger(__name__)

# Seconds to wait for the adapter. bellows gives up after 10 seconds, but not
# when the connection closes while a command waits for its turn.
TIMEOUT = 15.0


class AdapterError(Exception):
    """The light cannot be controlled right now."""


class NotUsedError(AdapterError):
    """ZHA does not use the adapter."""


class UnsupportedRadioError(AdapterError):
    """ZHA talks to the adapter in a way that has no command for the light."""


class UnsupportedFirmwareError(AdapterError):
    """The firmware of the adapter cannot control the light."""


class IncompatibleError(AdapterError):
    """ZHA or bellows changed in a way this integration does not know."""


def find_zha_entry(hass: HomeAssistant, serial_number: str) -> ConfigEntry | None:
    """Return the entry of ZHA that uses the adapter."""
    ports = {
        hardware.data.get("device")
        for hardware in hass.config_entries.async_entries(ZBT2_DOMAIN)
        if hardware.data.get(CONF_SERIAL_NUMBER) == serial_number
    }
    for entry in hass.config_entries.async_entries(ZHA_DOMAIN, include_ignore=False):
        path = entry.data.get("device", {}).get("path")
        if path and (path in ports or serial_number in path):
            return entry
    return None


def find_serial_number(hass: HomeAssistant) -> str | None:
    """Return the serial number of the ZBT-2 that ZHA uses."""
    for hardware in hass.config_entries.async_entries(ZBT2_DOMAIN):
        serial_number = hardware.data.get(CONF_SERIAL_NUMBER)
        if serial_number and find_zha_entry(hass, serial_number):
            return str(serial_number)
    return None


def connection(hass: HomeAssistant, serial_number: str) -> Any:
    """Return the connection of ZHA to an adapter that can control its light."""
    entry = find_zha_entry(hass, serial_number)
    if entry is None:
        raise NotUsedError("ZHA does not use the adapter")
    if entry.state is not ConfigEntryState.LOADED:
        raise AdapterError("ZHA is not running")
    if entry.data.get("radio_type") != "ezsp":
        raise UnsupportedRadioError("ZHA does not use EZSP")

    try:
        # ZHA is running, so these modules are already loaded.
        from bellows.ezsp import xncp  # noqa: PLC0415

        from homeassistant.components.zha.helpers import (  # noqa: PLC0415
            get_zha_gateway,
        )

        ezsp = get_zha_gateway(hass).application_controller._ezsp
        if ezsp is None:
            raise AdapterError("ZHA is not connected to the adapter")
        supported = xncp.FirmwareFeatures.LED_CONTROL in ezsp._xncp_features
        ezsp.send_xncp_frame  # noqa: B018
        xncp.SetLedStateReq  # noqa: B018
    except ValueError as err:
        raise AdapterError("ZHA is not running") from err
    except (AttributeError, ImportError, TypeError) as err:
        raise IncompatibleError(f"Unknown version of ZHA or bellows: {err}") from err

    if not supported:
        raise UnsupportedFirmwareError("The firmware cannot control the light")
    return ezsp


async def show(ezsp: Any, color: Color) -> None:
    """Show a color on the adapter behind a connection."""
    from bellows.ezsp import xncp  # noqa: PLC0415

    red, green, blue = color
    try:
        async with asyncio.timeout(TIMEOUT):
            await ezsp.send_xncp_frame(
                xncp.SetLedStateReq(red=red, green=green, blue=blue)
            )
    except asyncio.CancelledError as err:
        # bellows cancels its commands when the connection closes. Only a
        # cancellation of the caller itself may go through.
        task = asyncio.current_task()
        if task is None or task.cancelling():
            raise
        raise AdapterError("The connection to the adapter closed") from err
    except Exception as err:
        raise AdapterError(f"The adapter did not accept a color: {err!r}") from err


def watch_joining(ezsp: Any, changed: Callable[[bool], None]) -> Callable[[], None]:
    """Call back when the adapter opens or closes the network for new devices.

    Return a function that stops watching. If bellows changed, nothing is
    watched: the light itself keeps working.
    """
    try:
        import bellows.types as t  # noqa: PLC0415

        opened = t.sl_Status.ZIGBEE_NETWORK_OPENED
        closed = t.sl_Status.ZIGBEE_NETWORK_CLOSED
        convert = t.sl_Status.from_ember_status

        def handle(frame_name: str, args: list[Any]) -> None:
            if frame_name != "stackStatusHandler" or not args:
                return
            status = convert(args[0])
            if status in (opened, closed):
                changed(status == opened)

        callback_id = ezsp.add_callback(handle)
        remove = ezsp.remove_callback
    except (AttributeError, ImportError, TypeError) as err:
        _LOGGER.debug("Cannot watch the network for new devices: %r", err)
        return lambda: None

    def stop() -> None:
        with contextlib.suppress(KeyError):
            remove(callback_id)

    return stop
