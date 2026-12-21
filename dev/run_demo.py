"""Run a real Home Assistant with the integration and a simulated adapter.

Usage: python dev/run_demo.py CONFIG_DIR

The configuration directory is created on first use. The colors that would go to
the adapter are printed. No Zigbee hardware is needed or touched.
"""

import json
from pathlib import Path
import sys
from types import SimpleNamespace
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
MARKER = ".zbt2-light-demo"
HTTP_PORT = 8131
SERIAL_NUMBER = "0123456789AB"
PORT = f"/dev/serial/by-id/usb-Nabu_Casa_ZBT-2_{SERIAL_NUMBER}-if00"

CONFIGURATION = f"""\
# No default_config: a demo has no business discovering devices on the network.
frontend:
config:
history:
logbook:
http:
  server_host: 127.0.0.1
  server_port: {HTTP_PORT}
logger:
  default: warning
  logs:
    custom_components.zbt2_light: debug
"""


def simulate_adapter() -> None:
    """Replace the hardware and the start of ZHA, but nothing of the integration."""
    from bellows.ezsp import EZSP, xncp  # noqa: PLC0415
    import bellows.types as t  # noqa: PLC0415

    from homeassistant.components import homeassistant_connect_zbt2, zha  # noqa: PLC0415
    from homeassistant.components.zha.helpers import get_zha_data  # noqa: PLC0415

    async def custom_frame(data: bytes) -> tuple[Any, bytes]:
        command = xncp.XncpCommand.from_bytes(data).payload
        print(f"adapter: {command.red:3} {command.green:3} {command.blue:3}")
        answer = xncp.XncpCommand.from_payload(xncp.SetLedStateRsp())
        return t.EmberStatus.SUCCESS, answer.serialize()

    async def setup_zha(hass: Any, entry: Any) -> None:
        ezsp: Any = EZSP({"path": PORT}, None)
        ezsp._xncp_features = xncp.FirmwareFeatures.LED_CONTROL
        ezsp.customFrame = custom_frame
        app = SimpleNamespace(_ezsp=ezsp)
        gateway: Any = SimpleNamespace(application_controller=app)
        proxy: Any = SimpleNamespace(gateway=gateway)
        get_zha_data(hass).gateway_proxy = proxy

    async def setup_hardware(hass: Any, entry: Any) -> None:
        return

    zha.async_setup_entry = setup_zha
    homeassistant_connect_zbt2.async_setup_entry = setup_hardware


def entry(domain: str, title: str, version: tuple[int, int], data: Any) -> Any:
    """Return a stored config entry."""
    return {
        "created_at": "2026-12-01T00:00:00+00:00",
        "data": data,
        "disabled_by": None,
        "discovery_keys": {},
        "domain": domain,
        "entry_id": f"demo_{domain}",
        "minor_version": version[1],
        "modified_at": "2026-12-01T00:00:00+00:00",
        "options": {},
        "pref_disable_new_entities": False,
        "pref_disable_polling": False,
        "source": "user",
        "subentries": [],
        "title": title,
        "unique_id": f"demo_{domain}",
        "version": version[0],
    }


def write_entries(config: Path) -> None:
    """Store ZHA and the adapter as already configured."""
    from homeassistant.components.homeassistant_connect_zbt2.config_flow import (  # noqa: PLC0415
        HomeAssistantConnectZBT2ConfigFlow as Hardware,
    )
    from homeassistant.components.zha.config_flow import (  # noqa: PLC0415
        ZhaConfigFlowHandler as Zha,
    )

    entries = [
        entry(
            "homeassistant_connect_zbt2",
            "Home Assistant Connect ZBT-2",
            (Hardware.VERSION, Hardware.MINOR_VERSION),
            {"device": PORT, "serial_number": SERIAL_NUMBER},
        ),
        entry(
            "zha",
            "ZBT-2",
            (Zha.VERSION, Zha.MINOR_VERSION),
            {"device": {"path": PORT}, "radio_type": "ezsp"},
        ),
    ]
    storage = config / ".storage"
    storage.mkdir(exist_ok=True)
    (storage / "core.config_entries").write_text(
        json.dumps(
            {
                "version": 1,
                "minor_version": 5,
                "key": "core.config_entries",
                "data": {"entries": entries},
            }
        ),
        encoding="utf-8",
    )


def main() -> int:
    """Prepare the configuration and start Home Assistant."""
    config = Path(sys.argv[1]).resolve()
    if config.exists() and any(config.iterdir()) and not (config / MARKER).exists():
        print(f"{config} is not empty and was not created by this demo")
        return 1
    (config / "custom_components").mkdir(parents=True, exist_ok=True)
    link = config / "custom_components" / "zbt2_light"
    if not link.exists():
        link.symlink_to(ROOT / "custom_components" / "zbt2_light")

    from homeassistant.__main__ import main as run_home_assistant  # noqa: PLC0415

    if not (config / MARKER).exists():
        (config / "configuration.yaml").write_text(CONFIGURATION, encoding="utf-8")
        write_entries(config)
        (config / MARKER).touch()
    simulate_adapter()
    sys.argv = ["hass", "--config", str(config)]
    return run_home_assistant()


if __name__ == "__main__":
    sys.exit(main())
