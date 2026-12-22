"""The original 28x31 arcade maze and simple questions about it."""

# '#' wall   '.' dot   'o' power pellet   '-' ghost house door   ' ' empty
LAYOUT = (
    "############################",
    "#............##............#",
    "#.####.#####.##.#####.####.#",
    "#o####.#####.##.#####.####o#",
    "#.####.#####.##.#####.####.#",
    "#..........................#",
    "#.####.##.########.##.####.#",
    "#.####.##.########.##.####.#",
    "#......##....##....##......#",
    "######.##### ## #####.######",
    "     #.##### ## #####.#     ",
    "     #.##          ##.#     ",
    "     #.## ###--### ##.#     ",
    "######.## #      # ##.######",
    "      .   #      #   .      ",
    "######.## #      # ##.######",
    "     #.## ######## ##.#     ",
    "     #.##          ##.#     ",
    "     #.## ######## ##.#     ",
    "######.## ######## ##.######",
    "#............##............#",
    "#.####.#####.##.#####.####.#",
    "#.####.#####.##.#####.####.#",
    "#o..##.......  .......##..o#",
    "###.##.##.########.##.##.###",
    "###.##.##.########.##.##.###",
    "#......##....##....##......#",
    "#.##########.##.##########.#",
    "#.##########.##.##########.#",
    "#..........................#",
    "############################",
)

COLS, ROWS = 28, 31
TUNNEL_ROW = 14


def cell(col: int, row: int) -> str:
    if 0 <= col < COLS and 0 <= row < ROWS:
        return LAYOUT[row][col]
    # The tunnel carries on past both edges of the screen.
    return " " if row == TUNNEL_ROW else "#"


def is_open(col: int, row: int) -> bool:
    return cell(col, row) not in "#-"


def in_tunnel(col: int, row: int) -> bool:
    return row == TUNNEL_ROW and (col <= 5 or col >= 22)


def find(char: str) -> set[tuple[int, int]]:
    return {(c, r) for r, line in enumerate(LAYOUT)
            for c, ch in enumerate(line) if ch == char}
