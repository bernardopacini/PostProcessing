"""
Tests for how the ParaView scripts handle files, run with ParaView and VTK replaced by mocks so that they do not need
to be installed. These check the paths passed to ParaView and the handling of the overwrite flag, not ParaView itself.
"""

import contextlib
import importlib
import io
import os
import sys
import tempfile
import unittest
import warnings
from unittest.mock import MagicMock

from parameterized import parameterized


class StopHere(Exception):
    """Raised by the mocked OpenFOAMReader to stop a script right after the case is read."""


def import_with_mocks(module_name):
    """
    Import a module from postprocessing.paraview with the paraview and vtk packages mocked.

    Returns the module, and the mock standing in for paraview.simple.
    """
    simple = MagicMock(name="paraview.simple")
    paraview = MagicMock(name="paraview", simple=simple)
    numpy_support = MagicMock(name="vtk.util.numpy_support")
    util = MagicMock(name="vtk.util", numpy_support=numpy_support)
    vtk = MagicMock(name="vtk", util=util)
    mocks = {
        "paraview": paraview,
        "paraview.simple": simple,
        "vtk": vtk,
        "vtk.util": util,
        "vtk.util.numpy_support": numpy_support,
    }
    # Only the mocked names are replaced and restored, so that real modules imported meanwhile (numpy, scipy) are kept
    saved = {name: sys.modules.get(name) for name in [*mocks, module_name]}
    sys.modules.pop(module_name, None)
    sys.modules.update(mocks)
    try:
        module = importlib.import_module(module_name)
    finally:
        for name, original in saved.items():
            if original is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = original
    return module, simple


@contextlib.contextmanager
def working_directory(path):
    previous = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)


class TestExtractGeometry(unittest.TestCase):
    def setUp(self):
        self.geometry, self.pv = import_with_mocks("postprocessing.paraview.geometry")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tmp_dir = os.path.realpath(self.tmp.name)

        # Make SaveData create the files it is asked to write, like ParaView
        def save_data(path, *args, **kwargs):
            with open(path, "w") as f:
                f.write("solid")

        self.pv.SaveData.side_effect = save_data

    def test_relative_input_file_is_relative_to_working_directory(self):
        with working_directory(self.tmp_dir):
            self.geometry.extract_geometry(input_file="case/case.foam", output_directory=self.tmp_dir)
        self.assertEqual(
            self.pv.OpenFOAMReader.call_args.kwargs["FileName"], os.path.join(self.tmp_dir, "case", "case.foam")
        )

    def test_absolute_input_file_is_used_as_given(self):
        input_file = os.path.join(self.tmp_dir, "elsewhere", "case.foam")
        with working_directory(tempfile.gettempdir()):
            self.geometry.extract_geometry(input_file=input_file, output_directory=self.tmp_dir)
        self.assertEqual(self.pv.OpenFOAMReader.call_args.kwargs["FileName"], input_file)

    def test_missing_input_file_raises(self):
        with self.assertRaises(ValueError):
            self.geometry.extract_geometry(output_directory=self.tmp_dir)

    def test_temporary_files_are_read_from_their_actual_path(self):
        # With a relative output directory the temporary file paths were previously prefixed with it a second time
        os.mkdir(os.path.join(self.tmp_dir, "out"))
        with working_directory(self.tmp_dir):
            self.geometry.extract_geometry(input_file="case.foam", output_directory="out")
        self.assertEqual(self.pv.STLReader.call_args.kwargs["FileNames"], [os.path.join("out", "Temp.stl")])
        self.assertEqual(self.pv.SaveData.call_args.args[0], os.path.join("out", "Geometry.stl"))

    def test_temporary_files_are_removed_but_geometry_is_kept(self):
        self.geometry.extract_geometry(input_file="case.foam", output_directory=self.tmp_dir)
        self.assertEqual(sorted(os.listdir(self.tmp_dir)), ["Geometry.stl"])

    @parameterized.expand([("Temp.stl",), ("Geometry.stl",)])
    def test_existing_files_raise_without_overwrite(self, filename):
        open(os.path.join(self.tmp_dir, filename), "w").close()
        with self.assertRaises(RuntimeError):
            self.geometry.extract_geometry(input_file="case.foam", output_directory=self.tmp_dir)

    @parameterized.expand(
        [("Temp.stl", False), ("Geometry.stl", False), ("Temp.stl", "False"), ("Geometry.stl", "false")]
    )
    def test_existing_files_raise_with_overwrite_false(self, filename, overwrite):
        open(os.path.join(self.tmp_dir, filename), "w").close()
        with self.assertRaises(RuntimeError):
            self.geometry.extract_geometry(input_file="case.foam", output_directory=self.tmp_dir, overwrite=overwrite)

    @parameterized.expand([(True,), ("True",), ("true",)])
    def test_existing_files_are_overwritten_with_overwrite_true(self, overwrite):
        # A real boolean was previously not accepted, only the string "True"
        for filename in ["Temp.stl", "Geometry.stl"]:
            open(os.path.join(self.tmp_dir, filename), "w").close()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            self.geometry.extract_geometry(input_file="case.foam", output_directory=self.tmp_dir, overwrite=overwrite)
        self.assertEqual(os.path.getsize(os.path.join(self.tmp_dir, "Geometry.stl")), len("solid"))

        # Overwriting is reported with warnings rather than printed
        messages = [str(w.message) for w in caught if issubclass(w.category, UserWarning)]
        self.assertEqual(
            messages, ["Overwriting existing temporary geometry files.", "Overwriting existing geometry file."]
        )

    def test_output_directory_with_glob_characters(self):
        directory = os.path.join(self.tmp_dir, "run[1]")
        os.mkdir(directory)
        open(os.path.join(directory, "Temp.stl"), "w").close()
        with self.assertRaises(RuntimeError):
            self.geometry.extract_geometry(input_file="case.foam", output_directory=directory)


class TestExtractGeometryParser(unittest.TestCase):
    def setUp(self):
        self.geometry, _ = import_with_mocks("postprocessing.paraview.geometry")
        self.parser = self.geometry.extract_geometry_parser()

    @parameterized.expand(
        [
            ([], False),
            (["--overwrite"], True),
            (["-ow"], True),
            (["--overwrite", "True"], True),
            (["--overwrite", "true"], True),
            (["--overwrite", "False"], False),
            (["-ow", "false"], False),
        ]
    )
    def test_overwrite_flag(self, args, expected):
        self.assertIs(self.parser.parse_args(args).overwrite, expected)

    def test_overwrite_flag_rejects_other_values(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.parser.parse_args(["--overwrite", "maybe"])


class TestInputPathsForDistributionsAndSlices(unittest.TestCase):
    """
    The case is read first, so a mocked reader that raises lets us check the path without mocking the rest of ParaView.
    """

    def import_function(self, module_name, function_name):
        module, simple = import_with_mocks(module_name)
        simple.OpenFOAMReader.side_effect = StopHere
        return getattr(module, function_name), simple

    @parameterized.expand(
        [
            ("postprocessing.paraview.distributions", "force_distribution", {}),
            ("postprocessing.paraview.distributions", "geometry_distribution", {}),
            ("postprocessing.paraview.slices", "slices_cp", {"x": [[0, 0, 0]], "rho0": 1.0, "u0": 1.0, "p0": 0.0}),
        ]
    )
    def test_input_file_paths(self, module_name, function_name, kwargs):
        function, simple = self.import_function(module_name, function_name)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = os.path.realpath(tmp)
            with working_directory(tmp):
                with self.assertRaises(StopHere):
                    function(input_file="case/case.foam", **kwargs)
                self.assertEqual(
                    simple.OpenFOAMReader.call_args.kwargs["FileName"], os.path.join(tmp, "case", "case.foam")
                )

                absolute = os.path.join(tmp, "other", "case.foam")
                with self.assertRaises(StopHere):
                    function(input_file=absolute, **kwargs)
                self.assertEqual(simple.OpenFOAMReader.call_args.kwargs["FileName"], absolute)

    def test_slices_cp_invalid_slice_location_message(self):
        # The error message previously raised a TypeError when formatting a list with a tuple index
        function, _ = self.import_function("postprocessing.paraview.slices", "slices_cp")
        with self.assertRaisesRegex(ValueError, "not .*1.*2.* with length 2"):
            function(input_file="case.foam", x=[[1, 2]], rho0=1.0, u0=1.0, p0=0.0)


if __name__ == "__main__":
    unittest.main()
