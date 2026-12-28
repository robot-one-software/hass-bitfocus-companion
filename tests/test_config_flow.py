"""Config and options flows."""

from __future__ import annotations

from ipaddress import ip_address

import pytest
import pytest_socket
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bitfocus_companion.const import CONF_BUTTONS, CONF_HTTP_HOST, CONF_HTTP_PORT, DOMAIN

from .conftest import FakeCompanion, FakeCompanionHttp


def _zeroconf_info(port: int) -> ZeroconfServiceInfo:
    return ZeroconfServiceInfo(
        ip_address=ip_address("127.0.0.1"),
        ip_addresses=[ip_address("127.0.0.1")],
        hostname="studio-mac.local.",
        name="Companion (Studio-Mac)._companion-satellite-tcp._tcp.local.",
        port=port,
        properties={"id": "machine-123", "version": "5.1.1", "protocolVersion": "1.14.0"},
        type="_companion-satellite-tcp._tcp.local.",
    )


async def test_user_flow_creates_entry(hass: HomeAssistant, fake_companion: FakeCompanion) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "127.0.0.1", CONF_PORT: fake_companion.port}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Companion (127.0.0.1)"
    assert result["data"][CONF_HOST] == "127.0.0.1"
    assert result["data"][CONF_PORT] == fake_companion.port
    assert result["data"]["companion_version"] == "5.1.1"
    assert result["result"].unique_id == f"127.0.0.1:{fake_companion.port}"


async def test_user_flow_cannot_connect(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: "127.0.0.1", CONF_PORT: 1})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_zeroconf_flow(hass: HomeAssistant, fake_companion: FakeCompanion) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_ZEROCONF}, data=_zeroconf_info(fake_companion.port)
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "discovery_confirm"
    assert result["description_placeholders"]["name"] == "Companion (Studio-Mac)"

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Companion (Studio-Mac)"
    assert result["result"].unique_id == "machine-123"
    assert result["data"]["machine_id"] == "machine-123"

    # Discovering the same server again is a no-op.
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_ZEROCONF}, data=_zeroconf_info(fake_companion.port)
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_flow_add_and_remove(hass: HomeAssistant, fake_companion: FakeCompanion) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "127.0.0.1", CONF_PORT: fake_companion.port},
        title="Companion (test)",
        unique_id="test-machine",
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == [
        "add_buttons",
        "scan_page",
        "add_button",
        "add_variables",
        "add_variables_by_name",
        "entity_settings",
        "http_settings",
    ]

    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "add_button"})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"page": 1, "row": 0, "column": 2, "name": "Camera 1"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_BUTTONS] == [{"page": 1, "row": 0, "column": 2, "name": "Camera 1"}]
    assert hass.states.get("button.companion_test_camera_1") is not None

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "add_button"})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"page": 1, "row": 0, "column": 2})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "already_added"}

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "remove_button"})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(result["flow_id"], {CONF_BUTTONS: ["1/0/2"]})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_BUTTONS] == []
    assert hass.states.get("button.companion_test_camera_1") is None


async def test_options_flow_scan_page(hass: HomeAssistant, fake_companion: FakeCompanion) -> None:
    fake_companion.texts["1/0/2"] = "CAM 1\nwide"
    fake_companion.texts["1/2/7"] = "REC"
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "127.0.0.1", CONF_PORT: fake_companion.port},
        options={CONF_BUTTONS: [{"page": 1, "row": 2, "column": 7, "name": "Record"}]},
        title="Companion (test)",
        unique_id="test-machine",
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "scan_page"})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "scan_page"

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("custom_components.bitfocus_companion.satellite.SCAN_SETTLE_SECONDS", 0.1)
        result = await hass.config_entries.options.async_configure(result["flow_id"], {"page": 1})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "pick_buttons"
    assert result["description_placeholders"] == {"count": "2"}
    labels = [option["label"] for option in result["data_schema"].schema[CONF_BUTTONS].config["options"]]
    assert labels == ["1/0/2  CAM 1", "1/2/7  REC (already added)"]

    result = await hass.config_entries.options.async_configure(result["flow_id"], {CONF_BUTTONS: ["1/0/2", "1/2/7"]})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_BUTTONS] == [
        {"page": 1, "row": 2, "column": 7, "name": "Record"},
        {"page": 1, "row": 0, "column": 2, "name": "CAM 1"},
    ]
    assert hass.states.get("button.companion_test_cam_1") is not None


async def test_options_flow_scan_empty_page(hass: HomeAssistant, fake_companion: FakeCompanion) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN, data={CONF_HOST: "127.0.0.1", CONF_PORT: fake_companion.port}, title="C", unique_id="m"
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "scan_page"})
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("custom_components.bitfocus_companion.satellite.SCAN_SETTLE_SECONDS", 0.05)
        result = await hass.config_entries.options.async_configure(result["flow_id"], {"page": 7})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "scan_page"
    assert result["errors"] == {"base": "nothing_found"}


async def test_reconfigure_changes_address(
    hass: HomeAssistant, fake_companion: FakeCompanion, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Companion's address changed: the same entry, device and entities follow it to the new one."""
    monkeypatch.setattr("custom_components.bitfocus_companion.CONNECT_TIMEOUT", 0.5)
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "127.0.0.1", CONF_PORT: fake_companion.port, "companion_version": "4.0.0"},
        options={CONF_BUTTONS: [{"page": 1, "row": 0, "column": 0, "name": "Go"}]},
        title="Companion (test)",
        unique_id="127.0.0.1:1",
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    before = {item.unique_id: (item.entity_id, item.device_id) for item in registry.entities.values()}
    assert before

    # Nothing answers at the address stored now (as after the computer's IP changed).
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_PORT: 1})
    await hass.async_block_till_done()
    assert entry.state is not config_entries.ConfigEntryState.LOADED

    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    assert result["description_placeholders"]["host"] == "127.0.0.1"
    # No separate HTTP host is stored, so the form does not ask for one.
    assert CONF_HTTP_HOST not in {str(key) for key in result["data_schema"].schema}

    # A wrong address is refused and nothing is saved.
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: "127.0.0.1", CONF_PORT: 2})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
    assert entry.data[CONF_PORT] == 1

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: " 127.0.0.1 ", CONF_PORT: fake_companion.port}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_HOST] == "127.0.0.1"
    assert entry.data[CONF_PORT] == fake_companion.port
    assert entry.data["companion_version"] == "5.1.1"
    assert entry.options[CONF_BUTTONS] == [{"page": 1, "row": 0, "column": 0, "name": "Go"}]
    # The device is registered under the unique id, so it must not move.
    assert entry.unique_id == "127.0.0.1:1"
    assert entry.state is config_entries.ConfigEntryState.LOADED
    assert entry.runtime_data.available
    after = {item.unique_id: (item.entity_id, item.device_id) for item in registry.entities.values()}
    assert after == before


async def test_reconfigure_reloads_once(hass: HomeAssistant, fake_companion: FakeCompanion) -> None:
    """A loaded entry reconnects exactly once, whether or not anything changed."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "127.0.0.1", CONF_PORT: fake_companion.port, "companion_version": "4.0.0"},
        title="Companion (test)",
        unique_id="test-machine",
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # First pass saves something (the version read from Companion); the second saves nothing.
    for _ in range(2):
        connections = fake_companion.connections
        result = await entry.start_reconfigure_flow(hass)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: "127.0.0.1", CONF_PORT: fake_companion.port}
        )
        await hass.async_block_till_done()
        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == "reconfigure_successful"
        assert entry.data["companion_version"] == "5.1.1"
        assert entry.state is config_entries.ConfigEntryState.LOADED
        # One connection to test the address, one for the reload.
        assert fake_companion.connections == connections + 2
        assert not entry.runtime_data.suppress_reload


async def test_reconfigure_refuses_another_servers_address(hass: HomeAssistant, fake_companion: FakeCompanion) -> None:
    other = MockConfigEntry(
        domain=DOMAIN, data={CONF_HOST: "127.0.0.1", CONF_PORT: fake_companion.port}, unique_id="other-machine"
    )
    other.add_to_hass(hass)
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_HOST: "127.0.0.1", CONF_PORT: 1}, unique_id="test-machine")
    entry.add_to_hass(hass)

    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "127.0.0.1", CONF_PORT: fake_companion.port}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert entry.data[CONF_PORT] == 1


async def test_reconfigure_with_separate_http_host(
    hass: HomeAssistant, fake_companion: FakeCompanion, fake_http: FakeCompanionHttp
) -> None:
    """A stored HTTP host would keep pointing at the old machine, so the form offers it too."""
    # The harness allows 127.0.0.1 only; this test also talks to the IPv6 loopback.
    pytest_socket.socket_allow_hosts(["127.0.0.1", "::1"], allow_unix_socket=True)
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "127.0.0.1", CONF_PORT: 1},
        options={CONF_HTTP_HOST: "::1", CONF_HTTP_PORT: 1},
        title="Companion (test)",
        unique_id="test-machine",
    )
    entry.add_to_hass(hass)

    result = await entry.start_reconfigure_flow(hass)
    assert CONF_HTTP_HOST in {str(key) for key in result["data_schema"].schema}

    # The satellite port answers, the HTTP host given does not.
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "127.0.0.1", CONF_PORT: fake_companion.port, CONF_HTTP_HOST: "::1"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "http_unreachable"}
    assert result["description_placeholders"]["url"] == "http://[::1]:1"
    assert entry.data[CONF_PORT] == 1

    # Emptied, the HTTP API follows the new address and the override goes.
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "127.0.0.1", CONF_PORT: fake_companion.port, CONF_HTTP_HOST: ""}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_PORT] == fake_companion.port
    assert CONF_HTTP_HOST not in entry.options
    assert entry.options[CONF_HTTP_PORT] == 1

    # Kept when it answers.
    hass.config_entries.async_update_entry(entry, options={CONF_HTTP_HOST: "::1", CONF_HTTP_PORT: fake_http.port})
    await hass.async_block_till_done()
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "127.0.0.1", CONF_PORT: fake_companion.port, CONF_HTTP_HOST: "::1"}
    )
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"
    assert entry.options[CONF_HTTP_HOST] == "::1"

