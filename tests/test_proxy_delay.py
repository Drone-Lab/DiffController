import asyncio
import ast
import types
import unittest
import warnings
from pathlib import Path
from unittest import mock

from OpenFlowProxy.proxy import (
    ACTION_TIMEOUT_SECONDS,
    CAPTURE_QUEUE_MAXSIZE,
    Channel,
    ChannelManager,
    DELAY_ACTION_LIMITER,
    DELAY_RATE_WINDOW_SECONDS,
    DelayActionLimiter,
    MAX_DELAY_STARTS_PER_WINDOW,
    MAX_PENDING_DELAY_ACTIONS,
)


IMPORT_EVENT_LOOP = asyncio.get_event_loop()


class FakeLogger:
    def debug(self, *args, **kwargs):
        pass


class ProxyDelayTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        if not IMPORT_EVENT_LOOP.is_closed():
            IMPORT_EVENT_LOOP.close()

    def test_delay_action_uses_asyncio_sleep_and_preserves_data(self):
        channel = types.SimpleNamespace(logger=FakeLogger())
        strategy = types.SimpleNamespace(action="DELAY,s=7")
        sleep = mock.AsyncMock()

        with mock.patch("OpenFlowProxy.proxy.asyncio.sleep", sleep):
            result = asyncio.run(
                Channel.action_switch_case(channel, strategy, b"message", b"message")
            )

        self.assertEqual(result, b"message")
        sleep.assert_awaited_once_with(7)

    def test_delay_limiter_bounds_concurrent_actions_across_channels(self):
        async def exercise():
            limiter = DelayActionLimiter(
                max_pending=2,
                max_starts=100,
                window_seconds=1,
            )
            release = asyncio.Event()
            active = 0
            peak = 0

            async def worker():
                nonlocal active, peak
                state = await limiter.acquire()
                try:
                    active += 1
                    peak = max(peak, active)
                    await release.wait()
                finally:
                    active -= 1
                    limiter.release(state)

            tasks = [asyncio.create_task(worker()) for _ in range(5)]
            await asyncio.sleep(0)
            self.assertEqual(active, 2)
            release.set()
            await asyncio.gather(*tasks)
            self.assertEqual(peak, 2)

        asyncio.run(exercise())

    def test_delay_limiter_queues_starts_above_window_rate(self):
        async def exercise():
            limiter = DelayActionLimiter(
                max_pending=3,
                max_starts=2,
                window_seconds=0.05,
            )
            started = []

            async def worker():
                state = await limiter.acquire()
                try:
                    started.append(asyncio.get_running_loop().time())
                finally:
                    limiter.release(state)

            tasks = [asyncio.create_task(worker()) for _ in range(3)]
            await asyncio.sleep(0)
            self.assertEqual(len(started), 2)
            await asyncio.gather(*tasks)
            self.assertEqual(len(started), 3)
            self.assertGreaterEqual(started[2] - started[0], 0.045)

        asyncio.run(exercise())

    def test_delay_action_releases_limiter_after_sleep_exception(self):
        async def exercise():
            channel = types.SimpleNamespace(logger=FakeLogger())
            strategy = types.SimpleNamespace(action="DELAY,s=1")
            limiter = DelayActionLimiter(
                max_pending=1,
                max_starts=10,
                window_seconds=1,
            )
            sleep = mock.AsyncMock(side_effect=[RuntimeError("failed"), None])

            with mock.patch("OpenFlowProxy.proxy.DELAY_ACTION_LIMITER", limiter), mock.patch(
                "OpenFlowProxy.proxy.asyncio.sleep", sleep
            ):
                with self.assertRaisesRegex(RuntimeError, "failed"):
                    await Channel.action_switch_case(
                        channel, strategy, b"first", b"first"
                    )
                result = await asyncio.wait_for(
                    Channel.action_switch_case(
                        channel, strategy, b"second", b"second"
                    ),
                    timeout=0.1,
                )
            self.assertEqual(result, b"second")

        asyncio.run(exercise())

    def test_delay_limiter_can_be_reused_by_sequential_event_loops(self):
        limiter = DelayActionLimiter(
            max_pending=1,
            max_starts=1,
            window_seconds=0.01,
        )

        async def acquire_once():
            state = await limiter.acquire()
            limiter.release(state)

        asyncio.run(acquire_once())
        asyncio.run(acquire_once())

    def test_proxy_has_no_blocking_sleep_calls(self):
        proxy_path = Path(__file__).resolve().parents[1] / "OpenFlowProxy" / "proxy.py"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            tree = ast.parse(proxy_path.read_text(encoding="utf-8"))
        blocking_calls = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "time"
            and node.func.attr == "sleep"
        ]

        self.assertEqual(blocking_calls, [])

    def test_delay_action_rejects_values_outside_isolated_test_range(self):
        channel = types.SimpleNamespace(logger=FakeLogger())
        for seconds in (-1, 20):
            strategy = types.SimpleNamespace(action="DELAY,s={}".format(seconds))
            with self.subTest(seconds=seconds), self.assertRaises(ValueError):
                asyncio.run(
                        Channel.action_switch_case(channel, strategy, b"message", b"message")
                )

    def test_delay_action_accepts_zero_and_nineteen_second_boundaries(self):
        async def exercise():
            channel = types.SimpleNamespace(logger=FakeLogger())
            sleep = mock.AsyncMock()
            with mock.patch("OpenFlowProxy.proxy.asyncio.sleep", sleep):
                for seconds in (0, 19):
                    strategy = types.SimpleNamespace(
                        action="DELAY,s={}".format(seconds)
                    )
                    result = await Channel.action_switch_case(
                        channel, strategy, b"message", b"message"
                    )
                    self.assertEqual(result, b"message")
            self.assertEqual(
                sleep.await_args_list,
                [mock.call(0), mock.call(19)],
            )

        asyncio.run(exercise())

    def test_channel_manager_uses_bounded_capture_queue(self):
        loop = asyncio.new_event_loop()
        self.addCleanup(loop.close)
        manager = ChannelManager(
            loop,
            controller_ip="127.0.0.1",
            controller_port=1,
            logger_name="test",
            controller_type="test",
        )
        self.assertEqual(manager.q_all.maxsize, CAPTURE_QUEUE_MAXSIZE)
        self.assertGreater(ACTION_TIMEOUT_SECONDS, 19)

    def test_delay_limits_are_explicit_and_separate_from_capture_queue(self):
        self.assertEqual(DELAY_ACTION_LIMITER.max_pending, MAX_PENDING_DELAY_ACTIONS)
        self.assertEqual(
            DELAY_ACTION_LIMITER.max_starts, MAX_DELAY_STARTS_PER_WINDOW
        )
        self.assertEqual(
            DELAY_ACTION_LIMITER.window_seconds, DELAY_RATE_WINDOW_SECONDS
        )
        self.assertLess(MAX_PENDING_DELAY_ACTIONS, CAPTURE_QUEUE_MAXSIZE)


if __name__ == "__main__":
    unittest.main()
