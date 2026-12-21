"""Set up the light in the user interface."""

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from . import adapter
from .const import CONF_SERIAL_NUMBER, DOMAIN


class Zbt2LightConfigFlow(ConfigFlow, domain=DOMAIN):
    """Find the adapter that ZHA uses and ask for a confirmation."""

    VERSION = 1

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
