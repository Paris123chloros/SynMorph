# SPDX-License-Identifier: AGPL-3.0-or-later
import unittest

from synmorph.io.units import guess_units


class UnitTests(unittest.TestCase):
    def test_millimetres_for_scanner_scale(self):
        guess = guess_units(154.3)
        self.assertEqual(guess.units, "mm")
        self.assertEqual(guess.confidence, "estimate")

    def test_metres_for_small_numbers(self):
        self.assertEqual(guess_units(0.1543).units, "m")

    def test_unknown_for_implausible_sizes(self):
        self.assertEqual(guess_units(50_000.0).units, "unknown")

    def test_degenerate(self):
        self.assertEqual(guess_units(0.0).units, "unknown")

    def test_rationale_is_present(self):
        self.assertIn("154.3", guess_units(154.3).rationale)


if __name__ == "__main__":
    unittest.main()
