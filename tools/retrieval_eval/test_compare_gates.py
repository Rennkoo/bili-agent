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

    def test_paired_comparison_accounts_for_each_error(self):
        from compare_gates import case_changes
        results = compare()
        for name, row in results.items():
            changes = case_changes(results, name)
            self.assertEqual(len({c["query"] for c in changes}), len(changes))
            self.assertEqual(sum(c["state"] != "fixed" for c in changes), len(row["errors"]))
            self.assertEqual(sum(c["state"] != "new" for c in changes),
                             len(results["current"]["errors"]))
            for case in changes:
                self.assertEqual(case["before"] == case["expected"], case["state"] == "new")
                self.assertEqual(case["after"] == case["expected"], case["state"] == "fixed")

    def test_single_question_different_wrong_answers(self):
        from compare_gates import case_changes
        current = dict(query="same", expected="gold", actual=None)
        alternate = dict(current, actual="wrong")
        changes = case_changes({"current": {"errors": [current]},
                                "alt": {"errors": [alternate]}}, "alt")
        self.assertEqual(changes[0]["state"], "both")
        self.assertEqual(changes[0]["label"], "首位错误")
