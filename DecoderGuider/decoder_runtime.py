"""Runtime helpers shared by Decoder Guider adapters."""

import asyncio
import inspect
import threading


def run_awaitable_sync(value):
    """Return a plain result from sync or async adapter helper values."""

    if not inspect.isawaitable(value):
        return value

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(value)

    result_box = {}

    def runner():
        try:
            result_box["result"] = asyncio.run(value)
        except BaseException as exception:
            result_box["exception"] = exception

    thread = threading.Thread(
        target=runner, name="decoder-runtime-worker", daemon=False
    )
    thread.start()
    thread.join()

    if "exception" in result_box:
        raise result_box["exception"]
    return result_box.get("result")


def run_action_switch_case(channel, strategy, data, processed_data):
    """Run Channel.action_switch_case from synchronous Decoder parsers."""

    return run_awaitable_sync(
        channel.action_switch_case(strategy, data, processed_data)
    )
