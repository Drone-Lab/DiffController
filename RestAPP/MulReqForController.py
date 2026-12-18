
from RestAPP.http_client import get as http_get
from RestAPP.controller_endpoints import rest_base_url
import time

headers = {'Content-Type' : 'application/json', 'Accept' : 'application/json'}

ryu_rest_base = rest_base_url("DIFFCONTROLLER_RYU_REST_BASE", "http://127.0.0.1:18080")
fl_rest_base = rest_base_url("DIFFCONTROLLER_FLOODLIGHT_REST_BASE", "http://127.0.0.1:18081")

# controller switch url
ryu_switch_url = ryu_rest_base + "/collectswithes/switcheslist/json"
ryu_switch_list = []
fl_switch_url = fl_rest_base + "/wm/core/controller/switches/json"
fl_switch_list = []

# Ryu multiple request 
ryu_multiple_desc = ryu_rest_base + "/stats/desc/1"
ryu_multiple_flow = ryu_rest_base + "/stats/flow/1"
ryu_multiple_port_stats = ryu_rest_base + "/stats/port/1"
ryu_multiple_group = ryu_rest_base + "/stats/group/1"
ryu_multiple_group_desc = ryu_rest_base + "/stats/groupdesc/1"
ryu_multiple_group_feature = ryu_rest_base + "/stats/groupfeatures/1"
ryu_multiple_meter = ryu_rest_base + "/stats/meter/1"
ryu_multiple_meter_config = ryu_rest_base + "/stats/meterconfig/1"
ryu_multiple_meter_feature = ryu_rest_base + "/stats/meterfeatures/1"
ryu_multiple_port_desc = ryu_rest_base + "/stats/portdesc/1"
ryu_role = ryu_rest_base + "/stats/role/1"
ryu_get_config_request = ryu_rest_base + "/v1.0/conf/switches"


fl_switch_stats_base = fl_rest_base + "/wm/core/switch/00:00:00:00:00:00:00:01"
fl_multiple_flow = fl_switch_stats_base + "/flow/json"
fl_multiple_aggregate = fl_switch_stats_base + "/aggregate/json"
fl_multiple_table = fl_switch_stats_base + "/table/json"
fl_multiple_port_stats = fl_switch_stats_base + "/port/json"
fl_multiple_queue = fl_switch_stats_base + "/queue/json"
fl_multiple_group= fl_switch_stats_base + "/group/json"
fl_multiple_group_desc = fl_switch_stats_base + "/group-desc/json"
fl_multiple_group_feature = fl_switch_stats_base + "/group-features/json"
fl_multiple_meter = fl_switch_stats_base + "/meter/json"
fl_multiple_meter_config = fl_switch_stats_base + "/meter-config/json"
fl_multiple_meter_feature = fl_switch_stats_base + "/meter-features/json"
fl_role = fl_rest_base + "/wm/core/role/json"

def floodlight_switch_ids(res):
    if isinstance(res, dict):
        return sorted(res)
    if not isinstance(res, list):
        raise ValueError("Floodlight switches response must be a list")
    return sorted(switch["switchDPID"] for switch in res)

def send_multiple_request():
    
    while True:
        # ryu multiple request
        ryu_switch_list = []
        res = http_get(url=ryu_switch_url ,headers=headers)
        res = res.json()
        for switch in res:
           ryu_switch_list.append(switch)
        print(ryu_switch_list)
        if ryu_switch_list != []:
            if '1' in ryu_switch_list:
                res = http_get(url=ryu_multiple_desc,headers=headers)
                print(ryu_multiple_desc)
                res = http_get(url=ryu_multiple_flow,headers=headers)
                res = http_get(url=ryu_multiple_port_stats,headers=headers)
                res = http_get(url=ryu_multiple_group,headers=headers)
                res = http_get(url=ryu_multiple_group_desc,headers=headers)
                res = http_get(url=ryu_multiple_group_feature,headers=headers)
                res = http_get(url=ryu_multiple_meter,headers=headers)
                res = http_get(url=ryu_multiple_meter_config,headers=headers)
                res = http_get(url=ryu_multiple_meter_feature,headers=headers)
                res = http_get(url=ryu_multiple_port_desc,headers=headers)
                res = http_get(url=ryu_role,headers=headers)
                res = http_get(url=ryu_get_config_request,headers=headers)

        # flodlight multiple request
        fl_switch_list = []
        res = http_get(url=fl_switch_url,headers=headers)
        res = res.json()

        fl_switch_list = floodlight_switch_ids(res)
        if fl_switch_list != []:
            if '00:00:00:00:00:00:00:01' in fl_switch_list:
                res = http_get(url=fl_multiple_flow,headers=headers)
                res = http_get(url=fl_multiple_aggregate,headers=headers)
                res = http_get(url=fl_multiple_table,headers=headers)
                res = http_get(url=fl_multiple_port_stats,headers=headers)
                res = http_get(url=fl_multiple_queue ,headers=headers)
                res = http_get(url=fl_multiple_group,headers=headers)
                res = http_get(url=fl_multiple_group_desc,headers=headers)
                res = http_get(url=fl_multiple_group_feature,headers=headers)
                res = http_get(url=fl_multiple_meter,headers=headers)
                res = http_get(url=fl_multiple_meter_config,headers=headers)
                res = http_get(url=fl_multiple_meter_feature,headers=headers)
                res = http_get(url=fl_role,headers=headers)
        time.sleep(2)

if __name__ == "__main__":
    send_multiple_request()
