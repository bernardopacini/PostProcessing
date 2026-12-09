import unittest

import matplotlib.pyplot as plt

from postprocessing.matplotlib.utils import adjust_spines, get_available_styles, get_colors, get_style

# Use a non-interactive backend so the tests can run without a display
plt.switch_backend("Agg")


class TestMatplotlibUtils(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_adjust_spines_default_keeps_left_and_bottom(self):
        _, ax = plt.subplots()
        adjust_spines(ax)
        visible = {loc for loc, spine in ax.spines.items() if spine.get_visible()}
        self.assertEqual(visible, {"left", "bottom"})
        # Spines are shifted outward by default
        self.assertEqual(ax.spines["left"].get_position(), ("outward", 12))

    def test_adjust_spines_not_outward(self):
        _, ax = plt.subplots()
        adjust_spines(ax, outward=False)
        self.assertNotEqual(ax.spines["left"].get_position(), ("outward", 12))

    def test_adjust_spines_custom_spines(self):
        _, ax = plt.subplots()
        adjust_spines(ax, spines=["right", "top"])
        visible = {loc for loc, spine in ax.spines.items() if spine.get_visible()}
        self.assertEqual(visible, {"right", "top"})

    def test_adjust_spines_does_not_mutate_default(self):
        # The default must not be a shared mutable list
        _, ax = plt.subplots()
        adjust_spines(ax)
        self.assertIsNone(adjust_spines.__defaults__[1])

    def test_get_style_local_style_is_a_path(self):
        for name in get_available_styles():
            self.assertTrue(get_style(name).endswith(name + ".mplstyle"))

    def test_get_style_builtin_style_is_passed_through(self):
        self.assertEqual(get_style("ggplot"), "ggplot")

    def test_get_colors_restores_current_style(self):
        before = plt.rcParams["axes.facecolor"]
        colors = get_colors("doumont-dark", rcParams=True)
        self.assertIn("Background", colors)
        self.assertEqual(plt.rcParams["axes.facecolor"], before)


if __name__ == "__main__":
    unittest.main()
