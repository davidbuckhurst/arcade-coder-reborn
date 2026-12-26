import random
import sys
from pathlib import Path

import pytest

from arcade_coder_reborn import ArcadeCoder, SimulatedTransport
from arcade_coder_reborn.frame import parse_color

sys.path.insert(0, str(Path(__file__).parents[1] / "examples"))
import crosswind  # noqa: E402
import doodle  # noqa: E402
import dusk_duel  # noqa: E402
import moth_lantern  # noqa: E402
import tideline  # noqa: E402


def rally(seed, skilled):
    random.seed(seed)
    game = crosswind.Rally()
    for _ in range(3000):
        # A skilled player reaches the ball just before it lands.
        ready = skilled and game.dy > 0 and game.y >= 9
        winner = game.step([(round(game.x + game.dx), 11)] if ready else [])
        game.draw()
        if winner:
            return winner
    return None


def test_crosswind_is_fair():
    good = [rally(seed, True) for seed in range(100)]
    idle = [rally(seed, False) for seed in range(100)]
    assert None not in good + idle, "every rally should end"
    assert good.count("you") > 60, "a good player should beat the computer"
    assert idle.count("rival") > 60, "doing nothing should lose"


def test_crosswind_second_player():
    game = crosswind.Rally(two_players=True)
    game.step([(2, 1), (9, 10)])
    assert (game.rival, game.you) == (2, 9)
    game.step([(0, 0), (11, 11)])
    assert (game.rival, game.you) == (1, 10)


def aim(night):
    """Tap under the lowest moth, leading it, unless a firefly is in the way."""
    if night.age % 3 or not night.flyers:
        return []
    moths = [f for f in night.flyers if f.kind != "firefly"]
    if not moths:
        return []
    target = max(moths, key=lambda f: f.y)
    return [(target.x, 5)]


def survive(seed, player):
    random.seed(seed)
    light = moth_lantern.MAX_LIGHT
    for number in range(len(moth_lantern.NIGHTS)):
        night = moth_lantern.Night(number, light)
        while not night.over:
            night.draw()
            night.step(player(night))
            assert night.age < 2000
        light = night.light
        if light <= 0:
            return number
    return len(moth_lantern.NIGHTS)


def test_moth_lantern_can_be_won_and_lost():
    good = [survive(seed, aim) for seed in range(40)]
    assert good.count(len(moth_lantern.NIGHTS)) >= 10, good
    assert all(survive(seed, lambda night: []) == 0 for seed in range(10))


def test_tideline_paddles_and_points():
    game = tideline.Rally()
    game.step([(0, 0), (9, 11)])
    assert game.paddles == {"top": 1, "bottom": 9}
    game.countdown = 0
    ball = game.balls[0]
    ball.x, ball.dx, ball.y, ball.dy = 9.0, 0, 10, 1
    assert game.step([]) is None and ball.dy == -1  # returned
    ball.x, ball.dx, ball.y = 9.0, 0, 1
    assert game.step([]) == "bottom"  # the top player missed


def test_tideline_second_ball():
    game = tideline.Rally()
    game.countdown = 0
    for _ in range(200):
        presses = [
            (round(min(max(ball.x + ball.dx, 0), 11)), 0 if ball.dy < 0 else 11)
            for ball in game.balls
            if ball.y + ball.dy in (0, 11)
        ]
        game.step(presses)
    assert len(game.balls) == 2


@pytest.mark.parametrize("tide", range(-3, 4))
def test_tideline_shore(tide):
    frame = tideline.Rally(tide).draw()
    water = parse_color(tideline.WATER["bottom"])
    assert sum(frame[0, y] == water for y in range(1, 11)) == 5 + tide


def test_dusk_duel_launching():
    duel = dusk_duel.Duel()
    duel.step([(4, 0), (8, 4), (1, 1), (2, 2)])  # only three can be afforded
    assert [moth.fast for moth in duel.moths] == [True, False, True]
    assert duel.energy == 0


def test_dusk_duel_endings():
    duel = dusk_duel.Duel()
    while not duel.winner:
        duel.step([(5, 1)])
    assert duel.winner == "moths"
    duel = dusk_duel.Duel()
    while not duel.winner:
        duel.step([])
    assert duel.winner == "lantern"


def test_dusk_duel_spark_hits_moth():
    duel = dusk_duel.Duel()
    duel.step([(5, 0)])
    duel.step([(5, 11)])
    for _ in range(8):
        duel.step([])
    assert duel.moths == [] and duel.light == dusk_duel.MAX_LIGHT


def test_doodle():
    pad = doodle.Doodle()
    pad.press(3, 11)
    pad.press(5, 5)
    assert pad.draw()[5, 5] == (0, 255, 0)
    pad.press(5, 5)
    assert pad.draw()[5, 5] == (0, 0, 0)
    pad.press(1, 1)
    pad.press(11, 11)
    assert pad.picture == {}


@pytest.mark.parametrize("module", [crosswind, moth_lantern, tideline, dusk_duel])
def test_whole_games_on_a_simulated_board(module, monkeypatch):
    random.seed(3)
    monkeypatch.setattr(module.time, "sleep", lambda seconds: None)
    monkeypatch.setattr("arcade_coder_reborn.game.TICK", 0.002)
    sim = SimulatedTransport(lambda frame: sim.press(random.randrange(12), random.choice((2, 8))))
    with ArcadeCoder(transport=sim, min_frame_interval=0) as board:
        assert module.play(board) is not None
    assert sim.frames_received > 30
