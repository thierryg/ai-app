import unittest

from cout import cout


class Cout(unittest.TestCase):
    def test_exemple(self):
        self.assertEqual(cout(1000, 200, 2, 10), 4000)

    def test_refus(self):
        with self.assertRaises(ValueError):
            cout(-1, 0, 2, 10)


if __name__ == "__main__":
    unittest.main()
