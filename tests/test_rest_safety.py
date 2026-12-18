import asyncio
import copy
import threading
import unittest
from unittest import mock

import requests

from DifferenceAnalyzer.DifferenceAnalyzer import DifferenceAnalyzer
from RestAPP import FloodlightRESTAPP
from RestAPP import MulReqForController
from RestAPP import ODLRESTAPP
from RestAPP import OnosRESTAPP
from RestAPP import RyuRESTAPP
from RestAPP import collection_guard
from RestAPP.collection_guard import schedule_controller_send
from RestAPP.ControllerResult import ControllerResult
from RestAPP.http_client import RESTRequestError, get
from RestAPP.listcompare import infodifferdict, infodifferlist, similaritycal


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code

    def json(self):
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError("status {}".format(self.status_code))


class FakeHandler:
    controller_result_queue = object()


class FakeChannel:
    def __init__(self):
        self.calls = []

    async def send_to_controller(self, *args):
        self.calls.append(args)
        return 0


class FakeResultQueue:
    def __init__(self):
        self.items = []

    def enqueue(self, item):
        self.items.append(item)


class HTTPClientTests(unittest.TestCase):
    @mock.patch.dict(
        "os.environ",
        {
            "DIFFCONTROLLER_REST_CONNECT_TIMEOUT": "1.25",
            "DIFFCONTROLLER_REST_READ_TIMEOUT": "7.5",
        },
        clear=False,
    )
    @mock.patch("RestAPP.http_client.requests.request")
    def test_get_passes_configured_connect_and_read_timeout(self, request):
        response = FakeResponse({"ok": True})
        request.return_value = response

        self.assertIs(get("http://controller/status"), response)

        request.assert_called_once_with(
            "GET",
            url="http://controller/status",
            timeout=(1.25, 7.5),
        )

    @mock.patch("RestAPP.http_client.requests.request")
    def test_transport_failure_is_wrapped(self, request):
        request.side_effect = requests.Timeout("read timed out")

        with self.assertRaises(RESTRequestError):
            get("http://controller/status")

    @mock.patch("RestAPP.http_client.requests.request")
    def test_http_error_response_is_available_unless_status_check_requested(
        self, request
    ):
        response = FakeResponse({"error": True}, status_code=500)
        request.return_value = response

        self.assertIs(get("http://controller/status"), response)
        with self.assertRaises(RESTRequestError):
            get("http://controller/status", check_status=True)


class CollectionGuardTests(unittest.TestCase):
    def test_all_collectors_continue_after_rest_failure(self):
        modules_and_infos = (
            (RyuRESTAPP, RyuRESTAPP.RyuInfo()),
            (FloodlightRESTAPP, FloodlightRESTAPP.FLInfo()),
            (OnosRESTAPP, OnosRESTAPP.OnosInfo()),
            (ODLRESTAPP, ODLRESTAPP.ODLInfo()),
        )

        async def exercise(module, info):
            info.switch_list_before_test.append("stale")
            channel = FakeChannel()
            loop = asyncio.get_running_loop()
            with mock.patch.object(
                module,
                "http_get",
                side_effect=RESTRequestError("controller unavailable"),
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
                else:
                    await asyncio.sleep(0)
                self.assertFalse(await info.getSwitchInfoAfterExec())
                result_queue = FakeResultQueue()
                self.assertFalse(
                    await info.compare_before_and_after(result_queue)
                )

            self.assertEqual(info.switch_list_before_test, [])
            self.assertEqual(len(channel.calls), 1)
            self.assertEqual(info.controller_result.collection_status, "unavailable")
            self.assertTrue(info.controller_result.comparison_skipped)
            self.assertEqual(info.controller_result.switch_change[0], "unavailable")
            self.assertEqual(result_queue.items, [info.controller_result])

        for module, info in modules_and_infos:
            with self.subTest(controller=info.controller_result.controller_type):
                asyncio.run(exercise(module, info))

    def test_send_is_scheduled_on_owner_loop_from_another_thread(self):
        loop = asyncio.new_event_loop()
        thread = threading.Thread(target=loop.run_forever)
        thread.start()
        channel = FakeChannel()
        try:
            future = schedule_controller_send(
                loop,
                channel,
                b"data",
                object(),
                FakeHandler(),
                object(),
            )
            self.assertEqual(future.result(timeout=1), 0)
            self.assertEqual(len(channel.calls), 1)
        finally:
            loop.call_soon_threadsafe(loop.stop)
            thread.join(timeout=1)
            loop.close()


class CollectorResponseTests(unittest.TestCase):
    def test_onos_collects_ports_from_every_switch(self):
        info = OnosRESTAPP.OnosInfo()
        channel = FakeChannel()
        responses = {
            OnosRESTAPP.devices_url: {
                "devices": [
                    {"available": True, "type": "SWITCH", "id": "s1"},
                    {"available": True, "type": "SWITCH", "id": "s2"},
                ]
            },
            OnosRESTAPP.rest_base + "/onos/v1/devices/s1/ports": {
                "ports": [
                    {
                        "port": "1",
                        "annotations": {
                            "portMac": "00:01",
                            "portName": "s1-eth1",
                            "adminState": "enabled",
                        },
                    }
                ]
            },
            OnosRESTAPP.rest_base + "/onos/v1/devices/s2/ports": {
                "ports": [
                    {
                        "port": "2",
                        "annotations": {
                            "portMac": "00:02",
                            "portName": "s2-eth1",
                            "adminState": "enabled",
                        },
                    }
                ]
            },
            OnosRESTAPP.link_url: {"links": []},
            OnosRESTAPP.host_url: {"hosts": []},
            OnosRESTAPP.flow_url: {"flows": []},
            OnosRESTAPP.group_url: {"groups": []},
            OnosRESTAPP.meter_url: {"meters": []},
        }

        def mocked_get(url, **kwargs):
            return FakeResponse(responses[url])

        async def exercise():
            loop = asyncio.get_running_loop()
            with mock.patch.object(OnosRESTAPP, "http_get", mocked_get):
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
                else:
                    await asyncio.sleep(0)

        asyncio.run(exercise())
        self.assertEqual(len(info.port_list_before_test), 2)
        self.assertEqual(len(channel.calls), 1)

    def test_link_processors_create_independent_records(self):
        onos_links = OnosRESTAPP.links_process(
            {
                "links": [
                    {
                        "src": {"device": "s1", "port": "1"},
                        "dst": {"device": "s2", "port": "2"},
                    },
                    {
                        "src": {"device": "s3", "port": "3"},
                        "dst": {"device": "s4", "port": "4"},
                    },
                ]
            }
        )
        self.assertEqual(onos_links[0]["LINK_SRC_SWITCH"], "s1")
        self.assertEqual(onos_links[1]["LINK_SRC_SWITCH"], "s3")
        self.assertIsNot(onos_links[0], onos_links[1])

    def test_onos_host_snapshot_is_used_by_comparison(self):
        info = OnosRESTAPP.OnosInfo()
        info.hosts_before_test = [{"HOST_IP": "10.0.0.1"}]
        info.hosts_after_test = [{"HOST_IP": "10.0.0.2"}]
        queue = FakeResultQueue()

        asyncio.run(info.compare_before_and_after(queue))

        self.assertEqual(info.controller_result.host_change[0], "change")
        self.assertEqual(queue.items, [info.controller_result])

    def test_odl_port_statistics_do_not_create_a_state_difference(self):
        before = {
            "flow-node-inventory:port-number": 1,
            "flow-node-inventory:state": {"live": True},
            ODLRESTAPP.ODL_PORT_STATISTICS_KEY: {
                "packets": {"received": 1, "transmitted": 2},
                "bytes": {"received": 100, "transmitted": 200},
                "duration": {"second": 1, "nanosecond": 0},
            },
        }
        after = copy.deepcopy(before)
        after[ODLRESTAPP.ODL_PORT_STATISTICS_KEY] = {
            "packets": {"received": 10, "transmitted": 20},
            "bytes": {"received": 1000, "transmitted": 2000},
            "duration": {"second": 10, "nanosecond": 0},
        }

        info = ODLRESTAPP.ODLInfo()
        info.port_list_before_test = [before]
        info.port_list_after_test = [after]
        queue = FakeResultQueue()

        asyncio.run(info.compare_before_and_after(queue))

        self.assertEqual(info.controller_result.port_change, ("unchange", "", ""))
        self.assertIn(ODLRESTAPP.ODL_PORT_STATISTICS_KEY, before)

    def test_odl_port_snapshot_retains_stable_state_changes(self):
        before = {
            "flow-node-inventory:port-number": 1,
            "flow-node-inventory:state": {"live": True},
            ODLRESTAPP.ODL_PORT_STATISTICS_KEY: {"packets": {"received": 1}},
        }
        after = copy.deepcopy(before)
        after["flow-node-inventory:state"] = {"live": False}
        after[ODLRESTAPP.ODL_PORT_STATISTICS_KEY] = {
            "packets": {"received": 100}
        }

        info = ODLRESTAPP.ODLInfo()
        info.port_list_before_test = [before]
        info.port_list_after_test = [after]
        queue = FakeResultQueue()

        asyncio.run(info.compare_before_and_after(queue))

        self.assertEqual(info.controller_result.port_change[0], "change")
        self.assertEqual(queue.items, [info.controller_result])

    def test_controller_comparison_includes_host_change(self):
        before = ControllerResult("before")
        after = ControllerResult("after")
        after.host_change = ("add", 1, [{"HOST_IP": "10.0.0.1"}])

        self.assertTrue(before.controller_compare(after))

    def test_before_or_after_failure_skips_comparison_without_false_diff(self):
        for unavailable_phase in ("before", "after"):
            with self.subTest(unavailable_phase=unavailable_phase):
                info = OnosRESTAPP.OnosInfo()
                info._before_collection_available = unavailable_phase != "before"
                info._after_collection_available = unavailable_phase != "after"
                info.controller_result.collection_status = "unavailable"
                info.controller_result.collection_errors = [
                    "{}: RESTRequestError".format(unavailable_phase)
                ]
                queue = FakeResultQueue()

                compared = asyncio.run(info.compare_before_and_after(queue))

                self.assertFalse(compared)
                self.assertTrue(info.controller_result.comparison_skipped)
                self.assertEqual(
                    info.controller_result.port_change[0], "unavailable"
                )
                self.assertEqual(queue.items, [info.controller_result])

    def test_odl_topology_without_node_key_is_empty_not_failed_collection(self):
        info = ODLRESTAPP.ODLInfo()
        channel = FakeChannel()
        response = {
            "network-topology": {
                "topology": [
                    {"topology-id": "flow:1"},
                ]
            }
        }

        async def exercise():
            loop = asyncio.get_running_loop()
            with mock.patch.object(
                ODLRESTAPP, "http_get", return_value=FakeResponse(response)
            ):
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
                else:
                    await asyncio.sleep(0)

        asyncio.run(exercise())
        self.assertEqual(info.switch_list_before_test, [])
        self.assertEqual(info.controller_result.collection_status, "available")
        self.assertEqual(len(channel.calls), 1)

    def test_unavailable_controller_result_is_not_a_differential_finding(self):
        available = ControllerResult("available")
        unavailable = ControllerResult("unavailable")
        unavailable.collection_status = "unavailable"
        unavailable.switch_change = ("unavailable", "before", ())

        self.assertFalse(available.controller_compare(unavailable))
        self.assertFalse(unavailable.controller_compare(available))

        analyzer = DifferenceAnalyzer([])
        analyzer.compare_list = [available, unavailable]
        self.assertFalse(analyzer.diffanalysis())

    def test_observability_limited_fields_are_not_differential_findings(self):
        floodlight = ControllerResult("Floodlight")
        ryu = ControllerResult("Ryu")
        floodlight.mark_observability_limit(
            "meter_length_change",
            "meter-config statistics unsupported by Floodlight REST API",
        )

        self.assertFalse(floodlight.controller_compare(ryu))
        self.assertFalse(ryu.controller_compare(floodlight))

        floodlight.host_change = ("change", [[{"HOST_IP": "10.0.0.1"}]], [])
        self.assertTrue(floodlight.controller_compare(ryu))

    def test_proxy_peer_switches_change_is_diagnostic_not_differential(self):
        ryu = ControllerResult("Ryu")
        floodlight = ControllerResult("Floodlight")
        floodlight.switches_change = ("remove", 1, [("127.0.0.1", 42304)])

        self.assertFalse(ryu.controller_compare(floodlight))
        self.assertFalse(floodlight.controller_compare(ryu))

        floodlight.host_change = ("add", 1, [{"HOST_IP": "10.0.0.1"}])
        self.assertTrue(ryu.controller_compare(floodlight))

    def test_floodlight_polling_uses_floodlight_flow_endpoint(self):
        def mocked_get(url, **kwargs):
            if url == MulReqForController.ryu_switch_url:
                return FakeResponse([])
            if url == MulReqForController.fl_switch_url:
                return FakeResponse({"00:00:00:00:00:00:00:01": {}})
            return FakeResponse({})

        with mock.patch.object(
            MulReqForController, "http_get", side_effect=mocked_get
        ) as request, mock.patch.object(
            MulReqForController.time, "sleep", side_effect=StopIteration
        ):
            with self.assertRaises(StopIteration):
                MulReqForController.send_multiple_request()

        requested_urls = [call.kwargs["url"] for call in request.call_args_list]
        self.assertIn(MulReqForController.fl_multiple_flow, requested_urls)
        self.assertNotIn(MulReqForController.ryu_multiple_flow, requested_urls)


class ListCompareTests(unittest.TestCase):
    def test_similarity_and_dict_compare_do_not_mutate_snapshots(self):
        before = [{"id": 1, "ports": [1, 2]}, {"id": 2, "meta": {"x": 1}}]
        after = [{"id": 1, "ports": [2, 1]}]
        original_before = copy.deepcopy(before)
        original_after = copy.deepcopy(after)

        self.assertLess(similaritycal(before[0], after[0]), 1.0)
        result = infodifferdict(before, after)

        self.assertEqual(result[0], "change")
        self.assertEqual(before, original_before)
        self.assertEqual(after, original_after)

    def test_flat_list_replacement_is_reported_as_change(self):
        self.assertEqual(
            infodifferlist(["s1", "s2"], ["s1", "s3"]),
            ("change", ["s2"], ["s3"]),
        )

    def test_flat_list_comparison_preserves_duplicate_counts(self):
        self.assertEqual(
            infodifferlist(["s1", "s1"], ["s1"]),
            ("remove", 1, ["s1"]),
        )


if __name__ == "__main__":
    unittest.main()
