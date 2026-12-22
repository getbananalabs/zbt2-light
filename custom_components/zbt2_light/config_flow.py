"""Set up the light in the user interface."""

from typing import Any

import probatio as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector

from . import adapter
from .const import (
    CONF_EFFECT_SPEED,
    CONF_NIGHT_BRIGHTNESS,
    CONF_NIGHT_END,
    CONF_NIGHT_MODE,
    CONF_NIGHT_START,
    CONF_SERIAL_NUMBER,
    CONF_SHOW_JOINING,
    DEFAULT_OPTIONS,
    DOMAIN,
    SPEEDS,
)


class Zbt2LightConfigFlow(ConfigFlow, domain=DOMAIN):
    """Find the adapter that ZHA uses and ask for a confirmation."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> Zbt2LightOptionsFlow:
        """Return the settings of the light."""
        return Zbt2LightOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm the adapter."""
        serial_number = adapter.find_serial_number(self.hass)
        if serial_number is None:
            return self.async_abort(reason="no_adapter")
        await self.async_set_unique_id(serial_number)
        self._abort_if_unique_id_configured()

        errors = {}
        if user_input is not None:
            if (error := self._check(serial_number)) is None:
                return self.async_create_entry(
                    title="ZBT-2 Light", data={CONF_SERIAL_NUMBER: serial_number}
                )
            errors["base"] = error
        return self.async_show_form(
            step_id="user",
            errors=errors,
            description_placeholders={"serial_number": serial_number},
        )

    def _check(self, serial_number: str) -> str | None:
        """Return why the light cannot be controlled."""
        try:
            adapter.connection(self.hass, serial_number)
        except adapter.UnsupportedFirmwareError:
            return "unsupported_firmware"
        except adapter.UnsupportedRadioError:
            return "unsupported_radio"
        except adapter.IncompatibleError:
            return "incompatible"
        except adapter.AdapterError:
            return "zha_not_running"
        return None


NIGHT_SECTION = "night"


class Zbt2LightOptionsFlow(OptionsFlowWithReload):
    """Change the speed of the effects, the joining pulse and the night mode."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the settings."""
        errors: dict[str, str] = {}
        options = {**DEFAULT_OPTIONS, **self.config_entry.options}
        if user_input is not None:
            night = user_input.get(NIGHT_SECTION, {})
            values = {
                **{k: v for k, v in user_input.items() if k != NIGHT_SECTION},
                **night,
            }
            if values.get(CONF_NIGHT_MODE) and values.get(
                CONF_NIGHT_START
            ) == values.get(CONF_NIGHT_END):
                errors[NIGHT_SECTION] = "same_times"
            else:
                return self.async_create_entry(data=values)
            options = {**options, **values}
        night_schema = vol.Schema(
            {
                vol.Required(CONF_NIGHT_MODE): selector.BooleanSelector(),
                vol.Required(CONF_NIGHT_START): selector.TimeSelector(),
                vol.Required(CONF_NIGHT_END): selector.TimeSelector(),
                vol.Required(CONF_NIGHT_BRIGHTNESS): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1,
                        max=100,
                        step=1,
                        unit_of_measurement="%",
                        mode=selector.NumberSelectorMode.SLIDER,
                    )
                ),
            }
        )
        schema = vol.Schema(
            {
                vol.Required(CONF_EFFECT_SPEED): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=list(SPEEDS),
                        translation_key=CONF_EFFECT_SPEED,
                        mode=selector.SelectSelectorMode.LIST,
                    )
                ),
                vol.Required(CONF_SHOW_JOINING): selector.BooleanSelector(),
                vol.Required(NIGHT_SECTION): section(
                    night_schema, {"collapsed": not options[CONF_NIGHT_MODE]}
                ),
            }
        )
        suggested = {
            CONF_EFFECT_SPEED: options[CONF_EFFECT_SPEED],
            CONF_SHOW_JOINING: options[CONF_SHOW_JOINING],
            NIGHT_SECTION: {str(key): options[str(key)] for key in night_schema.schema},
        }
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(schema, suggested),
            errors=errors,
        )
