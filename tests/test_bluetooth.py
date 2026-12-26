"""The Bluetooth transport, against a stand-in with bleak's real signatures."""

import asyncio
from types import SimpleNamespace
from unittest import mock

import bleak
import pytest

from arcade_coder_reborn import (
    ArcadeCoder,
    ArcadeCoderError,
    BluetoothError,
    BoardNotFoundError,
    protocol,
    scan,
)
from arcade_coder_reborn.cli import main

REPORT = bytes.fromhex("08021a120a100c0c6318050c4306b08adc0100")
DEVICE = SimpleNamespace(address="AA", name="Gamer-13B")


def advert(name=None, uuids=(), rssi=-50):
    return SimpleNamespace(local_name=name, service_uuids=list(uuids), rssi=rssi)


@pytest.fixture
def client(monkeypatch):
    cls = mock.create_autospec(bleak.BleakClient)
    monkeypatch.setattr(bleak, "BleakClient", cls)

    async def find(matches, timeout):
        assert matches(DEVICE, advert())
        assert matches(SimpleNamespace(name=None), advert(uuids=[protocol.SERVICE_UUID.upper()]))
        assert not matches(SimpleNamespace(name="Headphones"), advert())
        return DEVICE

    monkeypatch.setattr(bleak.BleakScanner, "find_device_by_filter", find)
    return cls


def test_frames_and_presses(client):
    with ArcadeCoder(min_frame_interval=0.01) as board:
        board.clear()
        writes = client.return_value.write_gatt_char.call_args_list
        assert [w.args[0] for w in writes] == [protocol.COMMAND_CHAR] * 2
        assert writes[0].args[1] == protocol.start_module("paint")
        assert protocol.extract_canvas(writes[1].args[1]) == bytes(432)
        assert all(w.kwargs == {"response": True} for w in writes)

        characteristic, notify = client.return_value.start_notify.call_args.args
        assert characteristic == protocol.CALLBACK_CHAR
        board._loop.call_soon_threadsafe(notify, None, bytearray(REPORT))
        assert board.wait_for_press(1) == (11, 11)
    client.return_value.disconnect.assert_awaited()


def test_write_failures_become_library_errors(client):
    client.return_value.write_gatt_char.side_effect = bleak.BleakError("nope")
    with ArcadeCoder() as board, pytest.raises(ArcadeCoderError, match="nope"):
        board.clear()


def test_no_board(monkeypatch):
    monkeypatch.setattr(
        bleak.BleakScanner, "find_device_by_filter", mock.AsyncMock(return_value=None)
    )
    with pytest.raises(BoardNotFoundError):
        ArcadeCoder().connect()


def test_scan(monkeypatch):
    found = {
        "AA": (DEVICE, advert(rssi=-70)),
        "BB": (SimpleNamespace(address="BB", name=None), advert("Gamer-TSW", rssi=-40)),
        "CC": (SimpleNamespace(address="CC", name="TV"), advert()),
    }
    monkeypatch.setattr(bleak.BleakScanner, "discover", mock.AsyncMock(return_value=found))
    assert [b.address for b in scan()] == ["BB", "AA"]
    assert [b.address for b in scan(all_devices=True)] == ["BB", "CC", "AA"]


def test_bluetooth_switched_off(monkeypatch, capsys):
    off = mock.AsyncMock(side_effect=bleak.BleakError("Bluetooth device is turned off"))
    monkeypatch.setattr(bleak.BleakScanner, "discover", off)
    monkeypatch.setattr(bleak.BleakScanner, "find_device_by_filter", off)
    with pytest.raises(BluetoothError, match="not ready"):
        ArcadeCoder().connect()
    for command in (["scan"], ["text", "HI"]):
        assert main(command) == 1
        assert "Bluetooth is not ready" in capsys.readouterr().err


def test_connection_timeout(client):
    client.return_value.connect.side_effect = asyncio.TimeoutError
    with pytest.raises(BluetoothError, match="timed out"):
        ArcadeCoder().connect()
