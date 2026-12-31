"""Fixtures."""

import asyncio
from collections.abc import Awaitable, Callable
from types import SimpleNamespace
from typing import Any

from bellows.ezsp import EZSP, xncp
import bellows.types as t
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.components.zha.const import DOMAIN as ZHA_DOMAIN
from homeassistant.components.zha.helpers import get_zha_data
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.zbt2_light import adapter as adapter_module, effects, light
from custom_components.zbt2_light.const import DOMAIN, ZBT2_DOMAIN

SERIAL_NUMBER = "0123456789AB"
PORT = f"/dev/serial/by-id/usb-Nabu_Casa_ZBT-2_{SERIAL_NUMBER}-if00"
ENTITY = "light.zbt_2_light"
FRAME = 0.02


@pytest.fixture(autouse=True, scope="session")
def mock_bluetooth_adapters() -> None:
    """Replace the fixture of the test package.

    It patches functions of habluetooth that newer versions of Home Assistant no
    longer have. This integration does not use Bluetooth.
    """


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations: None) -> None:
    """Load the integration from this repository."""


@pytest.fixture(autouse=True)
def _fast(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make the effects faster."""
    monkeypatch.setattr(effects, "FRAME", FRAME)
    monkeypatch.setattr(light, "RETRY", 5 * FRAME)
    monkeypatch.setattr(adapter_module, "TIMEOUT", 10 * FRAME)


class Adapter:
    """ZBT-2 with ZHA. The commands are from bellows, the answers are simulated."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.sent: list[tuple[int, int, int]] = []
        self.running = 0
        self.overlapped = False
        self.features = xncp.FirmwareFeatures.LED_CONTROL
        self.error: BaseException | None = None
        self.answer_after = 0.0
        self.ezsp: Any = None
        MockConfigEntry(
            domain=ZBT2_DOMAIN,
            data={"device": PORT, "serial_number": SERIAL_NUMBER},
        ).add_to_hass(hass)
        self.zha = MockConfigEntry(
            domain=ZHA_DOMAIN, data={"device": {"path": PORT}, "radio_type": "ezsp"}
        )
        self.zha.add_to_hass(hass)

    def start(self) -> None:
        """Start ZHA, which opens a new connection."""
        self.ezsp = EZSP({"path": PORT}, None)
        self.ezsp._xncp_features = self.features
        self.ezsp.customFrame = self._custom_frame
        app = SimpleNamespace(_ezsp=self.ezsp)
        gateway = SimpleNamespace(application_controller=app)
        get_zha_data(self.hass).gateway_proxy = SimpleNamespace(gateway=gateway)  # type: ignore[assignment]
        self.zha.mock_state(self.hass, ConfigEntryState.LOADED)

    def stop(self) -> None:
        """Stop ZHA."""
        self.zha.mock_state(self.hass, ConfigEntryState.NOT_LOADED)
        get_zha_data(self.hass).gateway_proxy = None

    async def _custom_frame(self, data: bytes) -> tuple[Any, bytes]:
        self.overlapped |= self.running > 0
        self.running += 1
        try:
            await asyncio.sleep(self.answer_after)
        finally:
            self.running -= 1
        if self.error:
            raise self.error
        command = xncp.XncpCommand.from_bytes(data).payload
        assert isinstance(command, xncp.SetLedStateReq)
        self.sent.append((command.red, command.green, command.blue))
        answer = xncp.XncpCommand.from_payload(xncp.SetLedStateRsp())
        return t.EmberStatus.SUCCESS, answer.serialize()


@pytest.fixture
async def adapter(hass: HomeAssistant) -> Adapter:
    assert await async_setup_component(hass, "homeassistant", {})
    hass.config.components.update({"zha", ZBT2_DOMAIN})
    return Adapter(hass)


@pytest.fixture
def entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="ZBT-2 Light",
        unique_id=SERIAL_NUMBER,
        data={"serial_number": SERIAL_NUMBER},
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
def setup(
    hass: HomeAssistant, adapter: Adapter, entry: MockConfigEntry
) -> Callable[[], Awaitable[None]]:
    async def run() -> None:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    return run


async def until(condition: Callable[[], Any], limit: float = 3) -> None:
    """Wait for something that happens in the background."""
    async with asyncio.timeout(limit):
        while not condition():  # noqa: ASYNC110
            await asyncio.sleep(FRAME / 4)
