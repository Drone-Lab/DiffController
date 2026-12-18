import unittest
import asyncio
import types
from unittest import mock

from OpenFlowProxy import proxy
from OpenFlowProxy.proxy import (
    Channel,
    ChannelManager,
    OpenFlowStreamBuffer,
    SwitchHandler,
    build_legal_echo_request,
    openflow_type_name,
    split_openflow_messages,
)


def frame(message_type=0, length=8, xid=1):
    return bytes((4, message_type)) + length.to_bytes(2, "big") + xid.to_bytes(4, "big")


async def mockable_async_noop(*args, **kwargs):
    return None


class ProxyParsingSafetyTests(unittest.TestCase):
    def test_unknown_message_type_has_no_mapping(self):
        self.assertIsNone(openflow_type_name(30))
        self.assertIsNone(openflow_type_name(255))
        self.assertIsNone(openflow_type_name("1"))
        self.assertEqual(openflow_type_name(0), "of_hello")

    def test_zero_or_short_length_does_not_recurse(self):
        zero_length = frame(length=0)
        short_length = frame(length=4)

        self.assertEqual(split_openflow_messages(zero_length), [zero_length])
        self.assertEqual(split_openflow_messages(short_length), [short_length])

    def test_coalesced_frames_are_split_in_order(self):
        first = frame(message_type=0, xid=1)
        second = frame(message_type=2, xid=2)

        self.assertEqual(split_openflow_messages(first + second), [first, second])

    def test_stream_buffer_reassembles_fragmented_frame(self):
        message = frame(message_type=19, length=32, xid=7) + bytes(range(24))
        stream = OpenFlowStreamBuffer()

        self.assertEqual(stream.feed(message[:5]), [])
        self.assertEqual(stream.feed(message[5:17]), [])
        self.assertEqual(stream.feed(message[17:]), [message])
        self.assertEqual(stream.discard_incomplete(), b"")

    def test_stream_buffer_preserves_coalesced_frames_after_fragment(self):
        first = frame(message_type=0, xid=1)
        second = frame(message_type=2, length=12, xid=2) + b"data"
        stream = OpenFlowStreamBuffer()

        self.assertEqual(stream.feed(first[:3]), [])
        self.assertEqual(stream.feed(first[3:] + second), [first, second])

    def test_stream_buffer_discards_truncated_frame_at_eof(self):
        truncated = bytes((4, 19, 0, 32, 0, 0, 0, 1, 9, 8, 7))
        stream = OpenFlowStreamBuffer()

        self.assertEqual(stream.feed(truncated), [])
        self.assertEqual(stream.discard_incomplete(), truncated)
        self.assertEqual(stream.discard_incomplete(), b"")

    def test_legal_echo_request_is_fixed_valid_openflow13(self):
        message = build_legal_echo_request()

        self.assertEqual(message[0], 4)
        self.assertEqual(message[1], 2)
        self.assertEqual(int.from_bytes(message[2:4], "big"), len(message))
        self.assertEqual(int.from_bytes(message[4:8], "big"), 0x54445343)
        self.assertEqual(message[8:], b"TDSC-WP1-NEGATIVE-CONTROL")

    def test_switch_injection_uses_requested_open_datapath_channel(self):
        async def run_test():
            handler = SwitchHandler.__new__(SwitchHandler)
            handler.loop = asyncio.get_running_loop()
            handler.port_to_dpid_mapper = {1001: 1, 1002: 2}
            channel_one = types.SimpleNamespace(is_closing=lambda: False)
            channel_two = types.SimpleNamespace(is_closing=lambda: False)
            handler.channels = {
                ("127.0.0.1", 1001): channel_one,
                ("127.0.0.1", 1002): channel_two,
            }
            handler.pending_injection = None

            async def complete_after_dispatch(*args):
                handler.loop.call_soon(handler._complete_pending_injection)

            handler.data_process = mock.AsyncMock(side_effect=complete_after_dispatch)
            old_flag = proxy.same_message_process_flag
            proxy.same_message_process_flag = True
            try:
                data = build_legal_echo_request()
                await handler.inject_switch_message(
                    1,
                    data,
                    "[0,of_echo_request,*,DUP,n=1]",
                    1,
                )
            finally:
                proxy.same_message_process_flag = old_flag

            handler.data_process.assert_awaited_once_with(
                data,
                channel_one,
                mock.ANY,
                ("127.0.0.1", 1001),
            )

    def test_switch_injection_waits_for_comparison_completion(self):
        async def run_test():
            handler = SwitchHandler.__new__(SwitchHandler)
            handler.loop = asyncio.get_running_loop()
            handler.port_to_dpid_mapper = {1001: 1}
            channel = types.SimpleNamespace(is_closing=lambda: False)
            handler.channels = {("127.0.0.1", 1001): channel}
            handler.pending_injection = None
            handler.data_process = mock.AsyncMock()
            old_flag = proxy.same_message_process_flag
            proxy.same_message_process_flag = True
            try:
                task = asyncio.create_task(
                    handler.inject_switch_message(
                        1,
                        build_legal_echo_request(),
                        "[0,of_echo_request,*,DUP,n=1]",
                        1,
                    )
                )
                await asyncio.sleep(0)
                self.assertFalse(task.done())
                handler.notify_injection_complete()
                await task
            finally:
                proxy.same_message_process_flag = old_flag

        asyncio.run(run_test())

        asyncio.run(run_test())

    def test_truncated_frame_is_preserved_for_downstream_validation(self):
        truncated = bytes((4, 0, 0, 16, 0, 0, 0, 1))

        self.assertEqual(split_openflow_messages(truncated), [truncated])

    def test_switch_data_process_ignores_short_frame_without_task_exception(self):
        handler = SwitchHandler.__new__(SwitchHandler)
        handler.logger = types.SimpleNamespace(warning=lambda *args, **kwargs: None)
        handler.controller_result_queue = object()

        class FakeChannel:
            async def send_to_controller(self, *args):
                raise AssertionError("short frames must not be sent")

        asyncio.run(
            handler.data_process(
                b"\x04\x00\x00",
                FakeChannel(),
                types.SimpleNamespace(pkt_type="of_hello"),
                ("127.0.0.1", 1),
            )
        )

    def test_channel_send_to_controller_contains_wrong_version_protocol_error(self):
        channel = Channel(
            queue=None,
            c2s_list=[],
            s2c_list=[],
            port_to_dpid_mapper={1: 0},
            peername=("127.0.0.1", 1),
        )
        channel.logger = types.SimpleNamespace(
            warning=lambda *args, **kwargs: None,
            debug=lambda *args, **kwargs: None,
        )
        channel._put_queue_all = mockable_async_noop
        channel.controller_writer = types.SimpleNamespace(
            get_extra_info=lambda name: ("127.0.0.1", 16653),
            is_closing=lambda: False,
        )
        channel.switch_writer = types.SimpleNamespace(
            get_extra_info=lambda name: ("127.0.0.1", 1),
            is_closing=lambda: False,
        )
        channel._switch_handler = object()
        channel._controller_handler = object()

        result = asyncio.run(
            channel.send_to_controller(
                b"\x00\x06\x00\x08\x00\x00\x00\x01",
                types.SimpleNamespace(action=""),
                None,
                None,
            )
        )

        self.assertEqual(result, -1)

    def test_channel_manager_clear_runtime_state_releases_capture_buffers(self):
        loop = asyncio.new_event_loop()
        self.addCleanup(loop.close)
        asyncio.set_event_loop(loop)
        self.addCleanup(asyncio.set_event_loop, None)

        manager = ChannelManager.__new__(ChannelManager)
        manager.q_all = asyncio.Queue()
        manager.q_all.put_nowait(object())
        manager.c2s_list = [{"type": "packet_out"}]
        manager.s2c_list = [{"type": "packet_in"}]
        manager.port_to_dpid_mapper = {1: 1}

        manager.clear_runtime_state()

        self.assertEqual(manager.c2s_list, [])
        self.assertEqual(manager.s2c_list, [])
        self.assertEqual(manager.port_to_dpid_mapper, {})
        self.assertTrue(manager.q_all.empty())

    def test_switch_handler_clear_runtime_state_releases_stale_channels(self):
        class Pending:
            def __init__(self):
                self.cancelled = False

            def done(self):
                return False

            def cancel(self):
                self.cancelled = True

        pending = Pending()
        handler = SwitchHandler.__new__(SwitchHandler)
        handler.switches = {("127.0.0.1", 1001)}
        handler.disconnected_switches = [("127.0.0.1", 1001)]
        handler.port_to_dpid_mapper = {1001: 1}
        handler.channels = {("127.0.0.1", 1001): object()}
        handler.pending_injection = pending
        handler.strategy_processing_started = True

        handler.clear_runtime_state()

        self.assertEqual(handler.switches, set())
        self.assertEqual(handler.disconnected_switches, [])
        self.assertEqual(handler.port_to_dpid_mapper, {})
        self.assertEqual(handler.channels, {})
        self.assertIsNone(handler.pending_injection)
        self.assertTrue(pending.cancelled)
        self.assertFalse(handler.strategy_processing_started)


if __name__ == "__main__":
    unittest.main()
