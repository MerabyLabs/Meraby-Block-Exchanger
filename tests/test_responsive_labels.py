"""Left panel text fits at Windows display scaling (125%, 150%)."""

import unittest

from ui.labels import convert_button_variants, fit_text, label_wraplength, library_empty_copy


class ResponsiveLabelTests(unittest.TestCase):
    def test_convert_text_has_shorter_fallbacks(self):
        variants = convert_button_variants("Convert 42 blocks to heavy armor", 42)
        self.assertEqual(variants, ["Convert 42 blocks to heavy armor", "Convert 42 blocks", "Convert 42"])
        self.assertEqual(convert_button_variants("Convert 1 block (Wheels)", 1)[1], "Convert 1 block")
        self.assertEqual(convert_button_variants("Select a blueprint to convert", 0)[-1], "Select a blueprint")

    def test_fit_text_picks_longest_that_fits(self):
        variants = ["aaaaaaaaaa", "aaaaa", "aa"]
        self.assertEqual(fit_text(variants, len, 20), "aaaaaaaaaa")
        self.assertEqual(fit_text(variants, len, 6), "aaaaa")
        self.assertEqual(fit_text(variants, len, 1), "aa")

    def test_wraplength_undoes_display_scaling(self):
        # 480 real px at 150% is 320 logical px; CTk multiplies wraplength back.
        self.assertEqual(label_wraplength(480, 1.5, 60), 260)
        self.assertEqual(label_wraplength(480, 1.0, 60), 420)
        self.assertEqual(label_wraplength(100, 2.0, 60), 120)
        self.assertEqual(label_wraplength(400, 0, 0), 400)

    def test_empty_library_copy_names_the_reason(self):
        self.assertIn("not found", library_empty_copy("missing")[0])
        self.assertIn("search", library_empty_copy("search")[0])
        self.assertIn("bp.sbc", library_empty_copy("empty")[1])


if __name__ == "__main__":
    unittest.main()
