import unittest
import warnings

import numpy as np
from parameterized import parameterized

from postprocessing.paraview.utils import find_te, str_to_bool


class TestStrToBool(unittest.TestCase):
    @parameterized.expand([(True,), ("True",), ("true",), (" TRUE ",), ("t",), ("yes",), ("y",), ("1",)])
    def test_true_values(self, value):
        self.assertIs(str_to_bool(value), True)

    @parameterized.expand([(False,), ("False",), ("false",), ("f",), ("no",), ("n",), ("0",)])
    def test_false_values(self, value):
        self.assertIs(str_to_bool(value), False)

    @parameterized.expand([("maybe",), ("",), (None,), (2,)])
    def test_invalid_values(self, value):
        with self.assertRaises(ValueError):
            str_to_bool(value)


class TestFindTE(unittest.TestCase):
    # Counter-clockwise rectangle with extra points along its edges, so only its four corners are sharp
    rectangle = np.array(
        [
            [0.0, 0.0],  # 0, lower left corner
            [0.25, 0.0],
            [0.5, 0.0],
            [0.75, 0.0],
            [1.0, 0.0],  # 4, lower right corner
            [1.0, 0.1],
            [1.0, 0.2],  # 6, upper right corner
            [0.75, 0.2],
            [0.5, 0.2],
            [0.25, 0.2],
            [0.0, 0.2],  # 10, upper left corner
            [0.0, 0.1],
        ]
    )

    def test_two_candidates(self):
        # Counter-clockwise shape with a rounded nose at the left and a blunt trailing edge at the right
        upper = np.stack(
            (np.linspace(1.0, 0.1, 10, endpoint=False), np.linspace(0.02, 0.1, 10, endpoint=False)), axis=1
        )
        angle = np.linspace(np.pi / 2, 3 * np.pi / 2, 20)
        nose = np.stack((0.1 + 0.1 * np.cos(angle), 0.1 * np.sin(angle)), axis=1)
        lower = np.stack((np.linspace(0.1, 1.0, 10)[1:], np.linspace(-0.1, -0.02, 10)[1:]), axis=1)
        coords = np.concatenate((upper, nose, lower))

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            te_pts, te_idx = find_te(coords)
        np.testing.assert_array_equal(te_idx, [0, len(coords) - 1])
        np.testing.assert_array_equal(te_pts, [[1.0, 0.02], [1.0, -0.02]])

    def test_more_than_two_candidates_selects_largest_x(self):
        # Previously the positions within the candidate subset were returned instead of indices into coords
        with self.assertWarns(UserWarning):
            te_pts, te_idx = find_te(self.rectangle)
        np.testing.assert_array_equal(te_idx, [6, 4])
        np.testing.assert_array_equal(te_pts, [[1.0, 0.2], [1.0, 0.0]])

    def test_more_than_two_candidates_selects_adjacent_pair(self):
        # Concave arrow shape where all four vertices are sharp. The two largest X values are the tip (1.0, 0.0) and
        # the notch (0.4, 0.0), which are not neighbours, so the tip is paired with its larger-X neighbour instead.
        coords = np.array([[1.0, 0.0], [0.1, 0.5], [0.4, 0.0], [0.0, -0.5]])
        with self.assertWarns(UserWarning):
            te_pts, te_idx = find_te(coords)
        np.testing.assert_array_equal(te_idx, [1, 0])
        np.testing.assert_array_equal(te_pts, [[0.1, 0.5], [1.0, 0.0]])

    def test_adjacent_pair_wraps_around_the_end_of_the_contour(self):
        # Same shape, shifted so the best pair is the last and first points
        coords = np.array([[0.1, 0.5], [0.4, 0.0], [0.0, -0.5], [1.0, 0.0]])
        with self.assertWarns(UserWarning):
            te_pts, te_idx = find_te(coords)
        np.testing.assert_array_equal(te_idx, [0, 3])
        np.testing.assert_array_equal(te_pts, [[0.1, 0.5], [1.0, 0.0]])

    def test_selection_does_not_depend_on_point_ordering(self):
        coords = np.roll(self.rectangle, 3, axis=0)
        with self.assertWarns(UserWarning):
            te_pts, te_idx = find_te(coords)
        np.testing.assert_array_equal(te_pts, [[1.0, 0.2], [1.0, 0.0]])
        np.testing.assert_array_equal(coords[te_idx], te_pts)

    def test_no_sharp_points_raises(self):
        angle = np.linspace(0, 2 * np.pi, 64, endpoint=False)
        circle = np.stack((np.cos(angle), np.sin(angle)), axis=1)
        with self.assertRaises(RuntimeError):
            find_te(circle)


if __name__ == "__main__":
    unittest.main()
