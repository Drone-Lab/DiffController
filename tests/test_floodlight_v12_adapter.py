import asyncio
import json
import unittest
from pathlib import Path
from unittest import mock

from RestAPP import FloodlightRESTAPP
from RestAPP import MulReqForController
from RestAPP import collection_guard
from RestAPP.http_client import RESTRequestError


FIXTURE_DIR = Path(__file__).parent / "fixtures"


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return self.payload


class FakeChannel:
    def __init__(self):
        self.calls = []

    async def send_to_controller(self, *args):
        self.calls.append(args)
        return 0


class FakeHandler:
    controller_result_queue = object()


class FakeResultQueue:
    def __init__(self):
        self.items = []

    def enqueue(self, item):
        self.items.append(item)


def load_fixture(name):
    with (FIXTURE_DIR / name).open(encoding="utf-8") as fixture:
        return json.load(fixture)


class FloodlightV12ResponseTests(unittest.TestCase):
    def test_standard_switch_response_is_converted_to_legacy_ids(self):
        switches = load_fixture("floodlight_v1_2_switches.json")

        self.assertEqual(
            FloodlightRESTAPP.switch_ids_process(switches),
            [
                b"00:00:00:00:00:00:00:01",
                b"00:00:00:00:00:00:00:02",
            ],
        )
        self.assertEqual(
            MulReqForController.floodlight_switch_ids(switches),
            [
                "00:00:00:00:00:00:00:01",
                "00:00:00:00:00:00:00:02",
            ],
        )

    def test_port_desc_response_is_normalized_for_existing_comparison(self):
        ports = FloodlightRESTAPP.ports_process(
            load_fixture("floodlight_v1_2_port_desc.json")
        )

        self.assertEqual(
            ports[0],
            {
                "port_no": "1",
                "hw_addr": "00:00:00:00:01:01",
                "name": "s1-eth1",
                "state": "0",
                "config": "0",
            },
        )
        self.assertEqual(ports[1]["port_no"], "local")

    def test_standard_link_response_creates_independent_normalized_records(self):
        links = FloodlightRESTAPP.links_process(
            load_fixture("floodlight_v1_2_links.json")
        )

        self.assertEqual(
            links[0],
            {
                "LINK_SRC_SWITCH": "00:00:00:00:00:00:00:01",
                "LINK_SRC_PORT": 1,
                "LINK_DST_SWITCH": "00:00:00:00:00:00:00:02",
                "LINK_DST_PORT": 2,
            },
        )
        self.assertEqual(
            links[1]["LINK_SRC_SWITCH"],
            "00:00:00:00:00:00:00:03",
        )
        self.assertIsNot(links[0], links[1])

    def test_device_response_is_normalized_from_top_level_list(self):
        hosts = FloodlightRESTAPP.host_process(
            load_fixture("floodlight_v1_2_hosts.json")
        )

        self.assertEqual(
            hosts[0],
            {
                "HOST_IP": ["10.0.0.3"],
                "HOST_MAC": "00:00:00:00:00:03",
                "ATTACH_SWITCH": "00:00:00:00:00:00:00:02",
                "ATTACH_PORT": 1,
            },
        )
        self.assertEqual(
            len(hosts),
            1,
        )

    def test_live_flow_shape_is_converted_to_existing_schema(self):
        payload = load_fixture("floodlight_v1_2_flows.json")
        entries = FloodlightRESTAPP.stats_entries(payload, "flows", "flow")
        entries[0]["switch"] = b"00:00:00:00:00:00:00:01"

        flows = FloodlightRESTAPP.flow_process(entries)

        self.assertEqual(
            flows,
            [
                {
                    "SWITCH": b"00:00:00:00:00:00:00:01",
                    "TABLE ID": "0x0",
                    "PRIORITY": "0",
                    "MATCH": {},
                    "ACTIONS": {
                        "instruction_apply_actions": {
                            "actions": "output=controller"
                        }
                    },
                }
            ],
        )

    def test_group_desc_supports_standard_empty_and_non_empty_shapes(self):
        self.assertEqual(
            FloodlightRESTAPP.stats_entries(
                {"version": "OF_13", "groupDesc": []},
                "groupDesc",
                "group-desc",
            ),
            [],
        )
        payload = load_fixture("floodlight_v1_2_group_desc.json")
        switch = b"00:00:00:00:00:00:00:01"
        with mock.patch.object(
            FloodlightRESTAPP,
            "http_get",
            return_value=FakeResponse(payload),
        ) as request:
            entries = FloodlightRESTAPP.group_aggregation(
                [switch],
                FloodlightRESTAPP.switch_stats_url,
                FloodlightRESTAPP.headers,
            )

        groups = FloodlightRESTAPP.group_process(entries)

        request.assert_called_once_with(
            url=FloodlightRESTAPP.switch_stats_url
            + "00:00:00:00:00:00:00:01/group-desc/json",
            headers=FloodlightRESTAPP.headers,
        )
        self.assertEqual(groups[0]["SWITCH"], switch)
        self.assertEqual(groups[0]["GROUP ID"], "1")
        self.assertEqual(groups[0]["GROUP TYPE"], "ALL")
        self.assertEqual(groups[0]["BUCKETS"], payload["groupDesc"][0]["buckets"])

    def test_successful_meter_config_uses_v12_camel_case_fields(self):
        payload = load_fixture("floodlight_v1_2_meter_config.json")
        entries = FloodlightRESTAPP.stats_entries(
            payload, "meterConfig", "meter-config"
        )
        entries[0]["switch"] = b"00:00:00:00:00:00:00:01"

        meters = FloodlightRESTAPP.meter_process(entries)

        self.assertEqual(
            meters[0],
            {
                "SWITCH": b"00:00:00:00:00:00:00:01",
                "METER ID": "1",
                "METER FLAGS": "1",
                "METER BANDS": [
                    {"type": "DROP", "rate": "1000", "burstSize": "0"}
                ],
            },
        )

    def test_meter_error_marks_field_unsupported_without_skipping_snapshot(self):
        switch_id = "00:00:00:00:00:00:00:01"
        responses = {
            FloodlightRESTAPP.switch_url: [
                {"switchDPID": switch_id, "inetAddress": "/127.0.0.1:1"}
            ],
            FloodlightRESTAPP.switch_stats_url
            + switch_id
            + "/port-desc/json": load_fixture(
                "floodlight_v1_2_port_desc.json"
            ),
            FloodlightRESTAPP.link_url: [],
            FloodlightRESTAPP.host_url: [],
            FloodlightRESTAPP.switch_stats_url
            + switch_id
            + "/flow/json": {"flows": []},
            FloodlightRESTAPP.switch_stats_url
            + switch_id
            + "/group-desc/json": {"version": "OF_13", "groupDesc": []},
            FloodlightRESTAPP.switch_stats_url
            + switch_id
            + "/meter-config/json": load_fixture(
                "floodlight_v1_2_meter_error.json"
            ),
        }

        def mocked_get(url, **kwargs):
            if url == FloodlightRESTAPP.static_entry_url:
                raise RESTRequestError("HTTP 404")
            return FakeResponse(responses[url])

        async def exercise():
            info = FloodlightRESTAPP.FLInfo()
            channel = FakeChannel()
            loop = asyncio.get_running_loop()
            with mock.patch.object(
                FloodlightRESTAPP, "http_get", side_effect=mocked_get
            ), mock.patch.object(collection_guard.LOGGER, "exception"):
                scheduled = await info.getSwitchInfoBeforeExec(
                    loop,
                    channel,
                    b"data",
                    object(),
                    info,
                    FakeHandler(),
                )
                if scheduled is not None:
                    await scheduled
                await info.getSwitchInfoAfterExec()
                result_queue = FakeResultQueue()
                compared = await info.compare_before_and_after(result_queue)
            return info, channel, result_queue, compared

        info, channel, result_queue, compared = asyncio.run(exercise())

        self.assertIsNone(compared)
        self.assertEqual(info.controller_result.collection_status, "available")
        self.assertFalse(info.controller_result.comparison_skipped)
        self.assertEqual(info.controller_result.collection_errors, [])
        self.assertEqual(info.controller_result.meter_length_change[0], "unsupported")
        self.assertEqual(
            info.controller_result.flow_length_in_storage_change[0],
            "unsupported",
        )
        self.assertEqual(
            info.controller_result.group_length_in_storage_change[0],
            "unsupported",
        )
        self.assertEqual(len(channel.calls), 1)
        self.assertEqual(result_queue.items, [info.controller_result])

    def test_collector_uses_standard_switch_and_port_desc_routes(self):
        switches = load_fixture("floodlight_v1_2_switches.json")
        port_desc = load_fixture("floodlight_v1_2_port_desc.json")
        responses = {
            FloodlightRESTAPP.switch_url: switches,
            FloodlightRESTAPP.switch_stats_url
            + "00:00:00:00:00:00:00:01/port-desc/json": port_desc,
            FloodlightRESTAPP.switch_stats_url
            + "00:00:00:00:00:00:00:02/port-desc/json": {
                "version": "OF_13",
                "portDesc": [],
            },
        }

        def mocked_get(url, **kwargs):
            return FakeResponse(responses[url])

        with mock.patch.object(
            FloodlightRESTAPP, "http_get", side_effect=mocked_get
        ) as request:
            switch_ids, ports = FloodlightRESTAPP.collect_switches_and_ports()

        self.assertEqual(len(switch_ids), 2)
        self.assertEqual(len(ports), 2)
        requested_urls = [call.kwargs["url"] for call in request.call_args_list]
        self.assertEqual(requested_urls[0], FloodlightRESTAPP.switch_url)
        self.assertTrue(all("/wm/statics/" not in url for url in requested_urls))
        self.assertEqual(
            requested_urls[1:],
            [
                FloodlightRESTAPP.switch_stats_url
                + "00:00:00:00:00:00:00:01/port-desc/json",
                FloodlightRESTAPP.switch_stats_url
                + "00:00:00:00:00:00:00:02/port-desc/json",
            ],
        )

    def test_adapter_routes_are_upstream_floodlight_v12_routes(self):
        self.assertTrue(
            FloodlightRESTAPP.switch_url.endswith(
                "/wm/core/controller/switches/json"
            )
        )
        self.assertTrue(
            FloodlightRESTAPP.link_url.endswith("/wm/topology/links/json")
        )
        self.assertNotIn("/wm/statics/", FloodlightRESTAPP.switch_url)
        self.assertNotIn("/wm/statics/", MulReqForController.fl_switch_url)

    def test_static_endpoint_failure_is_not_converted_to_empty_snapshot(self):
        with mock.patch.object(
            FloodlightRESTAPP,
            "http_get",
            side_effect=RESTRequestError("HTTP 404"),
        ) as request:
            with self.assertRaises(RESTRequestError):
                FloodlightRESTAPP.static_flow_aggregation(
                    [b"00:00:00:00:00:00:00:01"],
                    FloodlightRESTAPP.static_entry_url,
                    FloodlightRESTAPP.headers,
                )

        request.assert_called_once_with(
            url=FloodlightRESTAPP.static_entry_url,
            headers=FloodlightRESTAPP.headers,
            check_status=True,
        )


if __name__ == "__main__":
    unittest.main()
