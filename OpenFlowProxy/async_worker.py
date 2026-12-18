"""Short-lived asyncio workers for blocking controller REST collection."""

import asyncio
import logging
import threading


LOGGER = logging.getLogger(__name__)


def run_coroutine_in_thread(coroutine, name="controller-rest-worker"):
    """Run one coroutine in a finite worker thread and close its event loop."""

    def runner():
        try:
            asyncio.run(coroutine)
        except Exception:
            LOGGER.exception("async worker %s failed", name)

    thread = threading.Thread(target=runner, name=name, daemon=False)
    thread.start()
    return thread


async def collect_and_compare(controller_info, controller_result, mark_complete):
    """Collect the after snapshot before comparing and marking completion."""

    await controller_info.getSwitchInfoAfterExec()
    await controller_info.compare_before_and_after(controller_result)
    await mark_complete(controller_info)
