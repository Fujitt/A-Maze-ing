"""ASCII terminal rendering, interactive controls and subject-format export."""

from __future__ import annotations

import os
import re
import shutil
import sys
from pathlib import Path

from mazegen import Maze
from mazegen.walls import EAST, NORTH, SOUTH, WEST, FT_PATTERN_CELL

COLORS: dict[str, str] = {"white": "37", "cyan": "36", "yellow": "33", "magenta": "35"}
STEPS = {"N": (0, -1, NORTH, SOUTH), "E": (1, 0, EAST, WEST),
         "S": (0, 1, SOUTH, NORTH), "W": (-1, 0, WEST, EAST)}
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def trace_path(maze: Maze) -> list[tuple[int, int]]:
    """Validate and return the shortest route, including both endpoints."""
    grid = maze.grid
    x, y = maze.entry
    route = [(x, y)]
    for step in maze.solve():
        dx, dy, side, opposite = STEPS[step]
        nx, ny = x + dx, y + dy
        if (not (0 <= nx < maze.width and 0 <= ny < maze.height)
                or grid[y][x] & side or grid[ny][nx] & opposite):
            raise ValueError("The solution crosses a wall or boundary.")
        x, y = nx, ny
        route.append((x, y))
    if (x, y) != maze.exit:
        raise ValueError("The solution does not reach the exit.")
    return route


def write_output(maze: Maze, path: str) -> None:
    """Write the required hexadecimal grid and shortest route with LF endings."""
    if maze.output_file is None:
        raise ValueError("OUTPUT_FILE is required for file output.")
    trace_path(maze)
    lines = ["".join(format(v & 15, "x") for v in row) for row in maze.grid]
    lines.extend(("", f"{maze.entry[0]},{maze.entry[1]}",
                  f"{maze.exit[0]},{maze.exit[1]}", path))
    with Path(maze.output_file).open("w", encoding="utf-8", newline="\n") as out:
        out.write("\n".join(lines) + "\n")


def render_maze(maze: Maze, show_path: bool = True,
                color: str = "white", ansi: bool = False) -> str:
    """Render shared walls, 42 blocks, entry/exit and optional shortest path."""
    if color not in COLORS:
        raise ValueError("Unknown wall colour.")
    grid = maze.grid
    stride_x, stride_y = 4, 2
    canvas = [[" "] * (maze.width * stride_x + 1)
              for _ in range(maze.height * stride_y + 1)]
    for y, row in enumerate(grid):
        for x, cell in enumerate(row):
            left, top = x * stride_x, y * stride_y
            for iy in (top, top + stride_y):
                for ix in (left, left + stride_x):
                    canvas[iy][ix] = "+"
            for dx in range(1, stride_x):
                if cell & NORTH:
                    canvas[top][left + dx] = "-"
                if cell & SOUTH:
                    canvas[top + stride_y][left + dx] = "-"
            if cell & WEST:
                canvas[top + 1][left] = "|"
            if cell & EAST:
                canvas[top + 1][left + stride_x] = "|"
            if cell == FT_PATTERN_CELL:
                for dx in range(1, stride_x):
                    canvas[top + 1][left + dx] = "#"
    route = trace_path(maze)
    if show_path:
        px, py = route[0][0] * stride_x + 2, route[0][1] * stride_y + 1
        canvas[py][px] = "."
        for x, y in route[1:]:
            tx, ty = x * stride_x + 2, y * stride_y + 1
            while (px, py) != (tx, ty):
                if px < tx:
                    px += 1
                elif px > tx:
                    px -= 1
                elif py < ty:
                    py += 1
                else:
                    py -= 1
                canvas[py][px] = "."
    for (x, y), marker in ((maze.entry, "S"), (maze.exit, "G")):
        canvas[y * stride_y + 1][x * stride_x + 2] = marker
    if not ansi:
        return "\n".join("".join(row) for row in canvas)
    return "\n".join("".join(
        f"\033[{COLORS[color]}m{char}\033[0m" if char in "+-|" else char
        for char in row) for row in canvas)


def run_viewer(maze: Maze) -> int:
    """Save first maze, then redraw with interactive regeneration and toggles."""
    tty = sys.stdin.isatty() and sys.stdout.isatty() and os.getenv("TERM") != "dumb"
    ansi = tty and "NO_COLOR" not in os.environ
    color_names = list(COLORS)
    color_index = 0
    show_path = True
    message = ""
    alternate = tty
    interrupted = False
    if alternate:
        print("\033[?1049h", end="", flush=True)
    try:
        while True:
            path = maze.solve()
            screen = render_maze(maze, show_path, color_names[color_index], ansi)
            footer = (f"\nMaze: {maze.width}x{maze.height} "
                      f"({'perfect' if maze.perfect else 'imperfect'}) | "
                      f"Shortest path: {len(path)} steps | "
                      f"Color: {color_names[color_index]}\n"
                      "r: Regenerate  p: Show/hide path  c: Wall color  q: Quit\n"
                      + (message + "\n" if message else ""))
            if not maze.has_ft_pattern:
                footer += 'Notice: maze too small for the "42" pattern.\n'
            frame = screen + footer
            if tty:
                columns, rows = shutil.get_terminal_size((80, 24))
                text_lines = ANSI_RE.sub("", frame).splitlines()
                required_width = max(map(len, text_lines), default=0) + 1
                required_height = len(text_lines) + 2
                if columns < required_width or rows < required_height:
                    frame = (f"Terminal too small: requires {required_width} columns "
                             f"x {required_height} rows; current {columns} x {rows}.\n"
                             "Enlarge terminal and press Enter (q to quit).\n")
            if tty:
                print("\033[2J\033[H", end="")
            print(frame, end="", flush=True)
            if not tty:
                return 0
            try:
                choice = input("Choice: ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                interrupted = True
                return 0
            if choice == "q":
                return 0
            if choice == "r":
                try:
                    maze.generate()
                    write_output(maze, maze.solve())
                    message = "Maze regenerated and output file updated."
                except (ValueError, OSError) as exc:
                    message = f"Regeneration failed: {exc}"
            elif choice == "p":
                show_path = not show_path
                message = ""
            elif choice == "c":
                color_index = (color_index + 1) % len(color_names)
                message = ""
            elif choice == "":
                message = ""
            else:
                message = "Unknown command."
    finally:
        if alternate:
            print("\033[0m\033[?1049l", end="", flush=True)
        if interrupted:
            print("\nGoodbye.", flush=True)
