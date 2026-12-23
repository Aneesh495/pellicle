import contextlib
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from plot_topography import compute_topography_grid, display_ascii_topography


class WaferVisualizerTest(unittest.TestCase):
    def test_topography_cli_identifies_its_generated_samples_as_simulated(self):
        script = Path(__file__).with_name("plot_topography.py").resolve()
        result = subprocess.run(
            [sys.executable, str(script)], capture_output=True, text=True,
            timeout=10, check=True,
        )
        self.assertIn("Simulated demo: no wafer measurements were read.", result.stdout)
        self.assertIn("Height Elevation Range:", result.stdout)
        self.assertNotIn("No measured heights", result.stdout)

    def test_measured_minimum_is_visible_next_to_unsampled_positions(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            display_ascii_topography([[None, -1.0], [2.0, -1.0]])
        lines = output.getvalue().splitlines()
        self.assertEqual(lines[4], "      . ")
        self.assertEqual(lines[5], "   @  . ")
        self.assertIn("2 x 2; 3 sampled positions", lines[1])


    def test_unsampled_grid_renders_without_inventing_heights(self):
        for grid, dimensions in (([], "0 x 0"), ([[None, None], [None, None]], "2 x 2")):
            with self.subTest(grid=grid):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    display_ascii_topography(grid)
                self.assertIn(f"{dimensions}; 0 sampled positions", output.getvalue())
                self.assertIn("No measured heights", output.getvalue())
                self.assertNotIn("Height Elevation Range", output.getvalue())

    def test_ragged_grid_or_unrepresentable_range_fails_before_reporting(self):
        for grid in ([[1.0, 2.0], [3.0]], [[None], []],
                     [[-1e308, 1e308]]):
            with self.subTest(grid=grid):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    with self.assertRaises(ValueError):
                        display_ascii_topography(grid)
                self.assertEqual(output.getvalue(), "")

    def test_invalid_topography_resolution_is_rejected(self):
        for size in (0, 1, -2, True, 2.5):
            with self.subTest(size=size), self.assertRaisesRegex(ValueError, "grid resolution"):
                compute_topography_grid(size)
        self.assertEqual(len(compute_topography_grid(3)), 3)

    def test_nonfinite_samples_fail_before_printing_any_report(self):
        for sample in (float("nan"), float("inf"), -float("inf")):
            with self.subTest(sample=sample):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    with self.assertRaisesRegex(ValueError, "finite topography sample"):
                        display_ascii_topography([[1.0, sample]])
                self.assertEqual(output.getvalue(), "")

    def test_bad_svg_destination_fails_before_printing_a_map(self):
        script = Path(__file__).with_name("wafer_visualizer.py").resolve()
        with tempfile.TemporaryDirectory() as workspace:
            for target in (Path(workspace), Path(workspace) / "missing" / "map.svg"):
                with self.subTest(target=target):
                    result = subprocess.run(
                        [sys.executable, str(script), "--output", str(target)],
                        cwd=workspace, capture_output=True, text=True, timeout=10,
                    )
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("Cannot write wafer map SVG", result.stderr)
                    self.assertIn(str(target), result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertEqual(result.stdout, "")

    def test_explicit_output_uses_caller_directory_and_leaves_default_alone(self):
        with tempfile.TemporaryDirectory() as workspace:
            root = Path(workspace)
            checkout = root / "checkout"
            script = checkout / "tools" / "wafer_visualizer.py"
            script.parent.mkdir(parents=True)
            shutil.copy2(Path(__file__).with_name(script.name), script)
            default = checkout / "docs" / "wafer_map.svg"
            default.parent.mkdir()
            default.write_text("existing map", encoding="utf-8")
            output = root / "custom map.svg"

            result = subprocess.run(
                [sys.executable, str(script), "--output", output.name],
                cwd=root, capture_output=True, text=True, check=True,
            )

            self.assertEqual(default.read_text(encoding="utf-8"), "existing map")
            self.assertIn("Exported wafer map SVG", result.stdout)
            svg = ET.parse(output).getroot()
            self.assertEqual(svg.tag, "{http://www.w3.org/2000/svg}svg")
            self.assertEqual(len(svg.findall("{http://www.w3.org/2000/svg}text")), 57)


if __name__ == "__main__":
    unittest.main()
