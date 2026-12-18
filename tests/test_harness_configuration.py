import argparse
import inspect
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))
sys.path.insert(0, str(PROJECT_DIR / "generation"))

import DiffController as harness  # noqa: E402


class HarnessConfigurationTests(unittest.TestCase):
    def test_controller_generator_topology_and_timeout_arguments(self):
        args = harness.get_args(
            [
                "--generator-host",
                "127.0.0.2",
                "--generator-port",
                "4333",
                "--generator-connect-timeout-seconds",
                "9",
                "--proxy-bind-host",
                "127.0.0.3",
                "--ryu-proxy-port",
                "4456",
                "--ryu-controller-host",
                "127.0.0.4",
                "--ryu-controller-port",
                "26653",
                "--topology-file",
                "two_switch_four_host.py",
                "--topology-name",
                "mytopo",
                "--mininet-executable",
                "/opt/revision/mn",
                "--controller-execution-timeout-seconds",
                "12.5",
                "--strategy-result-timeout-seconds",
                "20",
                "--topology-settle-seconds",
                "7.5",
                "--topology-ready-timeout-seconds",
                "11",
                "--expected-switches-per-controller",
                "3",
                "--post-settle-control",
                "echo-request",
            ]
        )

        self.assertEqual((args.generator_host, args.generator_port), ("127.0.0.2", 4333))
        self.assertEqual(args.generator_connect_timeout_seconds, 9.0)
        self.assertEqual(args.proxy_bind_host, "127.0.0.3")
        self.assertEqual(args.ryu_proxy_port, 4456)
        self.assertEqual(
            (args.ryu_controller_host, args.ryu_controller_port),
            ("127.0.0.4", 26653),
        )
        self.assertEqual(args.mininet_executable, "/opt/revision/mn")
        self.assertEqual(args.controller_execution_timeout_seconds, 12.5)
        self.assertEqual(args.strategy_result_timeout_seconds, 20.0)
        self.assertEqual(args.topology_settle_seconds, 7.5)
        self.assertEqual(args.topology_ready_timeout_seconds, 11.0)
        self.assertEqual(args.expected_switches_per_controller, 3)
        self.assertEqual(args.post_settle_control, "echo-request")

    def test_invalid_ports_timeouts_and_duplicate_proxy_ports_are_rejected(self):
        for option, value in (
            ("--generator-port", "0"),
            ("--generator-connect-timeout-seconds", "0"),
            ("--ryu-controller-port", "65536"),
            ("--controller-execution-timeout-seconds", "nan"),
            ("--topology-restart-delay-seconds", "-1"),
            ("--topology-settle-seconds", "-1"),
            ("--topology-ready-timeout-seconds", "0"),
            ("--expected-switches-per-controller", "0"),
        ):
            with self.subTest(option=option, value=value), mock.patch("sys.stderr"):
                with self.assertRaises(SystemExit):
                    harness.get_args([option, value])

        args = harness.get_args(
            ["--ryu-proxy-port", "3456", "--floodlight-proxy-port", "3456"]
        )
        with self.assertRaisesRegex(ValueError, "proxy ports must be unique"):
            harness.validate_runtime_args(args)

        args = harness.get_args(
            ["--post-settle-control", "echo-request", "--topology-settle-seconds", "0"]
        )
        with self.assertRaisesRegex(ValueError, "positive topology settle time"):
            harness.validate_runtime_args(args)

    def test_output_paths_are_isolated_under_requested_directory(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_dir = Path(temporary_directory) / "run"
            args = harness.get_args(["--output-dir", str(output_dir)])

            paths = harness.prepare_output_paths(args)

            self.assertEqual(paths["output_dir"], output_dir.resolve())
            self.assertEqual(paths["strategy_trace"].parent, output_dir.resolve())
            self.assertEqual(paths["differences"].parent, output_dir.resolve())
            self.assertTrue((output_dir / "logs").is_dir())
            for log_path in paths["proxy_logs"].values():
                self.assertEqual(log_path.parent, (output_dir / "logs").resolve())

    def test_mininet_cleanup_uses_argument_arrays_without_global_mn_clean(self):
        responses = [
            argparse.Namespace(returncode=1, stdout="", stderr=""),
            argparse.Namespace(returncode=1, stdout="", stderr=""),
            argparse.Namespace(
                returncode=0,
                stdout="ryu-s1\nunrelated-br\nonos-s2\n",
                stderr="",
            ),
            argparse.Namespace(returncode=0, stdout="", stderr=""),
            argparse.Namespace(
                returncode=0,
                stdout=(
                    "1: lo: <LOOPBACK>\n"
                    "2: ryu-s1-eth1@if3: <BROADCAST>\n"
                    "3: docker0: <BROADCAST>\n"
                    "4: onos-h1-eth0@if5: <BROADCAST>\n"
                ),
                stderr="",
            ),
            argparse.Namespace(returncode=0, stdout="", stderr=""),
            argparse.Namespace(returncode=0, stdout="", stderr=""),
        ]
        with mock.patch.object(
            harness.subprocess,
            "run",
            side_effect=responses,
        ) as run:
            harness.cleanup_mininet("/opt/revision/mn")

        commands = [call.args[0] for call in run.call_args_list]
        self.assertNotIn(["sudo", "-n", "/opt/revision/mn", "--clean"], commands)
        self.assertFalse(any("ryu-manager" in command for command in commands))
        self.assertIn(["sudo", "-n", "pkill", "-9", "-f", "[s]udo mnexec"], commands)
        self.assertNotIn(["sudo", "-n", "pkill", "-9", "-f", "sudo mnexec"], commands)
        self.assertIn(["sudo", "-n", "pkill", "-9", "-f", "[m]ininet:"], commands)
        self.assertNotIn(["sudo", "-n", "pkill", "-9", "-f", "mininet:"], commands)
        self.assertIn(
            [
                "sudo",
                "-n",
                "ovs-vsctl",
                "--timeout=5",
                "--if-exists",
                "del-br",
                "ryu-s1",
                "--",
                "--if-exists",
                "del-br",
                "onos-s2",
            ],
            commands,
        )
        self.assertIn(["sudo", "-n", "ip", "link", "del", "ryu-s1-eth1"], commands)
        self.assertIn(["sudo", "-n", "ip", "link", "del", "onos-h1-eth0"], commands)

    def test_revision_mininet_cleanup_does_not_kill_external_ryu(self):
        import mininet.clean

        source = Path(inspect.getsourcefile(mininet.clean)).read_text(
            encoding="utf-8"
        )

        self.assertNotIn("ryu-manager", source)
        self.assertIn("[s]udo mnexec", source)

    def test_proxy_capture_threads_do_not_block_process_exit(self):
        thread = harness.OFCaptureThread(
            local_ip="127.0.0.1",
            local_port=3456,
            controller_ip="127.0.0.1",
            controller_port=16653,
            log_file="/tmp/diffcontroller-test.log",
            logger_name="test",
            controller_type="ryu",
            strategy_queue=object(),
        )

        self.assertTrue(thread.daemon)

    def test_generator_client_thread_does_not_block_failure_exit(self):
        thread = harness.OFGenerationHandler(0, ("127.0.0.1", 3333))

        self.assertTrue(thread.daemon)

    def test_wire_messages_are_literal_mappings(self):
        self.assertEqual(
            harness.parse_wire_message(b"{'msg': 'DONE', 'count': 1}"),
            {"msg": "DONE", "count": 1},
        )
        for invalid in (
            "['DONE']",
            "{'count': 1}",
            "__import__('os').system('false')",
        ):
            with self.subTest(invalid=invalid), self.assertRaises(
                (ValueError, SyntaxError)
            ):
                harness.parse_wire_message(invalid)

    def test_generator_reconnect_has_a_wall_clock_bound(self):
        class Clock:
            now = 0.0

            def monotonic(self):
                return self.now

            def sleep(self, seconds):
                self.now += seconds

        clock = Clock()
        with mock.patch.object(
            harness.socket,
            "create_connection",
            side_effect=OSError("unavailable"),
        ):
            with self.assertRaisesRegex(TimeoutError, "timed out after 2.000"):
                harness.reconnect(
                    ("127.0.0.1", 3333),
                    timeout_seconds=2,
                    retry_interval_seconds=0.5,
                    monotonic=clock.monotonic,
                    sleep=clock.sleep,
                )

        self.assertEqual(clock.now, 2.0)


if __name__ == "__main__":
    unittest.main()
