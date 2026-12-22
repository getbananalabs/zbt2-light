"""Constants of the ZBT-2 Light integration."""

from typing import Final

DOMAIN: Final = "zbt2_light"

ZHA_DOMAIN: Final = "zha"
ZBT2_DOMAIN: Final = "homeassistant_connect_zbt2"

CONF_SERIAL_NUMBER: Final = "serial_number"

CONF_EFFECT_SPEED: Final = "effect_speed"
CONF_NIGHT_MODE: Final = "night_mode"
CONF_NIGHT_START: Final = "night_start"
CONF_NIGHT_END: Final = "night_end"
CONF_NIGHT_BRIGHTNESS: Final = "night_brightness"
CONF_SHOW_JOINING: Final = "show_joining"

# How many times longer each step of an effect lasts.
SPEEDS: Final = {"normal": 1, "slower": 2, "slowest": 3}

DEFAULT_OPTIONS: Final = {
    CONF_EFFECT_SPEED: "normal",
    CONF_NIGHT_MODE: False,
    CONF_NIGHT_START: "22:00:00",
    CONF_NIGHT_END: "07:00:00",
    CONF_NIGHT_BRIGHTNESS: 10,
    CONF_SHOW_JOINING: True,
}
