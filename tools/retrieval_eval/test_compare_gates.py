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
