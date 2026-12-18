"""Failure containment and event-loop scheduling for REST collectors."""

import asyncio
import functools
import logging


LOGGER = logging.getLogger(__name__)
COMPARISON_FIELDS = (
    "switch_change",
    "port_change",
    "link_change",
    "host_change",
    "flow_length_change",
    "group_length_change",
    "meter_length_change",
    "flow_length_in_storage_change",
    "group_length_in_storage_change",
    "meter_length_in_storage_change",
    "switches_change",
)


def _clear_snapshot(instance, suffix):
    for name, value in vars(instance).items():
        if name.endswith(suffix) and isinstance(value, (list, dict, set)):
            value.clear()


def _begin_collection(instance):
    result = instance.controller_result
    result.collection_status = "available"
    result.collection_errors = []
    if hasattr(result, "clear_observability_limits"):
        result.clear_observability_limits()
    if hasattr(instance, "_observability_limits"):
        instance._observability_limits = {}
    result.comparison_skipped = False
    for field in COMPARISON_FIELDS:
        setattr(result, field, ("unchange", "", ""))


def _record_failure(instance, phase, error):
    setattr(instance, "_{}_collection_available".format(phase), False)
    result = instance.controller_result
    result.collection_status = "unavailable"
    result.collection_errors.append(
        "{}: {}: {}".format(phase, type(error).__name__, error)
    )


def schedule_controller_send(
    loop, channel, data, strategy, switch_handler, controller_info
):
    """Schedule a controller send on its owning loop from any thread."""

    coroutine = channel.send_to_controller(
        data,
        strategy,
        switch_handler,
        controller_info,
        switch_handler.controller_result_queue,
    )
    try:
        running_loop = asyncio.get_running_loop()
    except RuntimeError:
        running_loop = None

    if running_loop is loop:
        return loop.create_task(coroutine)
    return asyncio.run_coroutine_threadsafe(coroutine, loop)


def guard_before_collection(function):
    """Continue the test case even when its pre-execution snapshot fails."""

    @functools.wraps(function)
    async def guarded(
        self, loop, channel, data, strategy, controller_info, switch_handler
    ):
        _begin_collection(self)
        self._before_collection_available = True
        _clear_snapshot(self, "_before_test")
        try:
            return await function(
                self,
                loop,
                channel,
                data,
                strategy,
                controller_info,
                switch_handler,
            )
        except Exception as error:
            _record_failure(self, "before", error)
            LOGGER.exception(
                "%s pre-execution REST collection failed",
                self.controller_result.controller_type,
            )
            return schedule_controller_send(
                loop,
                channel,
                data,
                strategy,
                switch_handler,
                controller_info,
            )

    return guarded


def guard_after_collection(function):
    """Contain post-execution snapshot failures so comparison can finish."""

    @functools.wraps(function)
    async def guarded(self, *args, **kwargs):
        self._after_collection_available = True
        _clear_snapshot(self, "_after_test")
        try:
            return await function(self, *args, **kwargs)
        except Exception as error:
            _record_failure(self, "after", error)
            LOGGER.exception(
                "%s post-execution REST collection failed",
                self.controller_result.controller_type,
            )
            return False

    return guarded


def guard_comparison(function):
    """Skip field comparison when either REST snapshot is unavailable."""

    @functools.wraps(function)
    async def guarded(self, result_queue, *args, **kwargs):
        unavailable_phases = [
            phase
            for phase in ("before", "after")
            if getattr(self, "_{}_collection_available".format(phase), True)
            is False
        ]
        if unavailable_phases:
            result = self.controller_result
            result.collection_status = "unavailable"
            result.comparison_skipped = True
            unavailable = (
                "unavailable",
                ",".join(unavailable_phases),
                tuple(result.collection_errors),
            )
            for field in COMPARISON_FIELDS:
                setattr(result, field, unavailable)
            result_queue.enqueue(result)
            result.to_str()
            return False

        return await function(self, result_queue, *args, **kwargs)

    return guarded
