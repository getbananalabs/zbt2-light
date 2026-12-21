"""Make the released test package work with Home Assistant 2026.12.

pytest-homeassistant-custom-component 0.13.375 was made for 2026.10. Remove this
module, and its line in pyproject.toml, once a newer version is released.
"""

# Home Assistant replaces httpx, so it has to be imported before other plugins.
from homeassistant.components import logger
from homeassistant.components.logger import helpers

if not hasattr(logger, "_clear_logger_overwrites"):
    logger._clear_logger_overwrites = helpers._clear_logger_overwrites  # type: ignore[attr-defined]
