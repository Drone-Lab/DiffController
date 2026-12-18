import asyncio
import ast
import unittest
import warnings
from pathlib import Path
from unittest import mock

from OpenFlowProxy import async_worker


class AsyncWorkerTests(unittest.TestCase):
    def test_workers_finish_and_close_their_event_loops(self):
        loops = []

        async def record_loop():
            loops.append(asyncio.get_running_loop())

        threads = [
            async_worker.run_coroutine_in_thread(
                record_loop(), name="test-rest-worker-{}".format(index)
            )
            for index in range(20)
        ]
        for thread in threads:
            thread.join(timeout=1)

        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(len(loops), 20)
        self.assertTrue(all(loop.is_closed() for loop in loops))

    def test_worker_exception_does_not_leave_thread_running(self):
        async def fail():
            raise RuntimeError("collection failed")

        with mock.patch.object(async_worker.LOGGER, "exception") as log:
            thread = async_worker.run_coroutine_in_thread(fail())
            thread.join(timeout=1)

        self.assertFalse(thread.is_alive())
        log.assert_called_once()

    def test_after_collection_is_ordered_before_compare_and_completion(self):
        events = []

        class ControllerInfo:
            async def getSwitchInfoAfterExec(self):
                events.append("after")

            async def compare_before_and_after(self, result):
                events.append(("compare", result))

        async def mark_complete(info):
            events.append(("complete", info))

        info = ControllerInfo()
        asyncio.run(
            async_worker.collect_and_compare(info, "result-queue", mark_complete)
        )

        self.assertEqual(
            events,
            ["after", ("compare", "result-queue"), ("complete", info)],
        )

    def test_proxy_does_not_create_persistent_worker_event_loops(self):
        proxy_path = Path(__file__).resolve().parents[1] / "OpenFlowProxy" / "proxy.py"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            tree = ast.parse(proxy_path.read_text(encoding="utf-8"))
        forbidden_calls = {
            "new_event_loop",
            "run_coroutine_threadsafe",
            "run_forever",
        }
        calls = {
            node.func.attr
            for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        }
        helper_calls = {
            node.func.id
            for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        }

        self.assertTrue(forbidden_calls.isdisjoint(calls))
        self.assertIn("run_coroutine_in_thread", helper_calls)


if __name__ == "__main__":
    unittest.main()
