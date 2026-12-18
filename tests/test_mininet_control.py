import ast
import io
import signal
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock


PROJECT_DIR = Path(__file__).resolve().parents[1]
NETWORKCONTROL_DIR = PROJECT_DIR / "networkcontrol"
sys.path.insert(0, str(NETWORKCONTROL_DIR))

from MininetControl import MininetRunner  # noqa: E402


class MininetControlTests(unittest.TestCase):
    def test_command_is_argument_array_for_canonical_topology(self):
        runner = MininetRunner(
            "127.0.0.1",
            "3456",
            "two_switch_four_host.py",
            "mytopo,prefix=ryu",
        )

        command = runner.build_mininet_command()

        self.assertEqual(command[:3], ["sudo", "-n", "mn"])
        self.assertIn("remote,ip=127.0.0.1,port=3456", command)
        self.assertIn("mytopo,prefix=ryu", command)
        self.assertNotIn("pingall", command)

    def test_invalid_topology_path_and_port_are_rejected(self):
        with self.assertRaises(ValueError):
            MininetRunner("127.0.0.1", "0", "two_switch_four_host.py")
        with self.assertRaises(ValueError):
            MininetRunner("127.0.0.1", "3456", "../outside.py")

    def test_mininet_executable_and_privilege_command_are_parameterized(self):
        runner = MininetRunner(
            "127.0.0.1",
            "3456",
            "two_switch_four_host.py",
            mininet_executable="/opt/revision/bin/mn",
            privilege_command=(),
        )

        command = runner.build_mininet_command()

        self.assertEqual(command[0], "/opt/revision/bin/mn")
        self.assertNotIn("sudo", command)

    def test_runtime_control_has_no_automatic_pingall(self):
        source_path = NETWORKCONTROL_DIR / "MininetControl.py"
        source = source_path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        string_literals = {
            node.value
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        }

        self.assertNotIn("pingall\n", string_literals)

    def test_wait_for_stop_requires_a_terminated_process(self):
        runner = MininetRunner("127.0.0.1", "3456", "two_switch_four_host.py")

        self.assertFalse(runner.wait_for_stop(timeout_seconds=0.01))

        runner.stopped_event.set()
        runner.process = type("RunningProcess", (), {"poll": lambda self: None})()
        self.assertFalse(runner.wait_for_stop(timeout_seconds=0.01))

        runner.process = type("StoppedProcess", (), {"poll": lambda self: 0})()
        self.assertTrue(runner.wait_for_stop(timeout_seconds=0.01))

    def test_stream_reader_preserves_non_utf8_mininet_diagnostics(self):
        runner = MininetRunner("127.0.0.1", "3456", "two_switch_four_host.py")

        runner.enqueue_stream(
            io.BytesIO(b"Mininet: " + bytes([0xFF]) + b"\n"), runner.q_out, 1
        )

        self.assertEqual(runner.q_out.get(), "1Mininet: \N{REPLACEMENT CHARACTER}\n")

    @mock.patch("MininetControl.subprocess.run")
    @mock.patch("MininetControl.os.killpg", side_effect=PermissionError)
    def test_root_owned_process_group_uses_noninteractive_privileged_kill(
        self, killpg, run
    ):
        runner = MininetRunner("127.0.0.1", "3456", "two_switch_four_host.py")
        runner.process = type("Process", (), {"pid": 4321})()
        run.return_value = type("Completed", (), {"returncode": 0, "stderr": ""})()

        runner.signal_process_group(signal.SIGTERM)

        killpg.assert_called_once_with(4321, signal.SIGTERM)
        run.assert_called_once_with(
            ["sudo", "-n", "/usr/bin/kill", "-15", "--", "-4321"],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=5,
        )


if __name__ == "__main__":
    unittest.main()
