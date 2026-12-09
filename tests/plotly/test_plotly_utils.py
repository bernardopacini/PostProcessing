import unittest

import plotly.io as pio

from postprocessing.plotly.utils import get_available_styles, get_colors, get_style


class TestPlotlyUtils(unittest.TestCase):
    def setUp(self):
        self.default = pio.templates.default

    def tearDown(self):
        pio.templates.default = self.default

    def test_get_style_local_style_is_a_dict(self):
        for name in get_available_styles():
            self.assertIsInstance(get_style(name), dict)

    def test_get_style_builtin_template_returns_its_name(self):
        self.assertEqual(get_style("plotly_dark"), "plotly_dark")

    def test_get_style_unknown_style_raises(self):
        with self.assertRaises(ValueError):
            get_style("not-a-real-style")

    def test_get_colors_restores_default_template(self):
        colors = get_colors("doumont-dark", rcParams=True)
        self.assertIn("Background", colors)
        self.assertEqual(pio.templates.default, self.default)

    def test_get_colors_restores_default_template_on_error(self):
        # Built-in templates do not name their colors, so this raises
        with self.assertRaises(ValueError):
            get_colors("plotly_dark")
        self.assertEqual(pio.templates.default, self.default)

    def test_get_colors_unknown_style_leaves_default_unchanged(self):
        with self.assertRaises(ValueError):
            get_colors("not-a-real-style")
        self.assertEqual(pio.templates.default, self.default)


if __name__ == "__main__":
    unittest.main()
