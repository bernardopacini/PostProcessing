import unittest

from parameterized import parameterized

from postprocessing.paraview.utils import str_to_bool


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


if __name__ == "__main__":
    unittest.main()
