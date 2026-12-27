import unittest

from memescan.cli import build_parser


class ParserValidationTests(unittest.TestCase):
    def test_negative_limit_is_rejected(self):
        with self.assertRaises(SystemExit):
            build_parser().parse_args(["scan", "--limit", "-1"])

    def test_zero_limit_is_rejected(self):
        with self.assertRaises(SystemExit):
            build_parser().parse_args(["token", "abc", "--limit", "0"])

    def test_negative_filter_is_rejected(self):
        with self.assertRaises(SystemExit):
            build_parser().parse_args(["scan", "--min-liquidity", "-5"])

    def test_sort_choices_parse_and_default_to_volume(self):
        self.assertEqual(build_parser().parse_args(["scan"]).sort, "volume")
        args = build_parser().parse_args(["scan", "--sort", "liquidity"])
        self.assertEqual(args.sort, "liquidity")

    def test_invalid_sort_is_rejected(self):
        with self.assertRaises(SystemExit):
            build_parser().parse_args(["scan", "--sort", "price"])

    def test_valid_values_still_parse(self):
        args = build_parser().parse_args(
            ["scan", "--limit", "5", "--min-volume", "0"]
        )
        self.assertEqual(args.limit, 5)
        self.assertEqual(args.min_volume, 0.0)


if __name__ == "__main__":
    unittest.main()
