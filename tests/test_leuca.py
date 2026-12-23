import pytest

from leuca import config, game
from leuca.game import DOWN, LEFT, RIGHT, UP, Game, parse_args


class FakeScreen:
    """Just enough of a curses window for Game's logic (not drawing)."""

    def __init__(self, rows=24, cols=80):
        self.size = (rows, cols)

    def getmaxyx(self):
        return self.size


@pytest.fixture(autouse=True)
def isolated_dirs(tmp_path, monkeypatch):
    """Keep the tests away from the real config and personal best."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))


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


def write_config(text):
    path = config.default_config_path()
    path.parent.mkdir(parents=True)
    path.write_text(text)
    return path


def test_config_sets_defaults_and_flags_override():
    write_config('''
        # comment
        timestep = 80
        density = 2.5
        snake-color = "cyan"
        fruit-char = "*"
    ''')
    args = parse_args([])
    assert args.timestep == 80
    assert args.density == 2.5
    assert args.snake_color == "cyan"
    assert args.fruit_char == "*"
    assert args.length == 8  # not in the file: built-in default
    args = parse_args(["--timestep", "30", "--snake-color", "red"])
    assert args.timestep == 30
    assert args.snake_color == "red"


def test_explicit_config_file(tmp_path):
    path = tmp_path / "other.toml"
    path.write_text("length = 5\n")
    assert parse_args(["--config", str(path)]).length == 5


@pytest.mark.parametrize("text", [
    "bogus = 1\n",
    "timestep = \"fast\"\n",
    "snake-color = \"plaid\"\n",
    "density = 500\n",
    "this is not toml\n",
])
def test_bad_config(text):
    write_config(text)
    with pytest.raises(SystemExit):
        parse_args([])


def test_missing_explicit_config_is_an_error(tmp_path):
    with pytest.raises(SystemExit):
        parse_args(["--config", str(tmp_path / "nope.toml")])


def test_missing_default_config_is_fine():
    assert parse_args([]).timestep == 60.0


def lose(g):
    g.obstacles.add((g.snake[0][0] + 1, g.snake[0][1]))
    g.step()
    assert g.over


def test_personal_best_is_saved():
    assert config.load_best() == 0
    g = make_game("--density", "0")
    g.score = 3
    lose(g)
    assert g.new_best
    assert g.best == 3
    assert config.load_best() == 3

    g.reset()
    g.score = 2
    lose(g)
    assert not g.new_best  # lower than the best
    assert config.load_best() == 3

    assert make_game().best == 3  # persists across games


def test_zero_score_is_not_a_best():
    g = make_game("--density", "0")
    lose(g)
    assert not g.new_best
    assert not config.best_score_path().exists()


def test_corrupt_best_file_is_ignored():
    path = config.best_score_path()
    path.parent.mkdir(parents=True)
    path.write_text("garbage")
    assert config.load_best() == 0


def test_color_names():
    assert game.COLOR_NAMES[0] == "black"
    assert game.COLOR_NAMES[8] == "bright-black"
    assert game.COLOR_NAMES[15] == "bright-white"
    assert len(game.COLOR_NAMES) == 16
    args = parse_args(["--snake-color", "bright-green"])
    assert args.snake_color == "bright-green"
    with pytest.raises(SystemExit):
        parse_args(["--snake-color", "bright-plaid"])


def test_color_number_falls_back_with_8_colors(monkeypatch):
    monkeypatch.setattr(game.curses, "COLORS", 16, raising=False)
    assert game.color_number("bright-red") == 9
    monkeypatch.setattr(game.curses, "COLORS", 8, raising=False)
    assert game.color_number("bright-red") == 1
    assert game.color_number("red") == 1


def test_bright_color_in_config():
    write_config('fruit-color = "bright-yellow"\n')
    assert parse_args([]).fruit_color == "bright-yellow"


def test_default_fruit_color_is_bright_red():
    assert parse_args([]).fruit_color == "bright-red"
