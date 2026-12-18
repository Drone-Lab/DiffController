# coding:utf8
from RestAPP.http_client import get as http_get
import socket
import struct
from enum import Enum
from socket import error as socket_error
import errno
import sys
import time
import urllib
import asyncio
from threading import current_thread

from RestAPP.collection_guard import guard_after_collection, guard_before_collection, guard_comparison, schedule_controller_send
from RestAPP.controller_endpoints import rest_base_url
from RestAPP.ControllerResult import ControllerResult
from RestAPP.http_client import RESTRequestError
from RestAPP.listcompare import infodifferdict,infodifferlist,infodifferset

rest_base = rest_base_url("DIFFCONTROLLER_FLOODLIGHT_REST_BASE", "http://127.0.0.1:18081")
headers = {'Content-Type' : 'application/json', 'Accept' : 'application/json'}
server_address = ('127.0.0.1', 5555)

switch_url = rest_base + "/wm/core/controller/switches/json"
switch_stats_url = rest_base + "/wm/core/switch/"
link_url = rest_base + "/wm/topology/links/json"
host_url = rest_base + "/wm/device/"
flow_url = switch_stats_url
group_url = switch_stats_url
meter_url = switch_stats_url
static_entry_url = rest_base + "/wm/staticflowentrypusher/list/all/json"


# design for draw table
switch_list = []
port_list = []
name_list = []
hwAddr_list= []
config_list = []
state_list = []

class APPInterfaceState(Enum):
    NO_CONNECTED = 0
    HELLO = 1
    BEFORE_TEST = 2
    AFTER_TEST = 3

class UnsupportedFloodlightStats(RuntimeError):
    pass

def is_static_entry_unsupported_error(error):
    message = str(error).lower()
    return isinstance(error, RESTRequestError) and (
        "404" in message or "not found" in message
    )

class AppInterface():
    threadlist = []
    app_socket = None
    appinterfacestate = APPInterfaceState.NO_CONNECTED
    
    def readUTF(self,socket):
        size = struct.unpack("!H", socket.recv(2))[0]
        message = socket.recv(size)
        return message

    def writeUTF(self,socket,message):
        size = len(message)
        socket.send(struct.pack("!H",size))
        socket.send(message)

    def ConnectServer(self,server_address):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        print("[AppInterface] Connecting to {} port {}".format(server_address[0],server_address[1]))
        sock.connect(server_address)
        self.app_socket = sock
        message = "fl_appinterface"
        self.writeUTF(sock, message)
        if self.readUTF(sock) =="Hello":
            self.appinterfacestate = APPInterfaceState.HELLO

class FLInfo():
    def __init__(self):
        """ Floodlight Info before test """
        self.switch_list_before_test = []
        self.port_list_before_test = []
        self.links_before_test = []
        self.host_before_test = []
        self.flow_before_test = []
        self.group_before_test = []
        self.meter_before_test = []
        self.static_flow_before_test = []
        self.static_group_before_test = []

        """ collected info after test """
        self.switch_list_after_test = []
        self.port_list_after_test = []
        self.links_after_test = []
        self.host_after_test = []
        self.flow_after_test = []
        self.group_after_test = []
        self.meter_after_test = []
        self.static_flow_after_test = []
        self.static_group_after_test = []
        
        self.switches_before_test = set()
        self.switches_after_test = set()
        self._observability_limits = {}
        self.controller_result = ControllerResult("Floodlight")   

    def _record_observability_limit(self, field, reason):
        self._observability_limits[field] = reason

    def _collect_capability_limited(self, field, label, collector):
        try:
            return collector()
        except UnsupportedFloodlightStats as error:
            reason = "{} unsupported by Floodlight REST API: {}".format(
                label, error
            )
            self._record_observability_limit(field, reason)
            print(reason)
            return []
        except RESTRequestError as error:
            if is_static_entry_unsupported_error(error):
                reason = "{} unsupported by Floodlight REST API: {}".format(
                    label, error
                )
                self._record_observability_limit(field, reason)
                print(reason)
                return []
            raise

    @guard_before_collection
    async def getSwitchInfoBeforeExec(self,loop,channel,data,strategy,flinfo,switch_handler):
        print("get switch info before exec")
        self.switch_list_before_test, self.port_list_before_test = collect_switches_and_ports()
        print("switch %d %s"%(len(self.switch_list_before_test),self.switch_list_before_test))
        if len(self.switch_list_before_test) != 0:
            print("port no  hwAddr                 portName   portState    portConfig")
            for port in self.port_list_before_test:
                print("%s        %s      %s     %s          %s"%(port["port_no"],port["hw_addr"],port["name"],port["state"],port["config"]))

        #link related
        res = http_get(url=link_url ,headers=headers).json()
        self.links_before_test = links_process(res)
        if self.links_before_test == []:
            print("can not find link message")
        else:
            links_print(self.links_before_test)

        # host related
        res = http_get(url=host_url ,headers=headers)
        res = res.json()
        
        if res == []:
            print("can not find host message")
        else:
            self.host_before_test = host_process(res)
            host_print(self.host_before_test)
        
        # flow related
        all_flows = []
        all_flows= flow_aggregation(self.switch_list_before_test,flow_url,headers)
        self.flow_before_test = flow_process(all_flows)
        if len(self.flow_before_test) == 0:
            print("can not find flow info")
        else:
            flow_print(self.flow_before_test)

        # group related
        all_groups = []
        all_groups= group_aggregation(self.switch_list_before_test,group_url,headers)
        self.group_before_test = group_process(all_groups)
        if len(self.group_before_test) == 0:
            print("can not find group info")
        else:  
            group_print(self.group_before_test)

        # meter related
        all_meters = self._collect_capability_limited(
            "meter_length_change",
            "meter-config statistics",
            lambda: meter_aggregation(self.switch_list_before_test,meter_url,headers),
        )
        self.meter_before_test = meter_process(all_meters)
        if len(self.meter_before_test) == 0:
            print("can not find meter info")
        else:  
            meter_print(self.meter_before_test) 
        
        # static flow related
        all_static_flow = self._collect_capability_limited(
            "flow_length_in_storage_change",
            "static flow entries",
            lambda: static_flow_aggregation(self.switch_list_before_test,static_entry_url,headers),
        )
        self.static_flow_before_test = static_flow_process(all_static_flow)
        if len(self.static_flow_before_test) == 0:
            print("can not find static flow info")
        else:  
            static_flow_print(self.static_flow_before_test)
        
        # static group related
        all_static_group = self._collect_capability_limited(
            "group_length_in_storage_change",
            "static group entries",
            lambda: static_group_aggregation(self.switch_list_before_test,static_entry_url,headers),
        )
        self.static_group_before_test = static_group_process(all_static_group)
        if len(self.static_group_before_test) == 0:
            print("can not find static group info")
        else:  
            static_group_print(self.static_group_before_test)

        schedule_controller_send(loop, channel, data, strategy, switch_handler, flinfo)

    @guard_after_collection
    async def getSwitchInfoAfterExec(self):

        print("get switch info after exec")
        self.switch_list_after_test, self.port_list_after_test = collect_switches_and_ports()
        print("switch %d %s"%(len(self.switch_list_after_test),self.switch_list_after_test))
        if len(self.switch_list_after_test) != 0:
            print("port no  hwAddr                 portName   portState    portConfig")
            for port in self.port_list_after_test:
                print("%s        %s      %s     %s          %s"%(port["port_no"],port["hw_addr"],port["name"],port["state"],port["config"]))
        
        res = http_get(url=link_url ,headers=headers).json()
        self.links_after_test = links_process(res)
        if self.links_after_test == []:
            print("can not find link message")
        else:
            links_print(self.links_after_test)

        # host related
        res = http_get(url=host_url ,headers=headers)
        res = res.json()
        
        if res == []:
            print("can not find host message")
        else:
            self.host_after_test = host_process(res)
            host_print(self.host_after_test)

        # flow related
        all_flows = []
        all_flows= flow_aggregation(self.switch_list_after_test,flow_url,headers)
        self.flow_after_test = flow_process(all_flows)
        if len(self.flow_after_test) == 0:
            print("can not find flow info")
        else:
            flow_print(self.flow_after_test)

        # group related
        all_groups = []
        all_groups= group_aggregation(self.switch_list_after_test,group_url,headers)
        self.group_after_test = group_process(all_groups)
        if len(self.group_after_test) == 0:
            print("can not find group info")
        else:  
            group_print(self.group_after_test)

        # meter related
        all_meters = self._collect_capability_limited(
            "meter_length_change",
            "meter-config statistics",
            lambda: meter_aggregation(self.switch_list_after_test,meter_url,headers),
        )
        self.meter_after_test = meter_process(all_meters)
        if len(self.meter_after_test) == 0:
            print("can not find meter info")
        else:  
            meter_print(self.meter_after_test)

        # static flow related
        all_static_flow = self._collect_capability_limited(
            "flow_length_in_storage_change",
            "static flow entries",
            lambda: static_flow_aggregation(self.switch_list_after_test,static_entry_url,headers),
        )
        self.static_flow_after_test = static_flow_process(all_static_flow)
        if len(self.static_flow_after_test) == 0:
            print("can not find static flow info")
        else:  
            static_flow_print(self.static_flow_after_test)

        # static group related
        all_static_group = self._collect_capability_limited(
            "group_length_in_storage_change",
            "static group entries",
            lambda: static_group_aggregation(self.switch_list_after_test,static_entry_url,headers),
        )
        self.static_group_after_test = static_group_process(all_static_group)
        if len(self.static_group_after_test) == 0:
            print("can not find static group info")
        else:  
            static_group_print(self.static_group_after_test)

        # asyncio.run_coroutine_threadsafe(controller_info_class.compare_before_and_after(),thread_loop1)
        
    @guard_comparison
    async def compare_before_and_after(self,fl_controller_result):
        print("execute compare before and after")
        
        self.controller_result.switch_change = infodifferlist(self.switch_list_before_test,self.switch_list_after_test)
        self.controller_result.port_change = infodifferdict(self.port_list_before_test,self.port_list_after_test)
        self.controller_result.host_change = infodifferdict(self.host_before_test,self.host_after_test)
        self.controller_result.link_change = infodifferdict(self.links_before_test,self.links_after_test)
        self.controller_result.flow_length_change = infodifferdict(self.flow_before_test,self.flow_after_test)
        self.controller_result.group_length_change = infodifferdict(self.group_before_test,self.group_after_test)
        self.controller_result.meter_length_change = infodifferdict(self.meter_before_test,self.meter_after_test)
        self.controller_result.flow_length_in_storage_change = infodifferdict(self.static_flow_before_test,self.static_flow_after_test)
        self.controller_result.group_length_in_storage_change = infodifferdict(self.static_group_before_test,self.static_group_after_test)
        self.controller_result.switches_change = infodifferset(self.switches_before_test,self.switches_after_test)
        for field, reason in self._observability_limits.items():
            self.controller_result.mark_observability_limit(field, reason)
        self.controller_result.to_str()
        fl_controller_result.enqueue(self.controller_result)

async def getSwitchInfoBeforeExec(loop,channel,data,strategy):
    # collected info before test case
    switch_list_before_test = []
    port_list_before_test = []
    links_before_test = []
    host_before_test = []
    flow_before_test = []
    group_before_test = []
    meter_before_test = []
    static_flow_before_test = []
    static_group_before_test = []

    print("get switch info before exec")
    switch_list_before_test, port_list_before_test = collect_switches_and_ports()
    print("switch %d %s"%(len(switch_list_before_test),switch_list_before_test))
    if len(switch_list_before_test) != 0:
        print("port no  hwAddr                 portName   portState    portConfig")
        for port in port_list_before_test:
            print("%s        %s      %s     %s          %s"%(port["port_no"],port["hw_addr"],port["name"],port["state"],port["config"]))

    #link related
    res = http_get(url=link_url ,headers=headers).json()
    links_before_test = links_process(res)
    if links_before_test == []:
        print("can not find link message")
    else:
        links_print(links_before_test)

    # host related
    res = http_get(url=host_url ,headers=headers)
    res = res.json()
    if res == []:
        print("can not find host message")
    else:
        host_before_test = host_process(res)
        host_print(host_before_test)

    # flow related
    all_flows = []
    all_flows= flow_aggregation(switch_list_before_test,flow_url,headers)
    flow_before_test = flow_process(all_flows)
    if len(flow_before_test) == 0:
        print("can not find flow info")
    else:
        flow_print(flow_before_test)

    # group related
    all_groups = []
    all_groups= group_aggregation(switch_list_before_test,group_url,headers)
    group_before_test = group_process(all_groups)
    if len(group_before_test) == 0:
        print("can not find group info")
    else:  
        group_print(group_before_test)

    # meter related
    all_meters = []
    all_meters= meter_aggregation(switch_list_before_test,meter_url,headers)
    meter_before_test = meter_process(all_meters)
    if len(meter_before_test) == 0:
        print("can not find meter info")
    else:  
        meter_print(meter_before_test) 
    

    # static flow related
    all_static_flow = []
    all_static_flow = static_flow_aggregation(switch_list_before_test,static_entry_url,headers)
    static_flow_before_test = static_flow_process(all_static_flow)
    if len(static_flow_before_test) == 0:
        print("can not find static flow info")
    else:  
        static_flow_print(static_flow_before_test)
    
    # static group related
    all_static_group = []
    all_static_group = static_group_aggregation(switch_list_before_test,static_entry_url,headers)
    static_group_before_test = static_group_process(all_static_group)
    if len(static_group_before_test) == 0:
        print("can not find static group info")
    else:  
        static_group_print(static_group_before_test)

    new_task = loop.create_task(channel.send_to_controller(data,strategy))

    return switch_list_before_test


async def getSwitchInfoAfterExec():
    # collected info after test case
    switch_list_after_test = []
    port_list_after_test = []
    links_after_test = []
    host_after_test = []
    flow_after_test = []
    group_after_test = []
    meter_after_test = []
    static_flow_after_test = []
    static_group_after_test = []

    print("get switch info after exec")
    switch_list_after_test, port_list_after_test = collect_switches_and_ports()
    print("switch %d %s"%(len(switch_list_after_test),switch_list_after_test))
    if len(switch_list_after_test) != 0:
        print("port no  hwAddr                 portName   portState    portConfig")
        for port in port_list_after_test:
            print("%s        %s      %s     %s          %s"%(port["port_no"],port["hw_addr"],port["name"],port["state"],port["config"]))
    
    res = http_get(url=link_url ,headers=headers).json()
    links_after_test = links_process(res)
    if links_after_test == []:
        print("can not find link message")
    else:
        links_print(links_after_test)

    # host related
    res = http_get(url=host_url ,headers=headers)
    res = res.json()
    
    if res == []:
        print("can not find host message")
    else:
        host_after_test = host_process(res)
        host_print(host_after_test)

    # flow related
    all_flows = []
    all_flows= flow_aggregation(switch_list_after_test,flow_url,headers)
    flow_after_test = flow_process(all_flows)
    flow_print(flow_after_test)

    # group related
    all_groups = []
    all_groups= group_aggregation(switch_list_after_test,group_url,headers)
    group_after_test = group_process(all_groups)
    if len(group_after_test) == 0:
        print("can not find group info")
    else:  
        group_print(group_after_test)

    # meter related
    all_meters = []
    all_meters= meter_aggregation(switch_list_after_test,meter_url,headers)
    meter_after_test = meter_process(all_meters)
    if len(meter_after_test) == 0:
        print("can not find meter info")
    else:  
        meter_print(meter_after_test)

    # static flow related
    all_static_flow = []
    all_static_flow = static_flow_aggregation(switch_list_after_test,static_entry_url,headers)
    static_flow_after_test = static_flow_process(all_static_flow)
    if len(static_flow_after_test) == 0:
        print("can not find static flow info")
    else:  
        static_flow_print(static_flow_after_test)

    # static group related
    all_static_group = []
    all_static_group = static_group_aggregation(switch_list_after_test,static_entry_url,headers)
    static_group_after_test = static_group_process(all_static_group)
    if len(static_group_after_test) == 0:
        print("can not find static group info")
    else:  
        static_group_print(static_group_after_test)

def switch_ids_process(res):
    if not isinstance(res, list):
        raise ValueError("Floodlight switches response must be a list")
    return sorted(switch["switchDPID"].encode("utf-8") for switch in res)

def ports_process(res):
    if not isinstance(res, dict) or "portDesc" not in res:
        raise ValueError("Floodlight port-desc response is missing portDesc")
    ports = []
    for port_from_controller in res["portDesc"]:
        ports.append({
            "port_no": port_from_controller["portNumber"],
            "hw_addr": port_from_controller["hardwareAddress"],
            "name": port_from_controller["name"],
            "state": port_from_controller["state"],
            "config": port_from_controller["config"],
        })
    return sorted(
        ports,
        key=lambda port: (
            str(port["port_no"]),
            port["hw_addr"],
            port["name"],
        ),
    )

def collect_switches_and_ports():
    switches = switch_ids_process(http_get(url=switch_url,headers=headers).json())
    ports = []
    for switch in switches:
        switch_id = switch.decode("utf-8")
        port_url = switch_stats_url + switch_id + "/port-desc/json"
        ports.extend(ports_process(http_get(url=port_url,headers=headers).json()))
    return switches, ports

def links_process(res):
    if not isinstance(res, list):
        raise ValueError("Floodlight links response must be a list")
    links = []
    for link_from_controller in res:
        links.append({
            "LINK_SRC_SWITCH": link_from_controller["src-switch"],
            "LINK_SRC_PORT": link_from_controller["src-port"],
            "LINK_DST_SWITCH": link_from_controller["dst-switch"],
            "LINK_DST_PORT": link_from_controller["dst-port"],
        })
    return sorted(
        links,
        key=lambda link: (
            link["LINK_SRC_SWITCH"],
            link["LINK_SRC_PORT"],
            link["LINK_DST_SWITCH"],
            link["LINK_DST_PORT"],
        ),
    )

def links_print(links):
    count = len(links)
    for index in range(0,count):
        print("---------------------------------------------------")
        print("LINK INFO FROM CONTROLLER : COUNT = {}".format(index+1))
        print("---------------------------------------------------")
        print("LINK_SRC_SWITCH = {}".format(links[index]["LINK_SRC_SWITCH"]))
        print("LINK_SRC_PORT   = {}".format(links[index]["LINK_SRC_PORT"]))
        print("LINK_DST_SWITCH = {}".format(links[index]["LINK_DST_SWITCH"]))
        print("LINK_DST_PORT   = {}".format(links[index]["LINK_DST_PORT"]))
        print("---------------------------------------------------")
        print("")

def host_process(res):
    if not isinstance(res, list):
        raise ValueError("Floodlight device response must be a list")
    hosts = []
    for host_from_controller in res:
        ipv4_addresses = host_from_controller["ipv4"]
        attachment_points = host_from_controller["attachmentPoint"]
        attachment = next(
            (
                point
                for point in attachment_points
                if point.get("errorStatus") is None
            ),
            None,
        )
        if not ipv4_addresses or attachment is None:
            continue
        host = {}
        host["HOST_IP"] = ipv4_addresses
        host["HOST_MAC"] = host_from_controller["mac"][0]
        host["ATTACH_SWITCH"] = attachment["switchDPID"]
        host["ATTACH_PORT"] = attachment["port"]
        hosts.append(host)
    return sorted(
        hosts,
        key=lambda host: (
            host["HOST_MAC"],
            repr(host["HOST_IP"]),
            host.get("ATTACH_SWITCH", ""),
            host.get("ATTACH_PORT", -1),
        ),
    )

def host_print(hosts):
    count = len(hosts)
    for index in range(0,count):
        print("---------------------------------------------------")
        print("HOST INFO FROM CONTROLLER : COUNT = {}".format(index+1))
        print("---------------------------------------------------")
        print("HOST_IP       = {}".format(hosts[index]["HOST_IP"]))
        print("HOST_MAC      = {}".format(hosts[index]["HOST_MAC"]))
        if "ATTACH_SWITCH" in hosts[index].keys():
            print("ATTACH_SWITCH = {}".format(hosts[index]["ATTACH_SWITCH"]))
        if "ATTACH_PORT" in hosts[index].keys():    
            print("ATTACH_PORT   = {}".format(hosts[index]["ATTACH_PORT"]))
        print("---------------------------------------------------")
        print("")

def flow_aggregation(switches,flow_url,headers):
    all_flows = []
    for switch in switches:
        switch_flow_url = flow_url + str(switch,encoding='utf-8') + "/flow/json"
        res = http_get(url=switch_flow_url,headers=headers)
        res = res.json()
        flow_entry_list = stats_entries(res,"flows","flow")
        for flow in flow_entry_list:
            flow["switch"] = switch 
            all_flows.append(flow)
    return all_flows

def flow_process(res):
    flow_list = []
    for flow_from_stats in res:
        flow = {}
        flow["SWITCH"] =  flow_from_stats["switch"]
        flow["TABLE ID"] = flow_from_stats["tableId"]
        flow["PRIORITY"] = flow_from_stats["priority"]
        flow["MATCH"]= flow_from_stats["match"]
        flow["ACTIONS"]= flow_from_stats["instructions"]
        flow_list.append(flow)
    return flow_list

def flow_print(flows):
    count = len(flows)
    for index in range(0,count):
        print("---------------------------------------------------")
        print("FLOW INFO FROM FLOW STATS : COUNT = {}".format(index+1))
        print("---------------------------------------------------")
        print("SWITCH   = {}".format(flows[index]["SWITCH"]))
        print("TABLE ID = {}".format(flows[index]["TABLE ID"]))
        print("PRIORITY = {}".format(flows[index]["PRIORITY"]))
        print("MATCH    = {}".format(flows[index]["MATCH"]))
        print("ACTIONS  = {}".format(flows[index]["ACTIONS"]))
        print("---------------------------------------------------")
        print("")

def group_aggregation(switches,group_url,headers):
    all_groups = []
    for switch in switches:
        switch_group_url = group_url + str(switch,encoding='utf-8') + "/group-desc/json"
        res = http_get(url=switch_group_url,headers=headers)
        res = res.json()
        group_entry_list = stats_entries(res,"groupDesc","group-desc")
        if len(group_entry_list) != 0:
            for group in group_entry_list:
                group["switch"] = switch 
                all_groups.append(group)
    return all_groups

def group_process(res):
    group_list = []
    for group_from_stats in res:
        group = {}
        group["SWITCH"] =  group_from_stats["switch"]
        group["GROUP ID"] = group_from_stats["groupNumber"]
        group["GROUP TYPE"] = group_from_stats["groupType"]
        group["BUCKETS"]= group_from_stats["buckets"]
        group_list.append(group)
    return group_list

def group_print(groups):
    count = len(groups)
    for index in range(0,count):
        print("---------------------------------------------------")
        print(" GROUP INFO FROM GROUP STATS : COUNT = {}".format(index+1))
        print("---------------------------------------------------")
        print("SWITCH     = {}".format(groups[index]["SWITCH"]))
        print("GROUP ID   = {}".format(groups[index]["GROUP ID"]))
        print("GROUP TYPE = {}".format(groups[index]["GROUP TYPE"]))
        print("BUCKETS    = {}".format(groups[index]["BUCKETS"]))
        print("---------------------------------------------------")
        print("")    

def meter_aggregation(switches,meter_url,headers):
    all_meters = []
    for switch in switches:
        switch_meter_url = meter_url + str(switch,encoding='utf-8') + "/meter-config/json"
        
        res = http_get(url=switch_meter_url,headers=headers)
        res = res.json()

        meter_entry_list = stats_entries(res,"meterConfig","meter-config")
        
        for meter in meter_entry_list:
            meter["switch"] = switch 
            all_meters.append(meter)
    return all_meters

def meter_process(res):
    meter_list = []
    for meter_from_stats in res:
        meter = {}
        meter["SWITCH"] =  meter_from_stats["switch"]
        meter["METER ID"] = meter_from_stats["meterId"]
        meter["METER FLAGS"] = meter_from_stats["flags"]
        meter["METER BANDS"]= meter_from_stats["meterBands"]
        meter_list.append(meter)
    return meter_list

def stats_entries(res,response_field,stat_type):
    if not isinstance(res, dict):
        raise ValueError("Floodlight {} response must be an object".format(stat_type))
    if "ERROR" in res:
        raise UnsupportedFloodlightStats(
            "Floodlight {} statistics are unavailable".format(stat_type)
        )
    if response_field not in res:
        raise ValueError(
            "Floodlight {} response is missing {}".format(
                stat_type,
                response_field,
            )
        )
    return res[response_field]

def meter_print(meters):
    count = len(meters)
    for index in range(0,count):
        print("---------------------------------------------------")
        print(" METER INFO FROM METER STATS : COUNT = {}".format(index+1))
        print("---------------------------------------------------")
        print("SWITCH      = {}".format(meters[index]["SWITCH"]))
        print("METER ID    = {}".format(meters[index]["METER ID"]))
        print("METER FLAGS = {}".format(meters[index]["METER FLAGS"]))
        print("METER BANDS = {}".format(meters[index]["METER BANDS"]))
        print("---------------------------------------------------")
        print("") 

def static_flow_aggregation(switches,static_flow_url,headers):
    all_flows = []
    for switch in switches:
        switch = str(switch, encoding="utf-8")
        res = http_get(url=static_flow_url,headers=headers,check_status=True)
        res = res.json()
        if switch in res.keys():
            flow_and_group_entry_list = res[switch]
            for flow in flow_and_group_entry_list:
                entry = next(iter(flow.values()))
                if "match" in entry.keys():
                    entry["switch"] = switch 
                    all_flows.append(entry)
    return all_flows

def static_flow_process(res):
    flow_list = []
    for flow_from_stats in res:
        flow = {}
        flow["SWITCH"] =  flow_from_stats["switch"]
        flow["PRIORITY"] = flow_from_stats["priority"]
        flow["MATCH"]= flow_from_stats["match"]
        flow["ACTIONS"]= flow_from_stats["instructions"]
        flow_list.append(flow)
    return flow_list

def static_flow_print(flows):
    count = len(flows)
    for index in range(0,count):
        print("---------------------------------------------------")
        print("STATIC FLOW INFO FROM STATIC ENTRY PUSHER : COUNT = {}".format(index+1))
        print("---------------------------------------------------")
        print("SWITCH   = {}".format(flows[index]["SWITCH"]))
        print("PRIORITY = {}".format(flows[index]["PRIORITY"]))
        print("MATCH    = {}".format(flows[index]["MATCH"]))
        print("ACTIONS  = {}".format(flows[index]["ACTIONS"]))
        print("---------------------------------------------------")
        print("")

def static_group_aggregation(switches,static_group_url,headers):
    all_groups = []
    for switch in switches:
        switch = str(switch, encoding="utf-8")
        res = http_get(url=static_group_url,headers=headers,check_status=True)
        res = res.json()
        if switch in res.keys():
            flow_and_group_entry_list = res[switch]
            for group in flow_and_group_entry_list:
                entry = next(iter(group.values()))
                if "group_number" in entry.keys():
                    entry["switch"] = switch 
                    all_groups.append(entry)
    return all_groups

def static_group_process(res):
    group_list = []
    for group_from_stats in res:
        group = {}
        group["SWITCH"] =  group_from_stats["switch"]
        group["GROUP ID"] = group_from_stats["group_number"]
        group["GROUP TYPE"] = group_from_stats["group_type"]
        group["BUCKETS"]= group_from_stats["group_buckets"]
        group_list.append(group)
    return group_list

def static_group_print(groups):
    count = len(groups)
    for index in range(0,count):
        print("---------------------------------------------------")
        print(" STATIC GROUP INFO FROM STATIC ENTRY PUSHER: COUNT = {}".format(index+1))
        print("---------------------------------------------------")
        print("SWITCH     = {}".format(groups[index]["SWITCH"]))
        print("GROUP ID   = {}".format(groups[index]["GROUP ID"]))
        print("GROUP TYPE = {}".format(groups[index]["GROUP TYPE"]))
        print("BUCKETS    = {}".format(groups[index]["BUCKETS"]))
        print("---------------------------------------------------")
        print("")    

def runAppinterface():
    appInterface = AppInterface()
    try:
        appInterface.ConnectServer(server_address=server_address)
        while True:
            if appInterface.appinterfacestate == APPInterfaceState.HELLO:
                data = appInterface.readUTF(appInterface.app_socket)
                if  "KeepAlive" in data:
                    print("received KeepAlive")
                    appInterface.writeUTF(appInterface.app_socket,"KeepAlive received")
                elif data == "beforetest":
                    print("-----------------beforetest----------------------")
                    getSwitchInfoBeforeExec()
                    appInterface.appinterfacestate = APPInterfaceState.BEFORE_TEST
            if appInterface.appinterfacestate == APPInterfaceState.BEFORE_TEST:
                data = appInterface.readUTF(appInterface.app_socket)
                if data == "KeepAlive":
                    print("received KeepAlive")
                    continue
                elif data == "aftertest":
                    print("------------------aftertest-----------------------")
                    getSwitchInfoAfterExec()
                    appInterface.appinterfacestate = APPInterfaceState.AFTER_TEST
                    break
    except socket_error as serr:
        if serr.errno == errno.ECONNREFUSED:
            print("[AppInterface] Agent Manager is not listening")
    except:
        e = sys.exc_info()
        print("[AppInterface] error: " + str(e))
    finally:
        time.sleep(5)
