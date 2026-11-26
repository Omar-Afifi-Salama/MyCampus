import unittest, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from backend.grades import standing, needed_on_rest

class T(unittest.TestCase):
    def test_report_example(self):
        e, g, s = standing([(80, 100, 10), (90, 100, 10), (70, 100, 10), (85, 100, 10)])
        self.assertAlmostEqual(e, 32.5); self.assertEqual(g, 40); self.assertAlmostEqual(s, 81.25)
    def test_ungraded_not_zero(self):
        self.assertEqual(standing([(None, 100, 10), (float("nan"), 100, 10)]), (0.0, 0.0, None))
    def test_needed(self):
        self.assertAlmostEqual(needed_on_rest(32.5, 40, 70), 62.5)
if __name__ == "__main__": unittest.main()
