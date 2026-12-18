import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


PROJECT_DIR = Path(__file__).resolve().parents[1]
GENERATION_DIR = PROJECT_DIR / "generation"
sys.path.insert(0, str(PROJECT_DIR))
sys.path.insert(0, str(GENERATION_DIR))

import OFProxyHandler as handler  # noqa: E402


class GeneratorConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.old_mode = handler.decoder_guider_mode
        self.old_resources = handler.decoder_resources
        self.addCleanup(setattr, handler, "decoder_guider_mode", self.old_mode)
        self.addCleanup(setattr, handler, "decoder_resources", self.old_resources)

    def test_parser_exposes_bind_log_budget_and_decoder_options(self):
        parser = handler.build_argument_parser()
        args = parser.parse_args(
            [
                "--bind-host",
                "127.0.0.2",
                "--port",
                "4333",
                "--log-dir",
                "/tmp/revision-run",
                "--decoder-guider-mode",
                "disabled",
                "--strategy-budget",
                "7",
                "--wall-clock-budget-seconds",
                "12.5",
            ]
        )

        self.assertEqual((args.bind_host, args.port), ("127.0.0.2", 4333))
        self.assertEqual(args.log_dir, Path("/tmp/revision-run"))
        self.assertEqual(args.decoder_guider_mode, "disabled")
        self.assertEqual(args.strategy_budget, 7)
        self.assertEqual(args.wall_clock_budget_seconds, 12.5)

        with mock.patch("sys.stderr", new=io.StringIO()):
            with self.assertRaises(SystemExit):
                parser.parse_args(["--port", "0"])

    def test_decoder_mode_dispatches_to_matching_evolution_path(self):
        enabled_result = ("enabled-population", [], [])
        disabled_result = ("disabled-population", [], [])

        with mock.patch.object(
            handler,
            "genetic_solve_one_generation",
            return_value=enabled_result,
        ) as enabled, mock.patch.object(
            handler,
            "genetic_solve_one_generation_without_decoder",
            return_value=disabled_result,
        ) as disabled:
            handler.decoder_guider_mode = "enabled"
            self.assertEqual(handler.generate_next_population([], 1, []), enabled_result)
            enabled.assert_called_once()
            disabled.assert_not_called()

            handler.decoder_guider_mode = "disabled"
            self.assertEqual(handler.generate_next_population([], 2, []), disabled_result)
            disabled.assert_called_once()

    def test_enabled_mode_validates_resources_but_disabled_mode_does_not(self):
        parser = handler.build_argument_parser()
        with tempfile.TemporaryDirectory() as temporary_directory:
            missing = Path(temporary_directory) / "missing"
            common = [
                "--log-dir",
                temporary_directory,
                "--decoder-pcap",
                str(missing / "input.pcap"),
                "--floodlight-decoder-jar",
                str(missing / "floodlight.jar"),
                "--onos-decoder-jar",
                str(missing / "onos.jar"),
                "--opendaylight-decoder-jar",
                str(missing / "odl.jar"),
            ]

            disabled_args = vars(
                parser.parse_args(common + ["--decoder-guider-mode", "disabled"])
            )
            disabled_args["log_dir"] = Path(temporary_directory)
            handler.configure_decoder(disabled_args, parser)
            self.assertEqual(handler.decoder_guider_mode, "disabled")

            enabled_args = vars(
                parser.parse_args(common + ["--decoder-guider-mode", "enabled"])
            )
            enabled_args["log_dir"] = Path(temporary_directory)
            with mock.patch("sys.stderr", new=io.StringIO()):
                with self.assertRaises(SystemExit):
                    handler.configure_decoder(enabled_args, parser)

    def test_wire_messages_are_parsed_without_evaluation(self):
        self.assertEqual(
            handler.parse_wire_message(b"{'msg': 'READY', 'instance': 'test'}"),
            {"msg": "READY", "instance": "test"},
        )
        for invalid in (
            "['READY']",
            "{'instance': 'test'}",
            "__import__('os').system('false')",
        ):
            with self.subTest(invalid=invalid), self.assertRaises(
                (ValueError, SyntaxError)
            ):
                handler.parse_wire_message(invalid)

    def test_execution_queue_contains_only_selected_initial_population(self):
        strategies = []
        for index in range(50):
            strategy = mock.Mock()
            strategy.to_file.return_value = "strategy-{}\n".format(index)
            strategies.append(strategy)

        queue = handler.queue_initial_population(strategies)

        self.assertEqual(queue.size(), 50)
        for index in range(50):
            self.assertEqual(queue.dequeue(), "strategy-{}\n".format(index))


if __name__ == "__main__":
    unittest.main()
