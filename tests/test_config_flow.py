"""Tests of the setup in the user interface."""

from typing import Any

from bellows.ezsp import xncp

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.zbt2_light.const import DOMAIN, ZBT2_DOMAIN

from .conftest import SERIAL_NUMBER, Adapter


async def start(hass: HomeAssistant) -> Any:
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )


async def submit(hass: HomeAssistant, flow: Any) -> Any:
    return await hass.config_entries.flow.async_configure(flow["flow_id"], {})


async def test_setup(hass: HomeAssistant, adapter: Adapter) -> None:
    adapter.start()
    flow = await start(hass)
    assert flow["type"] is FlowResultType.FORM
    assert flow["description_placeholders"] == {"serial_number": SERIAL_NUMBER}
    result = await submit(hass, flow)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"serial_number": SERIAL_NUMBER}
    assert (await start(hass))["reason"] == "single_instance_allowed"
    assert await hass.config_entries.async_unload(result["result"].entry_id)


async def test_zha_uses_another_adapter(hass: HomeAssistant, adapter: Adapter) -> None:
    hass.config_entries.async_update_entry(
        adapter.zha, data={"device": {"path": "/dev/ttyUSB0"}}
    )
    result = await start(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_adapter"


async def test_port_without_the_serial_number(
    hass: HomeAssistant, adapter: Adapter
) -> None:
    (hardware,) = hass.config_entries.async_entries(ZBT2_DOMAIN)
    hass.config_entries.async_update_entry(
        hardware, data={**hardware.data, "device": "/dev/ttyACM0"}
    )
    hass.config_entries.async_update_entry(
        adapter.zha, data={**adapter.zha.data, "device": {"path": "/dev/ttyACM0"}}
    )
    assert (await start(hass))["type"] is FlowResultType.FORM


async def test_errors_can_be_fixed(hass: HomeAssistant, adapter: Adapter) -> None:
    flow = await start(hass)
    result = await submit(hass, flow)
    assert result["errors"] == {"base": "zha_not_running"}

    old = dict(adapter.zha.data)
    data = {**old, "radio_type": "ziggurat"}
    hass.config_entries.async_update_entry(adapter.zha, data=data)
    adapter.start()
    result = await submit(hass, flow)
    assert result["errors"] == {"base": "unsupported_radio"}
    hass.config_entries.async_update_entry(adapter.zha, data=old)

    adapter.features = xncp.FirmwareFeatures.NONE
    adapter.start()
    result = await submit(hass, flow)
    assert result["errors"] == {"base": "unsupported_firmware"}

    del adapter.ezsp._xncp_features
    result = await submit(hass, flow)
    assert result["errors"] == {"base": "incompatible"}

    adapter.features = xncp.FirmwareFeatures.LED_CONTROL
    adapter.start()
    result = await submit(hass, flow)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert await hass.config_entries.async_unload(result["result"].entry_id)
