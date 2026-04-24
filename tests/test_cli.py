import unittest

from autonovel.cli import build_parser


class CliTests(unittest.TestCase):
    def test_cli_accepts_check_command(self):
        args = build_parser().parse_args(["check", "--phase", "foundation"])

        self.assertEqual(args.command, "check")
        self.assertEqual(args.phase, "foundation")

    def test_cli_forwards_pipeline_args(self):
        args = build_parser().parse_args(["pipeline", "--", "--phase", "drafting", "--start-chapter", "2"])

        self.assertEqual(args.command, "pipeline")
        self.assertEqual(args.args, ["--", "--phase", "drafting", "--start-chapter", "2"])


if __name__ == "__main__":
    unittest.main()
