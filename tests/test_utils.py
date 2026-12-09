import unittest
import warnings

import numpy as np
from parameterized import parameterized

from postprocessing.utils import check_input_vector


class TestCheckInputVector(unittest.TestCase):
    @parameterized.expand(
        [
            ("X+", [1.0, 0.0, 0.0]),
            ("X-", [-1.0, 0.0, 0.0]),
            ("Y+", [0.0, 1.0, 0.0]),
            ("Y-", [0.0, -1.0, 0.0]),
            ("Z+", [0.0, 0.0, 1.0]),
            ("Z-", [0.0, 0.0, -1.0]),
            ("x+", [1.0, 0.0, 0.0]),
            (["z-"], [0.0, 0.0, -1.0]),
        ]
    )
    def test_axis_strings(self, var, expected):
        np.testing.assert_array_equal(check_input_vector(var, "test"), expected)

    def test_axis_string_returns_independent_array(self):
        vec = check_input_vector("X+", "test")
        vec[0] = 5.0
        np.testing.assert_array_equal(check_input_vector("X+", "test"), [1.0, 0.0, 0.0])

    @parameterized.expand(["X", "X+Y", "", ["W+"]])
    def test_unrecognized_string(self, var):
        with self.assertRaises(ValueError):
            check_input_vector(var, "test")

    @parameterized.expand([[[5]], [[1, 2]], [[1, 2, 3, 4]], [[]], [5]])
    def test_invalid_length_or_type(self, var):
        with self.assertRaises(ValueError):
            check_input_vector(var, "test")

    def test_unit_vector_list_is_unchanged(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            np.testing.assert_allclose(check_input_vector([0, 1, 0], "test"), [0.0, 1.0, 0.0])

    @parameterized.expand([[[2, 0, 0], [1, 0, 0]], [[3, 0, 4], [0.6, 0, 0.8]]])
    def test_long_vector_is_normalized_with_warning(self, var, expected):
        with self.assertWarns(UserWarning):
            result = check_input_vector(var, "test")
        np.testing.assert_allclose(result, expected)

    def test_short_vector_is_normalized_with_warning(self):
        # Previously a magnitude below one was silently returned unnormalized
        with self.assertWarns(UserWarning):
            result = check_input_vector([0.5, 0, 0], "test")
        np.testing.assert_allclose(result, [1.0, 0.0, 0.0])

    def test_check_norm_false_returns_vector_as_given(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            np.testing.assert_array_equal(check_input_vector([2, 0, 0], "test", check_norm=False), [2.0, 0.0, 0.0])

    def test_zero_vector(self):
        with self.assertRaises(ValueError):
            check_input_vector([0, 0, 0], "test")
        np.testing.assert_array_equal(check_input_vector([0, 0, 0], "test", check_norm=False), [0.0, 0.0, 0.0])


if __name__ == "__main__":
    unittest.main()
