import threading
import time

from arcade_coder_reborn import ArcadeCoder, Frame, SimulatedTransport, run_game
from arcade_coder_reborn.speed import speed_test


class Marker:
    def __init__(self):
        self.x = self.steps = 0

    def tap(self, x, y):
        self.x = x

    def step(self):
        self.steps += 1
        return "done" if self.steps == 3 else None

    def draw(self):
        frame = Frame()
        frame[self.x, 0] = "white"
        return frame


def test_taps_are_drawn_before_the_next_tick():
    seen = {}

    def on_frame(frame):
        for x in range(12):
            if frame[x, 0] == (255, 255, 255):
                seen.setdefault(x, time.monotonic())

    sim = SimulatedTransport(on_frame)
    with ArcadeCoder(transport=sim, min_frame_interval=0.02) as board:
        tapped = []
        threading.Timer(0.1, lambda: (tapped.append(time.monotonic()), sim.press(7, 9))).start()
        start = time.monotonic()
        assert run_game(board, Marker(), tick=0.3) == "done"
        assert 0.88 < time.monotonic() - start < 1.1
    assert seen[7] - tapped[0] < 0.1


def test_speed_test(capsys, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda prompt: "")
    sim = SimulatedTransport()
    with ArcadeCoder(transport=sim) as board:
        speed_test(board, seconds=0.1, tap_seconds=0.1)
        assert board.min_frame_interval == 0.1
    assert "0 of 20 taps seen; the board sent 0 reports, 0 unreadable" in capsys.readouterr().out


def test_speed_test_counts_taps(capsys, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda prompt: "")
    sim = SimulatedTransport()
    presses = iter([(x, y) for y in (4, 7) for x in range(12)] * 9)
    sim.on_frame = lambda frame: sim.press(*next(presses))
    with ArcadeCoder(transport=sim, min_frame_interval=0.01) as board:
        speed_test(board, taps_only=True, tap_seconds=10)
    output = capsys.readouterr().out
    assert output.count("20 of 20 taps seen") == 2
    assert "Sending frames" not in output
