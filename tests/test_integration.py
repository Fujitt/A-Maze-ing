"""Regression coverage for the original generator and added presentation."""

import tempfile
import unittest
from pathlib import Path

from mazegen import Maze
from a_maze_ing import validate_config, render_maze, trace_path, write_output


class IntegrationTests(unittest.TestCase):
    """Check both modes, shortest paths, serialization and display."""

    def test_both_modes(self) -> None:
        """Both requested modes provide reachable shortest solutions."""
        for perfect in (True, False):
            with self.subTest(perfect=perfect):
                maze = Maze(10, 12, entry=(0, 1), exit_=(6, 1),
                            perfect=perfect, seed=42)
                self.assertEqual(trace_path(maze)[-1], maze.exit)
                self.assertIn("S", render_maze(maze))
                self.assertIn("G", render_maze(maze, show_path=False))
                self.assertIn("#", render_maze(maze))

    def test_output_format(self) -> None:
        """Output has exact row count, footer and newline."""
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "test.cfg"
            target = Path(directory) / "out.txt"
            config.write_text(
                "WIDTH=10\nHEIGHT=12\nENTRY=0,1\nEXIT=6,1\n"
                f"OUTPUT_FILE={target}\nPERFECT=False\nSEED=42\n",
                encoding="utf-8")
            cf = validate_config(str(config))
            # maze = Maze.from_config(str(config))
            maze = Maze(
                cf.width,
                cf.height,
                entry=cf.entry,
                exit_=cf.exit_pos,
                perfect=cf.perfect,
                seed=cf.seed,
            )
            write_output(maze, maze.solve(), str(target))
            content = target.read_text(encoding="utf-8")
            lines = content.splitlines()
            self.assertEqual(len(lines), 16)
            self.assertTrue(all(len(line) == 10 for line in lines[:12]))
            self.assertEqual(lines[12:15], ["", "0,1", "6,1"])
            self.assertEqual(lines[15], maze.solve())
            self.assertTrue(content.endswith("\n"))


if __name__ == "__main__":
    unittest.main()
