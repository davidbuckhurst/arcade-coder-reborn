import asyncio
import threading
import time

import pytest

from arcade_coder_reborn import (
    ArcadeCoder,
    AsyncArcadeCoder,
    BoardBusyError,
    Frame,
    NotConnectedError,
    SimulatedTransport,
)


@pytest.fixture
def sim():
    return SimulatedTransport()


@pytest.fixture
def board(sim):
    with ArcadeCoder(transport=sim, min_frame_interval=0.02) as board:
        yield board


def eventually(condition):
    deadline = time.monotonic() + 2
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.005)


def test_show(board, sim):
    frame = Frame()
    frame[3, 4] = "orange"
    board.show(frame)
    assert sim.module == "paint"
    assert sim.frame == frame


def test_repeated_presses_of_one_button(board, sim):
    frame = Frame("blue")
    board.show(frame)
    for _ in range(3):
        sim.press(2, 7)
        assert board.wait_for_press(1) == (2, 7)
        eventually(lambda: sim.frame == frame)  # the picture is restored


def test_quick_presses_are_each_reported_once(board, sim):
    board.show(Frame())
    for x in range(6):
        sim.press(x, 0)
    assert [board.wait_for_press(1) for _ in range(6)] == [(x, 0) for x in range(6)]
    assert board.wait_for_press(0.2) is None


def test_answering_a_press_wins_over_restoring(board, sim):
    board.show(Frame())
    sim.press(0, 0)
    board.wait_for_press(1)
    board.show(Frame("green"))
    time.sleep(0.2)
    assert sim.frame == Frame("green")


def test_waiting_without_showing_first(board, sim):
    assert board.wait_for_press(0.01) is None
    sim.press(1, 1)
    assert board.wait_for_press(1) == (1, 1)


def test_polling(board, sim):
    board.show(Frame())
    assert board.poll_presses() == []
    sim.press(1, 0)
    sim.press(2, 0)
    time.sleep(0.05)
    assert board.poll_presses() == [(1, 0), (2, 0)]
    sim.press(3, 0)
    time.sleep(0.05)
    assert board.wait_for_press(0) == (3, 0)


def test_discard(board, sim):
    board.show(Frame())
    sim.press(1, 1)
    time.sleep(0.05)
    board.discard_presses()
    assert board.wait_for_press(0.05) is None


def test_frames_are_paced(sim):
    with ArcadeCoder(transport=sim, min_frame_interval=0.1) as board:
        board.clear()
        start = time.monotonic()
        for _ in range(4):
            board.clear()
        assert time.monotonic() - start >= 0.38


def test_lost_connection_wakes_a_waiting_reader(board, sim):
    board.show(Frame())
    threading.Timer(0.05, sim.drop_connection).start()
    with pytest.raises(NotConnectedError):
        board.wait_for_press()
    for call in (board.clear, board.wait_for_press):
        with pytest.raises(NotConnectedError):
            call()


def test_reconnecting(board, sim):
    board.show(Frame())
    sim.drop_connection()
    eventually(lambda: not board.connected)
    board.connect()
    board.show(Frame("red"))
    assert sim.frame == Frame("red")


def test_use_when_not_connected(sim):
    board = ArcadeCoder(transport=sim)
    with pytest.raises(NotConnectedError):
        board.clear()
    board.close()


def test_modules_cannot_be_switched(board):
    board.start_module("testmode")
    with pytest.raises(BoardBusyError):
        board.clear()


def test_run_program(board, sim):
    board.run_program("dot", "Engine.T=0;")
    assert sim.programs == {"dot": "Engine.T=0;"}
    assert sim.module == "dot"


def test_async_interface(sim):
    async def scenario():
        async with AsyncArcadeCoder(transport=sim, min_frame_interval=0.02) as board:
            await board.show(Frame("red"))
            sim.press(4, 5)
            async for press in board.presses():
                return press

    assert asyncio.run(scenario()) == (4, 5)
