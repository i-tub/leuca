import pytest

from leuca import game
from leuca.game import DOWN, LEFT, RIGHT, UP, Game, parse_args


class FakeScreen:
    """Just enough of a curses window for Game's logic (not drawing)."""

    def __init__(self, rows=24, cols=80):
        self.size = (rows, cols)

    def getmaxyx(self):
        return self.size


def make_game(*argv, rows=24, cols=80):
    args = parse_args(["--seed", "1", *argv])
    return Game(FakeScreen(rows, cols), args)


def test_initial_state():
    g = make_game()
    assert len(g.snake) == 8
    assert g.dir == RIGHT
    assert g.fruit is not None
    assert not g.over


def test_reversal_is_ignored():
    g = make_game()
    g.turn(LEFT)  # opposite of the current direction
    assert not g.queue
    g.turn(UP)
    g.turn(DOWN)  # opposite of the queued direction
    assert list(g.queue) == [UP]


def test_moves_one_pixel_per_step():
    g = make_game("--density", "0")
    head = g.snake[0]
    g.step()
    assert g.snake[0] == (head[0] + 1, head[1])
    assert len(g.snake) == 8


def test_wall_ends_game():
    g = make_game("--density", "0")
    for _ in range(200):
        if g.over:
            break
        g.step()
    assert g.over


def test_self_collision():
    g = make_game("--density", "0", "--length", "12")
    for d in (UP, LEFT):
        g.turn(d)
        g.step()
    assert not g.over
    g.turn(DOWN)  # head moves into the body, one pixel behind where it was
    g.step()
    assert g.over


def test_following_tail_is_safe():
    g = make_game("--density", "0", "--length", "4")
    for d in (UP, LEFT, DOWN):
        g.turn(d)
        g.step()
    assert not g.over  # head moves into the square the tail just left


def test_eating_fruit_grows_snake():
    g = make_game("--density", "0", "--growth", "5")
    hx, hy = g.snake[0]
    g.fruit = (hx + 1, hy // 2)
    g.step()
    assert g.score == 1
    assert g.growing == 5
    assert g.fruit != (hx + 1, hy // 2)
    for _ in range(5):
        g.step()
    assert len(g.snake) == 8 + 5
    g.step()
    assert len(g.snake) == 8 + 5  # growth is over


def test_obstacle_ends_game():
    g = make_game("--density", "0")
    hx, hy = g.snake[0]
    g.obstacles.add((hx + 1, hy))
    g.step()
    assert g.over


def test_obstacle_density_and_clear_start():
    g = make_game("--density", "5")
    area = (g.x_max - g.x_min + 1) * (g.y_max - g.y_min + 1)
    assert len(g.obstacles) == round(area * 0.05)
    assert not g.obstacles & g.occupied
    hx, hy = g.snake[0]
    for x in range(hx, hx + game.CLEAR_AHEAD + 1):
        assert (x, hy) not in g.obstacles


def test_fruit_avoids_obstacles_and_snake():
    g = make_game("--density", "20")
    fx, fr = g.fruit
    pixels = {(fx, 2 * fr), (fx, 2 * fr + 1)}
    assert not pixels & (g.obstacles | g.occupied)


def test_too_small_terminal():
    g = make_game(rows=5, cols=10)
    assert g.too_small


@pytest.mark.parametrize(
    "argv", [["--density", "101"], ["--density", "-1"], ["--timestep", "0"],
             ["--length", "0"], ["--growth", "-1"], ["--blink", "-1"]])
def test_bad_arguments(argv):
    with pytest.raises(SystemExit):
        parse_args(argv)


def test_fruit_char():
    assert parse_args([]).fruit_char == "\u25cf"
    assert parse_args(["--fruit-char", "*"]).fruit_char == "*"
    with pytest.raises(SystemExit):
        parse_args(["--fruit-char", "ab"])
