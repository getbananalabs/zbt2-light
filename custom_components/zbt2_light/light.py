"""The light entity."""

import asyncio
from collections.abc import Mapping
from datetime import datetime, time, timedelta
import logging
from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_EFFECT,
    ATTR_RGB_COLOR,
    EFFECT_OFF,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.config_entries import (
    SIGNAL_CONFIG_ENTRY_CHANGED,
    ConfigEntry,
    ConfigEntryChange,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.restore_state import RestoredExtraData, RestoreEntity
from homeassistant.util import dt as dt_util

from . import adapter, effects
from .const import (
    CONF_EFFECT_SPEED,
    CONF_NIGHT_BRIGHTNESS,
    CONF_NIGHT_END,
    CONF_NIGHT_MODE,
    CONF_NIGHT_START,
    CONF_SERIAL_NUMBER,
    DEFAULT_OPTIONS,
    DOMAIN,
    SPEEDS,
    ZHA_DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 0

# Seconds before another attempt when the adapter did not accept a color.
RETRY = 30.0

ISSUES: dict[type[adapter.AdapterError], str] = {
    adapter.IncompatibleError: "incompatible",
    adapter.NotUsedError: "adapter_not_used",
    adapter.UnsupportedFirmwareError: "unsupported_firmware",
    adapter.UnsupportedRadioError: "unsupported_radio",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the light."""
    async_add_entities([Zbt2Light(entry)])


class Zbt2Light(LightEntity, RestoreEntity):
    """The light at the tip of the adapter.

    The adapter cannot be asked what it shows. The entity remembers it and sends
    it again whenever ZHA starts, because that resets the adapter.
    """

    _attr_assumed_state = True
    _attr_available = False
    _attr_color_mode = ColorMode.RGB
    _attr_effect_list = list(effects.EFFECTS)  # noqa: RUF012
    _attr_has_entity_name = True
    _attr_name = None
    _attr_should_poll = False
    _attr_supported_color_modes = {ColorMode.RGB}  # noqa: RUF012
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_translation_key = "light"

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the light."""
        self._entry = entry
        self._serial_number: str = entry.data[CONF_SERIAL_NUMBER]
        self._attr_unique_id = self._serial_number
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._serial_number)},
            manufacturer="Nabu Casa",
            model="Home Assistant Connect ZBT-2",
            name="ZBT-2 Light",
            serial_number=self._serial_number,
        )
        # Until somebody uses the light, its state is unknown and the adapter
        # shows whatever its firmware wants.
        self._attr_is_on = None
        self._attr_brightness = 255
        self._attr_rgb_color = (255, 255, 255)
        self._attr_effect = EFFECT_OFF

        # The connection and the color it was last told to show. ZHA opens a new
        # connection on every start, so a color from an earlier one is not valid.
        self._shown: tuple[Any, effects.Color] | None = None
        self._frame = 0
        self._changed = asyncio.Event()
        self._stopping = False
        self._task: asyncio.Task[None] | None = None

        options = {**DEFAULT_OPTIONS, **entry.options}
        self._step = effects.FRAME * SPEEDS.get(options[CONF_EFFECT_SPEED], 1)
        self._night: tuple[time, time, int] | None = None
        self._was_night = False
        if options[CONF_NIGHT_MODE]:
            self._night = (
                dt_util.parse_time(options[CONF_NIGHT_START]) or time(22),
                dt_util.parse_time(options[CONF_NIGHT_END]) or time(7),
                round(options[CONF_NIGHT_BRIGHTNESS] / 100 * 255),
            )

    @property
    def extra_restore_state_data(self) -> RestoredExtraData:
        """Remember the color even while the light is off."""
        return RestoredExtraData(
            {
                ATTR_BRIGHTNESS: self._attr_brightness,
                ATTR_EFFECT: self._attr_effect,
                ATTR_RGB_COLOR: self._attr_rgb_color,
                "is_on": self._attr_is_on,
            }
        )

    async def async_added_to_hass(self) -> None:
        """Restore the light and start sending.

        Home Assistant removes and adds the same object when the entity is
        renamed, so this can run more than once.
        """
        self._stopping = False
        self._shown = None
        if (extra := await self.async_get_last_extra_data()) is not None:
            self._restore(extra.as_dict())
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, SIGNAL_CONFIG_ENTRY_CHANGED, self._entry_changed
            )
        )
        if self._night is not None:
            # Checking every minute also covers daylight saving time, when the
            # start or the end of the night can be skipped.
            self._was_night = self._is_night()
            self.async_on_remove(
                async_track_time_interval(
                    self.hass, self._night_changed, timedelta(minutes=1)
                )
            )
        self._task = self._entry.async_create_background_task(
            self.hass, self._run(), "ZBT-2 Light"
        )

    async def async_will_remove_from_hass(self) -> None:
        """Stop sending, but let the last command finish."""
        self._stopping = True
        self._changed.set()
        if self._task is not None:
            await asyncio.wait([self._task])
        for issue in ISSUES.values():
            ir.async_delete_issue(self.hass, DOMAIN, issue)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Say whether the night mode dims the light now."""
        if self._night is None:
            return None
        dimmed = (
            bool(self._attr_is_on)
            and self._is_night()
            and (self._attr_brightness or 0) > self._night[2]
        )
        return {"night_mode": dimmed}

    def _is_night(self, now: datetime | None = None) -> bool:
        """Return whether the night mode applies at a time."""
        if self._night is None:
            return False
        start, end, _ = self._night
        current = (now or dt_util.now()).time()
        if start <= end:
            return start <= current < end
        return current >= start or current < end

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on the light or change it."""
        effect = kwargs.get(ATTR_EFFECT, self._attr_effect)
        if effect not in effects.EFFECTS:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_effect",
                translation_placeholders={
                    "effect": str(effect),
                    "effects": ", ".join(effects.EFFECTS),
                },
            )
        self._attr_effect = effect
        self._attr_brightness = kwargs.get(ATTR_BRIGHTNESS, self._attr_brightness)
        self._attr_rgb_color = kwargs.get(ATTR_RGB_COLOR, self._attr_rgb_color)
        self._attr_is_on = True
        self._restart()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off the light."""
        self._attr_is_on = False
        self._restart()

    @callback
    def _restore(self, data: Mapping[str, Any]) -> None:
        """Restore what the light showed before a restart."""
        self._attr_is_on = data.get("is_on")
        self._attr_brightness = data.get(ATTR_BRIGHTNESS) or self._attr_brightness
        if color := data.get(ATTR_RGB_COLOR):
            self._attr_rgb_color = tuple(color)
        if data.get(ATTR_EFFECT) in effects.EFFECTS:
            self._attr_effect = data[ATTR_EFFECT]

    @callback
    def _restart(self) -> None:
        """Show the new state from the first frame of its effect.

        The color is sent even if the adapter should already show it. The
        adapter cannot be asked, so this is the way to correct it.
        """
        self._frame = 0
        self._shown = None
        self._changed.set()
        self.async_write_ha_state()

    @callback
    def _night_changed(self, now: datetime) -> None:
        """Dim or brighten the light when the night starts or ends."""
        if (night := self._is_night()) == self._was_night:
            return
        self._was_night = night
        self._changed.set()
        self.async_write_ha_state()

    @callback
    def _entry_changed(self, change: ConfigEntryChange, entry: ConfigEntry) -> None:
        """Follow the starts and stops of ZHA."""
        if entry.domain == ZHA_DOMAIN:
            self._changed.set()

    async def _run(self) -> None:
        """Send colors to the adapter for as long as the entity exists.

        This is the only place that sends, so commands never overlap. A change
        during a command waits until the command ends.
        """
        while not self._stopping:
            self._changed.clear()
            try:
                delay = await self._send_next()
            except adapter.AdapterError as err:
                self._set_error(err)
                delay = RETRY
            except Exception as err:
                # The light must not stay dark forever because of one mistake.
                _LOGGER.exception("Unexpected error")
                self._set_error(adapter.AdapterError(repr(err)))
                delay = RETRY
            else:
                self._set_error(None)
            # Changes that come in quick succession wait here.
            await asyncio.sleep(effects.FRAME)
            if delay is None or delay > effects.FRAME:
                await self._wait(None if delay is None else delay - effects.FRAME)

    async def _send_next(self) -> float | None:
        """Send the next color and return for how long to show it."""
        ezsp = adapter.connection(self.hass, self._serial_number)
        if self._attr_is_on is None:
            return None
        frames = self._frames()
        color = frames[self._frame % len(frames)]
        self._frame += 1
        shown = (ezsp, color)
        if self._shown != shown:
            self._shown = shown
            try:
                await adapter.show(ezsp, color)
            except BaseException:
                self._shown = None
                raise
        return self._step if len(frames) > 1 else None

    def _frames(self) -> tuple[effects.Color, ...]:
        """Return the colors of the current state."""
        color, brightness = self._attr_rgb_color, self._attr_brightness
        if not self._attr_is_on or color is None or brightness is None:
            return ((0, 0, 0),)
        if self._night is not None and self._is_night():
            brightness = min(brightness, self._night[2])
        return effects.frames(color, brightness, self._attr_effect or EFFECT_OFF)

    async def _wait(self, delay: float | None) -> None:
        """Wait for a change, at most for the delay."""
        try:
            async with asyncio.timeout(delay):
                await self._changed.wait()
        except TimeoutError:
            pass

    @callback
    def _set_error(self, error: adapter.AdapterError | None) -> None:
        """Update the availability and the repair issues."""
        for kind, issue in ISSUES.items():
            if isinstance(error, kind):
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    issue,
                    is_fixable=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key=issue,
                )
            else:
                ir.async_delete_issue(self.hass, DOMAIN, issue)

        available = error is None
        if available == self._attr_available:
            return
        self._attr_available = available
        if error is None:
            _LOGGER.info("The light is available")
        else:
            _LOGGER.info("The light is unavailable: %s", error)
        self.async_write_ha_state()
