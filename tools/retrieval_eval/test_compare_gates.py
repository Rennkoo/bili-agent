import unittest

from compare_gates import compare


class GateComparisonTest(unittest.TestCase):
    def test_fixture_counts_and_failures(self):
        results = compare()
        for gate, expected in {"legacy": (21, 8), "current": (21, 5),
                               "min2": (15, 1), "min3": (13, 1)}.items():
            with self.subTest(gate=gate):
                row = results[gate]
                self.assertEqual((row["answerable"], row["unknown"]), (24, 8))
                self.assertEqual((row["top1"], row["false_returns"]), expected)
                self.assertEqual(len(row["errors"]), 24 - row["top1"] + row["false_returns"])

    def test_threshold_inclusive(self):
        from compare_gates import passes
        row = {"top1": 21, "false_returns": 5}
        self.assertTrue(passes(row, 21, 5))
        self.assertFalse(passes(row, 22, 5))
        self.assertFalse(passes(row, 21, 4))

    def test_offline_report_escapes_text(self):
        from compare_gates import render_html
        rows = compare()
        rows["current"]["errors"][0]["query"] = "<em>plain text</em>"
        page = render_html(rows)
        self.assertIn("&lt;em&gt;plain text&lt;/em&gt;", page)
        self.assertNotIn("<em>plain text</em>", page)
        self.assertEqual(page.count("<section>"), 4)
