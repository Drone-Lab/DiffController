import argparse
import ast
import io
import inspect
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock


PROJECT_DIR = Path(__file__).resolve().parents[1]
GENERATION_DIR = PROJECT_DIR / "generation"
NETWORKCONTROL_DIR = PROJECT_DIR / "networkcontrol"
sys.path.insert(0, str(PROJECT_DIR))
sys.path.insert(0, str(GENERATION_DIR))
sys.path.insert(0, str(NETWORKCONTROL_DIR))

import DiffController as harness  # noqa: E402
import OFProxyHandler as generation_handler  # noqa: E402
import evolve  # noqa: E402
from experiment_config import (  # noqa: E402
    DEFAULT_EXPERIMENT_CONFIG,
    ExperimentBudget,
    ExperimentConfig,
    add_experiment_arguments,
    experiment_config_from_mapping,
)


class FakeClock:
    def __init__(self):
        self.now = 0.0
        self.sleeps = []

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


class NeverFinishedQueue:
    def get_strategy_result(self, strategy):
        return False, "Not finish test", []


class FakeSocket:
    def __init__(self):
        self.sent = []

    def send(self, data):
        self.sent.append(data)
        return len(data)


class FakeGeneratorServer:
    def __init__(self):
        self.generation_error = None
        self.shutdown_calls = 0

    def shutdown(self):
        self.shutdown_calls += 1


class FakeGenerationThread:
    def __init__(self, alive):
        self.alive = alive

    def is_alive(self):
        return self.alive


class FakeControllerResult:
    def __init__(self, different=False):
        self.different = different

    def to_str(self):
        pass

    def controller_compare(self, other):
        return self.different or other.different


class FakeWaitingQueue:
    def __init__(self, size):
        self._size = size

    def size(self):
        return self._size


class FakeMininetThread:
    def __init__(self, stopped=True):
        self.stopped = stopped
        self.stop_calls = 0
        self.wait_calls = []

    def stop(self):
        self.stop_calls += 1

    def wait_for_stop(self, timeout_seconds):
        self.wait_calls.append(timeout_seconds)
        return self.stopped


class FakeMininetStarter:
    def __init__(self):
        self.start_calls = 0
        self.restart_calls = 0

    def start(self):
        self.start_calls += 1

    def restart(self):
        self.restart_calls += 1


class TerminationConditionTests(unittest.TestCase):
    def test_generation_failure_releases_strategy_lock_and_stops_server(self):
        old_budget = generation_handler.experiment_budget
        old_log = generation_handler.strategy_handler_log
        old_queue = generation_handler.strategy_queue
        old_population = generation_handler.init_population
        self.addCleanup(setattr, generation_handler, "experiment_budget", old_budget)
        self.addCleanup(setattr, generation_handler, "strategy_handler_log", old_log)
        self.addCleanup(setattr, generation_handler, "strategy_queue", old_queue)
        self.addCleanup(setattr, generation_handler, "init_population", old_population)

        generation_handler.experiment_budget = ExperimentBudget(
            ExperimentConfig(strategy_budget=2, wall_clock_budget_seconds=10)
        )
        generation_handler.strategy_handler_log = io.StringIO()
        generation_handler.strategy_queue = generation_handler.StrategyQueue()
        generation_handler.init_population = []
        request = FakeSocket()
        server = FakeGeneratorServer()
        handler = generation_handler.ProxyHandler.__new__(
            generation_handler.ProxyHandler
        )
        handler.rfile = io.StringIO(
            repr({"msg": "READY", "instance": "unit-test"}) + "\n"
        )
        handler.request = request
        handler.server = server

        with mock.patch.object(
            generation_handler,
            "generate_next_population",
            side_effect=RuntimeError("offspring failed"),
        ), mock.patch("builtins.print"):
            handler.handle()

        self.assertEqual(server.shutdown_calls, 1)
        self.assertEqual(server.generation_error, "RuntimeError: offspring failed")
        response = ast.literal_eval(request.sent[0].decode("ascii"))
        self.assertEqual(response["msg"], "ERROR")
        self.assertTrue(generation_handler.strategy_lock.acquire(blocking=False))
        generation_handler.strategy_lock.release()

    def test_decoder_jvm_shutdown_is_idempotent_for_unstarted_runtime(self):
        with mock.patch.object(evolve.jpype, "isJVMStarted", return_value=False), mock.patch.object(
            evolve.jpype, "shutdownJVM"
        ) as shutdown:
            evolve.shutdown_decoder_jvm()
        shutdown.assert_not_called()

        with mock.patch.object(evolve.jpype, "isJVMStarted", return_value=True), mock.patch.object(
            evolve.jpype, "shutdownJVM"
        ) as shutdown:
            evolve.shutdown_decoder_jvm()
        shutdown.assert_called_once_with()

    def test_mininet_start_and_restart_are_staggered(self):
        runtimes = [FakeMininetStarter() for _ in range(4)]

        with mock.patch.object(harness.time, "sleep") as sleep:
            harness.mininetStart(runtimes)
            harness.mininetRestart(runtimes)

        self.assertEqual([runtime.start_calls for runtime in runtimes], [1] * 4)
        self.assertEqual([runtime.restart_calls for runtime in runtimes], [1] * 4)
        self.assertEqual(
            sleep.call_args_list,
            [mock.call(harness.MININET_START_STAGGER_SECONDS)] * 6,
        )

    def test_cleanup_waits_for_mininet_before_destructive_cleanup(self):
        mininet = FakeMininetThread()
        args = type(
            "Args",
            (),
            {"topology_restart_delay_seconds": 0, "mininet_executable": "mn"},
        )()

        with mock.patch.object(harness, "cleanup_mininet") as cleanup:
            harness.cleanup_after_finished_strategy([mininet], [], args)

        self.assertEqual(mininet.stop_calls, 1)
        self.assertEqual(mininet.wait_calls, [15])
        cleanup.assert_called_once_with("mn")

    def test_cleanup_rejects_an_unstopped_mininet_runtime(self):
        mininet = FakeMininetThread(stopped=False)

        with self.assertRaisesRegex(RuntimeError, "Mininet process did not stop"):
            harness.wait_for_mininet_stop([mininet])

    def test_budget_defaults_cli_and_validation(self):
        self.assertEqual(DEFAULT_EXPERIMENT_CONFIG.strategy_budget, 1000)
        self.assertEqual(
            DEFAULT_EXPERIMENT_CONFIG.wall_clock_budget_seconds,
            3600.0,
        )

        parser = add_experiment_arguments(argparse.ArgumentParser())
        values = vars(
            parser.parse_args(
                [
                    "--strategy-budget",
                    "7",
                    "--wall-clock-budget-seconds",
                    "12.5",
                ]
            )
        )
        config = experiment_config_from_mapping(values)
        self.assertEqual(config.strategy_budget, 7)
        self.assertEqual(config.wall_clock_budget_seconds, 12.5)

        with self.assertRaisesRegex(ValueError, "strategy budget must be positive"):
            ExperimentConfig(strategy_budget=0)
        with self.assertRaisesRegex(ValueError, "wall-clock budget must be positive"):
            ExperimentConfig(wall_clock_budget_seconds=0)
        with self.assertRaisesRegex(ValueError, "wall-clock budget must be positive"):
            ExperimentConfig(wall_clock_budget_seconds=float("inf"))

    def test_harness_result_timeout_cli_is_positive_and_finite(self):
        args = harness.get_args(["--strategy-result-timeout-seconds", "2.5"])
        self.assertEqual(args.strategy_result_timeout_seconds, 2.5)

        for invalid_value in ("0", "-1", "nan", "inf"):
            with self.subTest(invalid_value=invalid_value), mock.patch(
                "sys.stderr",
                new=io.StringIO(),
            ):
                with self.assertRaises(SystemExit):
                    harness.get_args(
                        ["--strategy-result-timeout-seconds", invalid_value]
                    )

    def test_budget_tracker_stops_at_strategy_and_wall_clock_limits(self):
        clock = FakeClock()
        config = ExperimentConfig(strategy_budget=2, wall_clock_budget_seconds=10)
        budget = ExperimentBudget(config, monotonic=clock.monotonic)

        self.assertEqual(budget.try_reserve_strategy(), (True, None))
        budget.complete_strategy()
        self.assertEqual(budget.try_reserve_strategy(), (True, None))
        self.assertEqual(budget.exhaustion_reason(), "strategy_budget")
        budget.complete_strategy()
        self.assertEqual(budget.completed_strategies, 2)

        wall_clock_budget = ExperimentBudget(config, monotonic=clock.monotonic)
        clock.now += 10
        self.assertEqual(
            wall_clock_budget.exhaustion_reason(),
            "wall_clock_budget",
        )
        self.assertEqual(
            wall_clock_budget.try_reserve_strategy(),
            (False, "wall_clock_budget"),
        )

    def test_generation_handler_sends_done_without_generating_another_generation(self):
        old_budget = generation_handler.experiment_budget
        old_log = generation_handler.strategy_handler_log
        old_exec_dict = generation_handler.exec_dict
        self.addCleanup(
            setattr,
            generation_handler,
            "experiment_budget",
            old_budget,
        )
        self.addCleanup(
            setattr,
            generation_handler,
            "strategy_handler_log",
            old_log,
        )
        self.addCleanup(setattr, generation_handler, "exec_dict", old_exec_dict)

        generation_handler.strategy_handler_log = io.StringIO()
        generation_handler.exec_dict = {}

        strategy_budget = ExperimentBudget(
            ExperimentConfig(strategy_budget=1, wall_clock_budget_seconds=10)
        )
        strategy_budget.try_reserve_strategy()
        strategy_budget.complete_strategy()

        clock = FakeClock()
        wall_clock_budget = ExperimentBudget(
            ExperimentConfig(strategy_budget=10, wall_clock_budget_seconds=5),
            monotonic=clock.monotonic,
        )
        clock.now = 5

        with mock.patch.object(
            generation_handler,
            "genetic_solve_one_generation_without_decoder",
            side_effect=AssertionError("generation must not run after exhaustion"),
        ), mock.patch("builtins.print"):
            for budget, expected_reason, completed in (
                (strategy_budget, "strategy_budget", 1),
                (wall_clock_budget, "wall_clock_budget", 0),
            ):
                with self.subTest(expected_reason=expected_reason):
                    generation_handler.experiment_budget = budget
                    request = FakeSocket()
                    handler = generation_handler.ProxyHandler.__new__(
                        generation_handler.ProxyHandler
                    )
                    handler.rfile = io.StringIO(
                        repr({"msg": "READY", "instance": "unit-test"})
                        + "\n"
                    )
                    handler.request = request

                    handler.handle()

                    self.assertEqual(len(request.sent), 1)
                    response = ast.literal_eval(request.sent[0].decode("ascii"))
                    self.assertEqual(response["msg"], "DONE")
                    self.assertEqual(response["reason"], expected_reason)
                    self.assertEqual(response["completed_strategies"], completed)

    def test_harness_skips_final_network_reset_after_generator_done(self):
        old_finish_flag = harness.test_finish_flag
        self.addCleanup(setattr, harness, "test_finish_flag", old_finish_flag)

        harness.test_finish_flag = False
        self.assertFalse(
            harness.should_reset_networks_after_strategy(
                FakeGenerationThread(alive=True),
                FakeWaitingQueue(size=0),
            )
        )

        harness.test_finish_flag = True
        self.assertFalse(
            harness.should_reset_networks_after_strategy(
                FakeGenerationThread(alive=False),
                FakeWaitingQueue(size=0),
            )
        )

    def test_harness_resets_when_next_strategy_is_already_queued(self):
        old_finish_flag = harness.test_finish_flag
        self.addCleanup(setattr, harness, "test_finish_flag", old_finish_flag)
        harness.test_finish_flag = True

        self.assertTrue(
            harness.should_reset_networks_after_strategy(
                FakeGenerationThread(alive=True),
                FakeWaitingQueue(size=1),
            )
        )

    def test_finished_strategy_always_resets_proxy_state(self):
        old_finish_flag = harness.test_finish_flag
        self.addCleanup(setattr, harness, "test_finish_flag", old_finish_flag)
        harness.test_finish_flag = True

        proxy_thread = mock.Mock()
        with mock.patch.object(harness, "reset_test_networks") as reset_networks:
            harness.reset_after_finished_strategy(
                [proxy_thread],
                [],
                object(),
                FakeGenerationThread(alive=False),
                FakeWaitingQueue(size=0),
            )

        proxy_thread.proxy_reset.assert_called_once_with()
        reset_networks.assert_not_called()

    def test_finished_strategy_resets_networks_when_more_work_is_queued(self):
        old_finish_flag = harness.test_finish_flag
        self.addCleanup(setattr, harness, "test_finish_flag", old_finish_flag)
        harness.test_finish_flag = True

        proxy_threads = [mock.Mock()]
        mininet_threads = [object()]
        args = object()
        with mock.patch.object(harness, "reset_test_networks") as reset_networks:
            harness.reset_after_finished_strategy(
                proxy_threads,
                mininet_threads,
                args,
                FakeGenerationThread(alive=True),
                FakeWaitingQueue(size=1),
            )

        proxy_threads[0].proxy_reset.assert_called_once_with()
        reset_networks.assert_called_once_with(mininet_threads, proxy_threads, args)

    def test_partial_single_controller_execution_clears_stale_results(self):
        ryu_queue = harness.ControllerResQueue("ryu")
        fl_queue = harness.ControllerResQueue("fl")
        ryu_queue.enqueue(FakeControllerResult())
        analyzer = harness.DifferenceAnalyzer([ryu_queue, fl_queue])
        analyzer.compare_list = ["stale"]

        difference, compare_list = harness.analyze_partial_execution(analyzer)

        self.assertFalse(difference)
        self.assertEqual(compare_list, [])
        self.assertEqual(ryu_queue.size(), 0)
        self.assertEqual(fl_queue.size(), 0)
        self.assertEqual(analyzer.compare_list, [])

    def test_done_message_stops_generator_client(self):
        old_finish_flag = harness.test_finish_flag
        self.addCleanup(setattr, harness, "test_finish_flag", old_finish_flag)
        harness.test_finish_flag = True
        sock = FakeSocket()
        reply_file = io.StringIO(repr({"msg": "DONE"}) + "\n")

        with mock.patch("builtins.print"):
            harness.connect_to_strategy_generator(
                0,
                ("127.0.0.1", 3333),
                1,
                sock,
                reply_file,
                threading.Event(),
            )

        self.assertFalse(harness.test_finish_flag)
        request = ast.literal_eval(sock.sent[0].decode("ascii"))
        self.assertEqual(request["msg"], "READY")

    def test_finish_flag_is_initialized_before_generator_thread_starts(self):
        main_source = inspect.getsource(harness.main)

        self.assertLess(
            main_source.index("test_finish_flag = True"),
            main_source.index("ofgenhandler.start()"),
        )

    def test_zero_settle_time_arms_strategy_before_network_start(self):
        events = []
        with mock.patch.object(
            harness,
            "exec_strategy_queue_put",
            side_effect=lambda queues, strategy: events.append(("arm", strategy)),
        ), mock.patch.object(
            harness,
            "start_strategy_networks",
            side_effect=lambda threads, started: events.append(("start", started)) or True,
        ):
            started = harness.start_strategy_networks_and_arm(
                "strategy", [], [], [], False, 0
            )

        self.assertEqual(started, (True, None))
        self.assertEqual(events, [("arm", "strategy"), ("start", False)])

    def test_positive_settle_time_starts_waits_then_arms_strategy(self):
        events = []
        with mock.patch.object(
            harness,
            "exec_strategy_queue_put",
            side_effect=lambda queues, strategy: events.append(("arm", strategy)),
        ), mock.patch.object(
            harness,
            "start_strategy_networks",
            side_effect=lambda threads, started: events.append(("start", started)) or True,
        ), mock.patch.object(
            harness,
            "wait_for_topology_ready",
            side_effect=lambda proxies, expected, timeout: events.append(
                ("ready", expected, timeout)
            ) or (True, {"ryu": expected}),
        ):
            started = harness.start_strategy_networks_and_arm(
                "strategy",
                [],
                [],
                [],
                False,
                7.5,
                topology_ready_timeout_seconds=11,
                expected_switches_per_controller=2,
                sleep=lambda seconds: events.append(("sleep", seconds)),
            )

        self.assertEqual(started, (True, None))
        self.assertEqual(
            events,
            [
                ("start", False),
                ("ready", 2, 11),
                ("sleep", 7.5),
                ("arm", "strategy"),
            ],
        )

    def test_topology_readiness_timeout_reports_controller_counts(self):
        events = []
        with mock.patch.object(
            harness,
            "start_strategy_networks",
            return_value=True,
        ), mock.patch.object(
            harness,
            "wait_for_topology_ready",
            return_value=(False, {"ryu": 2, "floodlight": 1}),
        ), mock.patch.object(
            harness,
            "exec_strategy_queue_put",
        ) as arm:
            started, error = harness.start_strategy_networks_and_arm(
                "strategy", [], [], [], False, 8, 15, 2, sleep=events.append
            )

        self.assertTrue(started)
        self.assertIn("topology readiness timed out", error)
        self.assertIn("'floodlight': 1", error)
        self.assertEqual(events, [])
        arm.assert_not_called()

    def test_post_settle_echo_control_injects_without_queueing_strategy(self):
        with mock.patch.object(
            harness,
            "start_strategy_networks",
            return_value=True,
        ), mock.patch.object(
            harness,
            "wait_for_topology_ready",
            return_value=(True, {"ryu": 2}),
        ), mock.patch.object(
            harness,
            "inject_post_settle_control",
            return_value=None,
        ) as inject, mock.patch.object(
            harness,
            "exec_strategy_queue_put",
        ) as arm:
            result = harness.start_strategy_networks_and_arm(
                "[0,of_echo_request,*,DUP,n=1]",
                [],
                [],
                [],
                False,
                8,
                15,
                2,
                "echo-request",
                20,
                sleep=lambda seconds: None,
            )

        self.assertEqual(result, (True, None))
        inject.assert_called_once_with(
            [],
            "[0,of_echo_request,*,DUP,n=1]",
            "echo-request",
            20,
        )
        arm.assert_not_called()

    def test_echo_control_rejects_a_mismatched_strategy(self):
        error = harness.inject_post_settle_control(
            [],
            "[0,of_packet_in,*,DUP,n=1]",
            "echo-request",
            20,
        )

        self.assertIn("requires an of_echo_request strategy", error)

    def test_result_wait_sleeps_and_returns_explicit_harness_failure(self):
        clock = FakeClock()

        result, finished = harness.wait_for_strategy_result(
            "strategy",
            NeverFinishedQueue(),
            timeout_seconds=0.03,
            poll_interval_seconds=0.01,
            monotonic=clock.monotonic,
            sleep=clock.sleep,
        )

        self.assertFalse(finished)
        self.assertFalse(result[0])
        self.assertIn("Harness failure: timed out", result[1])
        self.assertEqual(result[2], [])
        self.assertGreaterEqual(len(clock.sleeps), 3)
        self.assertTrue(all(seconds > 0 for seconds in clock.sleeps))

    def test_case_cleanup_gate_delays_next_generator_result(self):
        cleanup_done = mock.Mock()
        cleanup_done.wait.return_value = True

        finished, reason = harness.wait_for_case_cleanup(
            cleanup_done, timeout_seconds=7.5
        )

        self.assertTrue(finished)
        self.assertIsNone(reason)
        cleanup_done.wait.assert_called_once_with(7.5)

    def test_case_cleanup_gate_reports_timeout(self):
        cleanup_done = mock.Mock()
        cleanup_done.wait.return_value = False

        finished, reason = harness.wait_for_case_cleanup(
            cleanup_done, timeout_seconds=2.0
        )

        self.assertFalse(finished)
        self.assertIn("prior-case cleanup", reason)

    def test_strategy_queue_consumes_duplicate_strategy_results_once(self):
        queue = harness.StrategyQueue()
        strategy = "[0,of_hello,*,DUP,n=1]"
        queue.set_strategy_result(strategy, (False, "first", []))
        queue.set_strategy_result(strategy, (False, "second", []))

        self.assertEqual(queue.get_strategy_result(strategy)[1], "first")
        self.assertEqual(queue.get_strategy_result(strategy)[1], "second")
        self.assertEqual(
            queue.get_strategy_result(strategy),
            (False, "Not finish test", []),
        )

    def test_ofcapture_proxy_reset_clears_runtime_state(self):
        class StoppedLoop:
            def is_running(self):
                return False

        class Clearable:
            def __init__(self):
                self.cleared = 0

            def clear_runtime_state(self):
                self.cleared += 1

        ofcapture = harness.OFCaptureBase.__new__(harness.OFCaptureBase)
        ofcapture.event_loop = StoppedLoop()
        ofcapture.channel_manager = Clearable()
        ofcapture.switch_handler = Clearable()
        ofcapture.capture = Clearable()

        ofcapture.proxy_reset()

        self.assertEqual(ofcapture.channel_manager.cleared, 1)
        self.assertEqual(ofcapture.switch_handler.cleared, 1)
        self.assertEqual(ofcapture.capture.cleared, 1)


if __name__ == "__main__":
    unittest.main()
