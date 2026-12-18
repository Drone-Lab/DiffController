import sys
import asyncio
import types
import unittest
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
DECODER_DIR = PROJECT_DIR / "DecoderGuider"
sys.path.insert(0, str(PROJECT_DIR))
sys.path.insert(0, str(DECODER_DIR))

import floodlight_parser  # noqa: E402
import odl_parser  # noqa: E402
import onos_parser  # noqa: E402
import ryu_parser  # noqa: E402
from OpenFlowProxy.proxy import parse_generated_mapping  # noqa: E402


ADAPTERS = (ryu_parser, floodlight_parser, onos_parser, odl_parser)


class PacketLayer:
    def __init__(self, payload):
        self.payload = payload


class RawOpenFlowPayload:
    def __init__(self, data):
        self.data = data

    def __bytes__(self):
        return self.data


class AsyncChannel:
    async def action_switch_case(self, strategy, data, processed_data):
        await asyncio.sleep(0)
        return processed_data


class DecoderParsingSafetyTests(unittest.TestCase):
    def test_generated_build_mapping_with_embedded_double_quote_is_not_json(self):
        generated_value = "{'xid': '0x1', 'data': 'quoted\"payload'}"

        self.assertEqual(
            parse_generated_mapping(generated_value),
            {'xid': '0x1', 'data': 'quoted"payload'},
        )

    def test_generated_port_desc_hw_addr_mod_strategy_reaches_ryu_decoder(self):
        strategy = (
            "[0,of_port_desc_stats_reply,*,"
            "MOD,field=(entries.port_desc.hw_addr)&"
            "val=([145, 3, 203, 151, 220, 215])]"
        )

        result = ryu_parser.ryu_decoder_parsered_result(
            str(DECODER_DIR / "of13_sequence.pcap"),
            strategy,
        )

        self.assertIn(result[0], ("succeed", "fail"))
        self.assertEqual(len(result), 5)

    def test_generated_flow_stats_add_strategy_reaches_ryu_decoder(self):
        strategy = (
            "[0,of_flow_stats_reply,*,"
            "ADD,field=(entries.flow_stats_entry)&val=({'table_id': 0, "
            "'duration_sec': 0, 'duration_nsec': 0, 'priority': '0x15f9', "
            "'idle_timeout': '0x6e6d', 'hard_timeout': '0xfbe', "
            "'flags': '0xccba', 'cookie': '0x40acc27e', "
            "'packet_count': '0xe9836a77f73a29b', "
            "'byte_count': '0xdb6d7c8e3a6cc9d6', "
            "'match': [{'in_port': '0x1b04c825'}, "
            "{'in_phy_port': '0x2c5295a0'}, {'ip_proto': '0x3c'}, "
            "{'eth_src': [142, 140, 73, 151, 166, 54]}, "
            "{'eth_type': '0x737'}], 'instructions': []})|"
            "MOD,field=(length)&val=(0x7682)]"
        )

        result = ryu_parser.ryu_decoder_parsered_result(
            str(DECODER_DIR / "of13_sequence.pcap"),
            strategy,
        )

        self.assertIn(result[0], ("succeed", "fail"))
        self.assertEqual(len(result), 5)

    def test_zero_truncated_and_short_lengths_do_not_recurse(self):
        malformed_frames = (
            b"\x04\x01\x00\x00payload",
            b"\x04\x01\x00\x10data",
            b"\x04\x01\x00",
        )
        for adapter in ADAPTERS:
            for frame in malformed_frames:
                with self.subTest(adapter=adapter.__name__, frame=frame):
                    output = []
                    adapter.data_split(frame, output)
                    self.assertEqual(output, [frame])

    def test_coalesced_valid_frames_are_split_in_order(self):
        first = b"\x04\x00\x00\x08\x00\x00\x00\x01"
        second = b"\x04\x02\x00\x08\x00\x00\x00\x02"
        for adapter in ADAPTERS:
            with self.subTest(adapter=adapter.__name__):
                output = []
                adapter.data_split(first + second, output)
                self.assertEqual(output, [first, second])

    def test_async_action_switch_case_is_resolved_inside_decoder_parsers(self):
        raw = b"\x04\x00\x00\x08\x00\x00\x00\x01"
        packet = PacketLayer(PacketLayer(PacketLayer(RawOpenFlowPayload(raw))))
        strategy = types.SimpleNamespace(pkt_type="of_hello")

        async def run_in_existing_loop(adapter):
            return adapter.packet_list_process(AsyncChannel(), strategy, [packet])

        for adapter in ADAPTERS:
            with self.subTest(adapter=adapter.__name__):
                result = asyncio.run(run_in_existing_loop(adapter))
                self.assertEqual(result, [raw])


if __name__ == "__main__":
    unittest.main()
