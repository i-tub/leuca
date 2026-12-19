# leuca - snake for the terminal

`leuca` (Quenya for "snake") is a simple snake game for the terminal, written
in Python with `curses`. It draws with Unicode upper and lower half-block
characters, which doubles the vertical resolution, so the snake moves in
square "pixels" rather than tall character cells.

```
███ Score: 1 ███████████████████████████████████████████████
██                     ▄                                 ▀██
██                                                        ██
██                                    ▄                   ██
██                           ●    ▄ ▄▄▄▄▄▄▄▄▄             ██
██                           ▀        ▄     █             ██
██             ▄                            █             ██
██                                   ▄      █             ██
██       ▄                                  ▀             ██
██                                                        ██
██             ▄                                          ██
██                                                  ▀     ██
██                           ▄                          ▀ ██
██                                  ▄  ▀                  ██
██▀  ▀          ▄                 ▀                       ██
██                                                        ██
██                                                        ██
██          ▀                                             ██
██                                                        ██
████████████████████████████████████████████████████████████
```

(In the real game the snake and the fruit have their own colors; the border
and the scattered half-block obstacles share one.)

## Install and run

```
uv tool install .         # from a checkout; or: uv run leuca
leuca
```

It needs a POSIX terminal with Unicode support. The package has no
dependencies besides the standard library.

## How to play

- Steer with the arrow keys. The directions are absolute (up is always up),
  and a key that would reverse the snake is ignored.
- Eat the fruit to score. The snake then grows by 8 pixels over the next 8
  steps.
- The game ends if the head hits the border, an obstacle, or the snake's own
  body. There are no levels; the game goes on until you lose.
- After the game ends, press `R`, Enter or Space to play again, or `Q` or
  Esc to exit. Esc quits at any time.

## Options

```
usage: leuca [-h] [-t TIMESTEP] [-l LENGTH] [-g GROWTH] [-d DENSITY] [-s SEED]
             [-b STEPS]
             [--snake-color {black,blue,cyan,green,magenta,red,white,yellow}]
             [--border-color {black,blue,cyan,green,magenta,red,white,yellow}]
             [--fruit-char FRUIT_CHAR]
             [--fruit-color {black,blue,cyan,green,magenta,red,white,yellow}]

Snake for the terminal, with obstacles. Arrow keys steer; Esc quits.

options:
  -h, --help            show this help message and exit
  -t, --timestep TIMESTEP
                        milliseconds per move (default: 60.0)
  -l, --length LENGTH   initial snake length in pixels (default: 8)
  -g, --growth GROWTH   pixels gained per fruit (default: 8)
  -d, --density DENSITY
                        obstacle density, as a percent of the playing field's
                        pixels (default: 1.0)
  -s, --seed SEED       random seed (default: random)
  -b, --blink STEPS     fruit toggles visibility every STEPS moves; 0 means no
                        blinking (default: 4)
  --snake-color {black,blue,cyan,green,magenta,red,white,yellow}
                        snake color (default: green)
  --border-color {black,blue,cyan,green,magenta,red,white,yellow}
                        border color (default: white)
  --fruit-char FRUIT_CHAR
                        character used to draw the fruit (default: ●)
  --fruit-color {black,blue,cyan,green,magenta,red,white,yellow}
                        fruit color (default: yellow)
```

Colors may be any of black, red, green, yellow, blue, magenta, cyan or white.

## Development

```
uv sync
uv run pytest
uv run flake8 src tests
uv run yapf -r -d src tests
```

## License

BSD 3-Clause; see `LICENSE`.
