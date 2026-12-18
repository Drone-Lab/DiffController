"""Proxy Module"""
import sys
import os
import re
import ast
import threading
import weakref

import asyncio
from collections import deque
from datetime import datetime
from logging import getLogger, Logger

from ofproto.packet import OFMsg

from generation.StrategyGenerator import Strategy
from OpenFlowProxy.async_worker import collect_and_compare, run_coroutine_in_thread
from OpenFlowProxy.build_operation import build_msg
from OpenFlowProxy.common_struct_util import entries_struct_del_process, entries_struct_process, is_number, match_struct_add_process, match_struct_del_process, match_struct_process,flow_struct_add_process,entries_struct_add_process, string_to_bytes
pyloxi_project = 'pyloxi3'
sys.path.append(os.getcwd() +"/"+ pyloxi_project)
from loxi import ProtocolError, of13 as ofp
from RestAPP.RyuRESTAPP import RyuInfo
from RestAPP.RyuRESTAPP import switch_url as ryu_switch_url 
from RestAPP.FloodlightRESTAPP import FLInfo
from RestAPP.FloodlightRESTAPP import switch_url as fl_switch_url 
from RestAPP.OnosRESTAPP import OnosInfo
from RestAPP.ODLRESTAPP import ODLInfo


OpenFlow_type = ["of_hello","of_error","of_echo_request","of_echo_reply","of_experimenter",
                "of_features_request","of_features_reply","of_get_config_request","of_get_config_reply","of_set_config",
                "of_packet_in","of_flow_removed","of_port_status","of_packet_out","of_flow_mod",
                "of_group_mod","of_port_mod","of_table_mod","of_multipart_request","of_multipart_reply",
                "of_barrier_request","of_barrier_reply","of_get_config_request","of_get_config_reply","of_role_request",
                "of_role_reply","of_async_get_request","of_async_get_reply","of_async_set","of_meter_mod"
                ]

sub_type = ["of_desc_stats_reply","of_flow_stats_reply","of_aggregate_stats_reply","of_table_stats_reply","of_port_stats_reply",
            "of_queue_stats_reply","of_group_stats_reply","of_group_desc_stats_reply","of_group_features_stats_reply","of_meter_stats_reply",
            "of_meter_config_stats_reply","of_meter_features_stats_reply","of_table_features_stats_reply","of_port_desc_stats_reply"
            ]

OPENFLOW_HEADER_LENGTH = 8
LEGAL_ECHO_REQUEST_XID = 0x54445343
LEGAL_ECHO_REQUEST_DATA = b"TDSC-WP1-NEGATIVE-CONTROL"
MAX_DELAY_SECONDS = 19
ACTION_TIMEOUT_SECONDS = 20
CAPTURE_QUEUE_MAXSIZE = 4096
MAX_PENDING_DELAY_ACTIONS = 8
MAX_DELAY_STARTS_PER_WINDOW = 16
DELAY_RATE_WINDOW_SECONDS = 1.0


def parse_generated_mapping(value):
    """Parse the generator's Python-literal mapping without executing it."""

    try:
        parsed = ast.literal_eval(value)
    except (SyntaxError, ValueError) as error:
        raise ValueError("invalid generated mapping literal") from error
    if not isinstance(parsed, dict):
        raise ValueError("generated mapping literal must decode to a dictionary")
    return parsed


class _DelayLoopState:
    def __init__(self, max_pending):
        self.pending = asyncio.Semaphore(max_pending)
        self.rate_lock = asyncio.Lock()
        self.start_times = deque()


class DelayActionLimiter:
    """Bound DELAY actions shared by all channels on an event loop.

    asyncio synchronization primitives cannot safely be shared between event
    loops.  Keeping one state per running loop provides cross-channel limits
    without binding the module-level limiter to whichever loop runs first.
    """

    def __init__(self, max_pending, max_starts, window_seconds):
        if max_pending <= 0 or max_starts <= 0 or window_seconds <= 0:
            raise ValueError("DELAY limiter bounds must be positive")
        self.max_pending = max_pending
        self.max_starts = max_starts
        self.window_seconds = window_seconds
        self._states = weakref.WeakKeyDictionary()
        self._states_lock = threading.Lock()

    def _state_for(self, loop):
        with self._states_lock:
            # asyncio primitives retain their loop after first contention, so
            # explicitly discard closed loops instead of relying only on weak
            # keys to reclaim old asyncio.run() states.
            for old_loop in tuple(self._states):
                if old_loop.is_closed():
                    del self._states[old_loop]
            state = self._states.get(loop)
            if state is None:
                state = _DelayLoopState(self.max_pending)
                self._states[loop] = state
            return state

    async def acquire(self):
        loop = asyncio.get_running_loop()
        state = self._state_for(loop)
        await state.pending.acquire()
        try:
            async with state.rate_lock:
                while True:
                    now = loop.time()
                    cutoff = now - self.window_seconds
                    while state.start_times and state.start_times[0] <= cutoff:
                        state.start_times.popleft()
                    if len(state.start_times) < self.max_starts:
                        state.start_times.append(now)
                        return state
                    wait_seconds = (
                        state.start_times[0] + self.window_seconds - now
                    )
                    await asyncio.sleep(max(0, wait_seconds))
        except BaseException:
            state.pending.release()
            raise

    @staticmethod
    def release(state):
        state.pending.release()


DELAY_ACTION_LIMITER = DelayActionLimiter(
    max_pending=MAX_PENDING_DELAY_ACTIONS,
    max_starts=MAX_DELAY_STARTS_PER_WINDOW,
    window_seconds=DELAY_RATE_WINDOW_SECONDS,
)


def openflow_type_name(msg_type):
    if not isinstance(msg_type, int) or not 0 <= msg_type < len(OpenFlow_type):
        return None
    return OpenFlow_type[msg_type]


def split_openflow_messages(data):
    """Split coalesced OpenFlow frames without recursing on malformed lengths."""

    messages = []
    remaining = data
    while remaining:
        if len(remaining) < 4:
            messages.append(remaining)
            break

        length = int.from_bytes(remaining[2:4], "big")
        if length < OPENFLOW_HEADER_LENGTH or length > len(remaining):
            messages.append(remaining)
            break

        messages.append(remaining[:length])
        remaining = remaining[length:]
    return messages


class OpenFlowStreamBuffer:
    """Reassemble complete OpenFlow frames across arbitrary TCP reads."""

    def __init__(self):
        self._buffer = bytearray()

    def feed(self, data):
        if data:
            self._buffer.extend(data)
        messages = []
        while len(self._buffer) >= 4:
            length = int.from_bytes(self._buffer[2:4], "big")
            if length < OPENFLOW_HEADER_LENGTH:
                # A malformed length has no reliable next-frame boundary. Pass
                # it downstream once so validation can reject it without
                # retaining an unbounded buffer or recursing.
                messages.append(bytes(self._buffer))
                self._buffer.clear()
                break
            if len(self._buffer) < length:
                break
            messages.append(bytes(self._buffer[:length]))
            del self._buffer[:length]
        return messages

    def discard_incomplete(self):
        if not self._buffer:
            return b""
        remainder = bytes(self._buffer)
        self._buffer.clear()
        return remainder


def build_legal_echo_request():
    """Build the fixed state-neutral OpenFlow request used by WP1 controls."""
    return ofp.message.echo_request(
        xid=LEGAL_ECHO_REQUEST_XID,
        data=LEGAL_ECHO_REQUEST_DATA,
    ).pack()


# global var

strategy_str = ""
strategy = Strategy()

# test case only exec once for all controller
exec_flag = False

# test case exec flag for each controller
ryu_exec_flag = False
fl_exec_flag = False
onos_exec_flag = False
odl_exec_flag = False

# represent test case has been exection
exec_finished_flag = False
executing_flag = False
flag_before_test = ""
compare_different_controller = False

same_message_process_flag = True

lock = asyncio.Lock()

"""global info for each controller"""
flinfo = FLInfo()
ryuinfo = RyuInfo()
onosinfo = OnosInfo()
odlinfo = ODLInfo()

def come_back_to_init_state():
    global strategy_str,strategy,exec_flag,ryu_exec_flag,fl_exec_flag,onos_exec_flag,odl_exec_flag,exec_finished_flag
    global executing_flag,same_message_process_flag,flinfo,ryuinfo,onosinfo,odlinfo,flag_before_test,compare_different_controller
    strategy_str = ""
    strategy = Strategy()
    exec_flag = False
    ryu_exec_flag = False
    fl_exec_flag = False
    onos_exec_flag = False
    odl_exec_flag = False
    exec_finished_flag = False
    executing_flag = False
    same_message_process_flag = True
    flag_before_test = ""
    compare_different_controller = False
    same_message_process_flag = True
    flinfo = FLInfo()
    ryuinfo = RyuInfo()
    onosinfo = OnosInfo()
    odlinfo = ODLInfo()

# reverse replace
def rreplace(self, old, new, *max):
    count = len(self)
    if max and str(max[0]).isdigit():
        count = max[0] 
        while count:
            index = self.rfind(old)
            if index >= 0:
                chunk = self.rpartition(old)
                self = chunk[0] + new + chunk[2] 
                count -= 1
    return self

"strategy(str) --> strategy(Strategy Object)"
def strategy_process(strategy_str):
    strategy = Strategy()
    strategy_str = strategy_str.replace('[', '',1) 
    strategy_str = rreplace(strategy_str,']','',1)
    strategy_slice = strategy_str.split(",",maxsplit=3)
    strategy.priority = strategy_slice[0]
    strategy.pkt_type = strategy_slice[1]
    strategy.field = strategy_slice[2]
    action_list_str = strategy_slice[3]
    strategy.action = action_list_str
    return strategy

def msg_length_extract(header):
    length_bytes = header[2:4]
    length = int.from_bytes(length_bytes,"big")
    return length

class Channel:
    """OpenFlow channel"""

    filter_func = None
    def __init__(self, queue, c2s_list,s2c_list,port_to_dpid_mapper,peername,switch_handler=None, switch_writer=None, controller_handler=None, controller_writer=None,logger_name = ""):
        """init
        Args:
            queue (asyncio.Queue) : queue to store packet
            switch_handler (SwitchHandler) :
            switch_writer (asyncio.StreamWriter) :
            controller_handler (ControllerHandler) :
            controller_writer (asyncio.StreamWriter) :
        """

        self.q_all = queue
        self.c2s_list = c2s_list
        self.s2c_list = s2c_list
        self.port_to_dpid_mapper = port_to_dpid_mapper
        self.peername = peername
        self.logger = getLogger(logger_name+"." + __name__)

        self._switch_handler = switch_handler
        self.switch_writer = switch_writer
        self._controller_handler = controller_handler
        self.controller_writer = controller_writer

    def set_switch(self, switch_handler, switch_writer):
        """set switch handler to send switch
        Args:
            switch_handler (SwitchHandler) :
            switch_writer (asyncio.StreamWriter) :
        """
        self._switch_handler = switch_handler
        self.switch_writer = switch_writer

    def set_controller(self, controller_handler, controller_writer):
        """set controller handler to send controller
        Args:
            controller_handler (ControllerHandler) :
            controller_writer (asyncio.StreamWriter) :
        """
        self._controller_handler = controller_handler
        self.controller_writer = controller_writer

    def _filter(self, data, switch2controller):
        """On Packet
        Args:
            data (bytes) :
            switch2controller (bool) :

        Returns:
            bytes
        """
        cls = self.__class__
        if cls.filter_func:
            data = cls.filter_func(data, switch2controller)
        return data
    
    
    def get_header(self,data):
        header = tuple()
        version = int.from_bytes(data[0:1],byteorder="big")
        type = int.from_bytes(data[1:2],byteorder="big")
        length = int.from_bytes(data[2:4],byteorder="big")
        xid = int.from_bytes(data[4:8],byteorder="big")
        header = (version,type,length,xid)
        return header

    async def data_process(self,data,strategy,controller_info_class):

        global exec_flag
        global ryu_exec_flag
        global fl_exec_flag
        global onos_exec_flag
        global odl_exec_flag
        processed_data = data
        msg_type = ofp.message.parse_header(data)[1]
        if exec_flag == False:
            if type(controller_info_class) == RyuInfo :
                processed_data = await self.controller_flag_process(msg_type,ryu_exec_flag,data,strategy)
            if type(controller_info_class) == FLInfo :
                processed_data = await self.controller_flag_process(msg_type,fl_exec_flag,data,strategy)
            if type(controller_info_class) == OnosInfo :
                processed_data = await self.controller_flag_process(msg_type,onos_exec_flag,data,strategy)
            if type(controller_info_class) == ODLInfo :
                processed_data = await self.controller_flag_process(msg_type,odl_exec_flag,data,strategy)
        return processed_data
    
    async def controller_flag_process(self,msg_type,controller_exec_flag,data,strategy):
        global exec_finished_flag
        processed_data = data
        if controller_exec_flag == False:
            "deal the bizarre msg_type"
            msg_name = openflow_type_name(msg_type)
            if msg_name is not None:
                sub_type = "of_"+ofp.message.parse_message(data).__class__.__name__
                if msg_name == "of_hello":
                    processed_data = await asyncio.wait_for(
                        self.action_switch_case(strategy, data, processed_data),
                        timeout=ACTION_TIMEOUT_SECONDS,
                    )
                    exec_finished_flag = True
                elif msg_name == strategy.pkt_type :
                    if self.port_to_dpid_mapper[self.peername[1]] == 1:
                        processed_data = await asyncio.wait_for(
                            self.action_switch_case(strategy, data, processed_data),
                            timeout=ACTION_TIMEOUT_SECONDS,
                        )
                        exec_finished_flag = True
                elif msg_name == "of_multipart_reply" and strategy.pkt_type == sub_type:
                    if self.port_to_dpid_mapper[self.peername[1]] == 1:
                        processed_data = await asyncio.wait_for(
                            self.action_switch_case(strategy, data, processed_data),
                            timeout=ACTION_TIMEOUT_SECONDS,
                        )
                        exec_finished_flag = True
        return processed_data

    async def action_switch_case(self,strategy,data,processed_data):
        action_list = strategy.action.split("|")
        for item in action_list:
            action_type = item.split(",",1)[0]
            if action_type == "DUP":
                par_str = item.split(",",1)[1]
                par = int(par_str.split("=")[1])
                for i in range(0,par-1):
                    processed_data = processed_data + data
                self.logger.debug("sent data to controller: {}".format(processed_data))
            elif action_type == "DROP":
                processed_data = bytes()
            elif action_type == "DELAY":
                par_str = item.split(",",1)[1]
                par = int(par_str.split("=")[1])
                if not 0 <= par <= MAX_DELAY_SECONDS:
                    raise ValueError(
                        "DELAY must be between 0 and {} seconds".format(MAX_DELAY_SECONDS)
                    )
                delay_state = await DELAY_ACTION_LIMITER.acquire()
                try:
                    await asyncio.sleep(par)
                finally:
                    DELAY_ACTION_LIMITER.release(delay_state)
                self.logger.debug("sent data to controller: {}".format(data))
                processed_data = data
            elif action_type == "MOD":
                # field = strategy.field
                field = re.findall('field=\(.*?\)',item.split(",",1)[1])[0]
                field = field.split("=")[1]
                field = field.replace('(', '')
                field = field.replace(')', '')
                value = re.findall('val=\(.*?\)',item.split(",",1)[1])[0]
                value = value.split("=")[1]
                value = value.replace('(', '')
                value = value.replace(')', '')
                of_msg_data = ofp.message.parse_message(data)
                """'openflow msg' object is not subscriptable"""
                if 'match' in field:
                    of_msg_data = match_struct_process(of_msg_data,field,value)
                elif 'entries' in field:
                    of_msg_data = entries_struct_process(of_msg_data,field,value)
                elif is_number(value):
                    setattr(of_msg_data,field,int(value,16))
                else:
                    if field == "data":
                        setattr(of_msg_data,field,string_to_bytes(value))
                    else:
                        setattr(of_msg_data,field,value)
                processed_data = of_msg_data.pack()
                self.logger.debug("sent data to controller: {}".format(data))
            elif action_type == "DEL":
                block = re.findall('field=\(.*?\)',item.split(",",1)[1])[0]
                block = block.split("=")[1]
                block = block.replace('(', '')
                block = block.replace(')', '')
                of_msg_data = ofp.message.parse_message(data)
                if 'match' in block:
                    of_msg_data = match_struct_del_process(of_msg_data,block)
                elif 'entries' in block:
                    of_msg_data = entries_struct_del_process(of_msg_data,block)
                else:
                    of_msg_data.__dict__[block] = bytes()

                processed_data = of_msg_data.pack()
            elif action_type == "ADD":
                block = re.findall('field=\(.*?\)',item.split(",",1)[1])[0]
                block = block.split("=")[1]
                block = block.replace('(', '')
                block = block.replace(')', '')
                value = re.findall('val=\(.*?\)',item.split(",",1)[1])[0]
                value = value.split("=")[1]
                value = value.replace('(', '')
                value = value.replace(')', '')
                value = parse_generated_mapping(value)
                of_msg_data = ofp.message.parse_message(data)
                if 'match' in block:
                    of_msg_data = match_struct_add_process(of_msg_data,value)
                elif 'entries' in block:
                    of_msg_data = entries_struct_add_process(of_msg_data,value,block) 
                processed_data = of_msg_data.pack()
            elif action_type == "BUILD":
                build_type = re.findall('type=\(.*?\)',item.split(",",1)[1])[0]
                build_type = build_type.split("=")[1]
                build_type = build_type.replace('(', '')
                build_type = build_type.replace(')', '')
                build_type = build_type.split("_",1)[1]
                value = re.findall('val=\(.*?\)',item.split(",",1)[1])[0]
                value = value.split("=")[1]
                value = value.replace('(', '')
                value = value.replace(')', '')
                value = parse_generated_mapping(value)
                if len(data) >= 8:
                    # why need build ? It seems that build don't need to parse
                    built_msg = build_msg(build_type,value)
                    processed_data = data + built_msg
                # drop bytes -> 0 , then build
                else:
                    built_msg = build_msg(build_type,value)
                    processed_data = built_msg
            data = processed_data
        return processed_data

    async def controller_result_compare(self,controller_info_class):
        global exec_flag
        global ryu_exec_flag
        global fl_exec_flag
        global onos_exec_flag
        global odl_exec_flag
        global same_message_process_flag
        if type(controller_info_class) == RyuInfo :                
            ryu_exec_flag = True
            same_message_process_flag = True
        elif type(controller_info_class) == FLInfo :
            fl_exec_flag = True
            same_message_process_flag = True
        elif type(controller_info_class) == OnosInfo :
            onos_exec_flag = True
            same_message_process_flag = True
        elif type(controller_info_class) == ODLInfo :
            odl_exec_flag = True
            same_message_process_flag = True
        if ryu_exec_flag == True and fl_exec_flag == True and onos_exec_flag == True and odl_exec_flag == True:
            exec_flag = True
        if self._switch_handler is not None:
            self._switch_handler.notify_injection_complete()

    async def send_to_controller(self, data, strategy,switch_handler,controller_info_class,controller_result=None):
        """set data and sent to controller

        Args:
            data (bytes) : data that is sent to controller

        Returns:
            int : -1 if failed to send
        """
        if controller_result is None:
            controller_result = []
        global exec_flag
        global ryu_exec_flag
        global fl_exec_flag

        if not self.is_closing():
            filtered_data = self._filter(data, switch2controller=True)
            await self._put_queue_all(filtered_data, switch2controller=True)
            try:
                msg_type = ofp.message.parse_header(filtered_data)[1]
            except ProtocolError as error:
                self.logger.warning(
                    "Skipping malformed switch-to-controller frame: %s",
                    error,
                )
                return -1
            if msg_type == 6:
                try:
                    features_reply = ofp.message.parse_message(filtered_data)
                except ProtocolError as error:
                    self.logger.warning(
                        "Skipping malformed features reply: %s",
                        error,
                    )
                    return -1
                self.port_to_dpid_mapper[self.peername[1]]=features_reply.__dict__['datapath_id']
            msg_name = openflow_type_name(msg_type)
            if msg_name is not None:
                if msg_name == "of_packet_in":
                    try:
                        prased_data = ofp.message.parse_message(filtered_data)
                        self.s2c_list.append(prased_data.__dict__)
                    except:
                        pass
            processed_data = await self.data_process(filtered_data,strategy,controller_info_class)
            await self._controller_handler.send_to_controller(self.controller_writer, processed_data)
            
            if controller_info_class != None:
                controller_info_class.switches_after_test  = set(switch_handler.switches)
                run_coroutine_in_thread(
                    collect_and_compare(
                        controller_info_class,
                        controller_result,
                        self.controller_result_compare,
                    ),
                    name="{}-after-rest".format(
                        controller_info_class.controller_result.controller_type
                    ),
                )
            self.logger.debug("set data and sent to controller : {}".format(processed_data))
            return 0
        else:
            self.logger.warning("Failed to send to controller : {}".format(data))
            return -1 
    
    async def send_to_switch(self, data):
        """set data and sent to switch

        Args:
            data (bytes) : data that is sent to switch

        Returns:
            int : -1 if failed to send
        """
        if not self.is_closing():
            filtered_data = self._filter(data, switch2controller=False)
            try:
                msg_type = ofp.message.parse_header(data)[1]
            except ProtocolError as error:
                self.logger.warning(
                    "Skipping malformed controller-to-switch frame: %s",
                    error,
                )
                return -1
            if openflow_type_name(msg_type) == "of_packet_out":
                try:
                    prased_data = ofp.message.parse_message(data)
                    self.c2s_list.append(prased_data.__dict__)
                except ProtocolError as error:
                    self.logger.warning(
                        "Skipping malformed packet-out frame: %s",
                        error,
                    )
                    return -1
            await self._put_queue_all(filtered_data, switch2controller=False)
            await self._switch_handler.send_to_switch(self.switch_writer, filtered_data)
            self.logger.debug("set data and sent to switch : {}".format(filtered_data))
            return 0
        else:
            self.logger.warning("Failed to send to switch : {}".format(data))
            return -1
    
    async def _put_queue_all(self, data, switch2controller):
        """put data as message

        Args:
            data (bytes) : data
            switch2controller (bool) : Was the data sent from switch to controller?
        """
        timestamp = datetime.now().timestamp()
        local_ip, local_port = self.switch_writer.get_extra_info('peername')
        remote_ip, remote_port = self.controller_writer.get_extra_info('peername')
        msg = OFMsg(timestamp, local_ip, remote_ip, local_port, remote_port, data, switch2controller)
        await self.q_all.put(msg)

    def is_closing(self):
        """Is this channel closing?

        Returns:
            bool : Is this channel established?
        """
        is_closing = True
        if self.switch_writer is not None and self.controller_writer is not None\
                and self._switch_handler is not None and self._controller_handler is not None:
            is_closing = self.switch_writer.is_closing() or self.controller_writer.is_closing()

        if is_closing:
            self.logger.debug("is_closing is {}, s writer is {}, c writer is {}, s handler is {}, c handler is {},"
                              " s writer close? {}, c writer close? {}"
                              .format(is_closing, self.switch_writer is not None, self.controller_writer is not None,
                                      self._switch_handler is not None, self._controller_handler is not None,
                                      self.switch_writer.is_closing(), self.controller_writer.is_closing()))
        return is_closing
    
    @classmethod
    def filter(cls, func):
        """decorator"""
        def wrapper(data, switch2controller):
            data = func(data, switch2controller)
            return data

        cls.filter_func = wrapper
        return wrapper

class ChannelManager:
    """Channel Manager
    * This has queue that stores all data and gives the queue to api_module
    * This creates new channel

    Attributes:
        q_all (asyncio.Queue) : all data (from switch and controller)
        logger (Logger) : logger
        has_switch_join (bool) : True if a switch has join
        has_controller_join (bool) : True if a controller has join
        controller_handler (ControllerHandler) : client communicating with controller
    """

    def __init__(self, loop, controller_ip='127.0.0.1', controller_port=6633,logger_name="",controller_type=""):
        """init

        Args:
            loop (asyncio.AbstractEventLoop) : event loop
            controller_ip (str) : controller ip
            controller_port (int) : controller port
        """
        self.loop = loop
        self.q_all = asyncio.Queue(maxsize=CAPTURE_QUEUE_MAXSIZE, loop=self.loop)
        self.logger = getLogger(logger_name+"." + __name__)

        self.has_switch_join = False
        self.has_controller_join = False
        
        self.controller_type = controller_type

        self.controller_handler = ControllerHandler(controller_ip, controller_port, loop, self,logger_name=logger_name)
        
        self.c2s_list = []
        self.s2c_list = []
        self.port_to_dpid_mapper = {}

    def clear_runtime_state(self):
        """Clear accumulated per-case diagnostic/capture state."""
        self.c2s_list.clear()
        self.s2c_list.clear()
        self.port_to_dpid_mapper.clear()
        while True:
            try:
                self.q_all.get_nowait()
            except asyncio.QueueEmpty:
                break

    async def create_channel(self, switch_handler, switch_writer,port_to_dpid_mapper,peername):
        """create openflow channel

        Args:
            switch_handler (SwitchHandler) : switch connection handler
            switch_writer (StreamWriter) : switch writer

        Returns:
            Channel or None : OpenFlow channel. If the controller cannot be connected, return None.
        """
        try:
            channel = Channel(self.q_all,self.c2s_list,self.s2c_list,port_to_dpid_mapper,peername)
            controller_writer = await self.controller_handler.open_connection(channel)
            if controller_writer:
                channel.set_switch(switch_handler, switch_writer)
                channel.set_controller(self.controller_handler, controller_writer)
                return channel
            else:
                self.logger.debug("no connectable controller")
                return None
        except Exception as e:
            raise

    def get_queue_all_data(self):
        """queue for all traffic data

        Returns:
            asyncio.Queue
        """
        return self.q_all

    def _has_open_channel(self):
        has_open_channel = self.has_switch_join and self.has_controller_join
        return has_open_channel

class SwitchHandler:
    """server communicating with switches

    Attributes:
        host (str) : switch ip
        port (int) : switch port
        loop (asyncio.AbstractEventLoop) : event loop
        channel_manager (ChannelManager) : channel manager
        logger (Logger) : logger
        switches (set) : switch set
    """
    
    def __init__(self, host, port, loop, channel_manager,logger_name,controller_type,strategy_queue,result_queue=None):
        """init SwitchHandler

        Args:
            host (str) : switch ip
            port (int) : switch port
            loop (asyncio.AbstractEventLoop) :
            channel_manager (ChannelManager) :
        """
        if result_queue is None:
            result_queue = []
        self.host = host
        self.port = port
        self.loop = loop
        self.channel_manager = channel_manager
        self.logger = getLogger(logger_name+"." + __name__)
        
        self.contoller_type = controller_type

        self.switches = set()
        self.disconnected_switches = []
        self.port_to_dpid_mapper = {}
        self.channels = {}
        self.pending_injection = None
        # Each controller proxy must snapshot its own first target message.  A
        # module-global gate races the four controller threads and leaves later
        # arrivals without a result record.
        self.strategy_processing_started = False
        self.strategy_queue = strategy_queue
        self.controller_result_queue = result_queue

    def clear_runtime_state(self):
        """Drop stale switch/channel bookkeeping between strategies."""
        self.switches.clear()
        self.disconnected_switches.clear()
        self.port_to_dpid_mapper.clear()
        self.channels.clear()
        if self.pending_injection is not None and not self.pending_injection.done():
            self.pending_injection.cancel()
        self.pending_injection = None
        self.strategy_processing_started = False

    async def start_server(self):
        """start server"""
        server = await asyncio.start_server(self.handle_switch, host=self.host, port=self.port)
        self.logger.info("Server on {}".format(server.sockets[0].getsockname()))

        async with server:
            self.logger.info("Server serve forever {}".format(server.sockets[0].getsockname()))
            await server.serve_forever()
        
    async def handle_switch(self, reader, writer):
        """Accepting connections from switches

        This creates a channel and receives data from the switch.
        This tries to send the received data to the controller, if the connection is established.
        If the connection is not established, the data is discarded.

        Args:
            reader (asyncio.StreamReader) :
            writer (asyncio.StreamWriter) :

        Returns:

        """
        peername = writer.get_extra_info('peername')
        self.logger.info("Client {} is connected".format(peername))
        self.switches.add(peername)
        self.port_to_dpid_mapper[peername[1]] = 0
        self.channel_manager.has_switch_join = True

        channel = await self.channel_manager.create_channel(self, writer,self.port_to_dpid_mapper,peername)
        if channel is None:
            writer.close()
            return
        self.channels[peername] = channel
        stream_buffer = OpenFlowStreamBuffer()

        global strategy_str
        global strategy
        if not self.strategy_queue.if_empty():
            strategy_str = self.strategy_queue.dequeue()
            if strategy_str != "":
                strategy = strategy_process(strategy_str)
        try:
            while True:
                self.logger.debug("waiting data ......")
                # 64000 is default buffer size
                data = await reader.read(64000)                
                if not self.strategy_queue.if_empty():
                    strategy_str = self.strategy_queue.dequeue()
                    strategy = strategy_process(strategy_str)
                self.logger.debug("read {}".format(data))
                if not data:
                    self.logger.debug("no data from switch read")
                    remainder = stream_buffer.discard_incomplete()
                    if remainder:
                        self.logger.warning(
                            "Discarding %d-byte incomplete switch OpenFlow frame at EOF",
                            len(remainder),
                        )
                    break
                if not channel.is_closing():
                    for data_item in stream_buffer.feed(data):
                        await self.data_process(data_item,channel,strategy,peername)
                else:
                    self.logger.debug("the channel is closing")
                    break
            await asyncio.sleep(0.01)
        except BrokenPipeError as e:
            self.logger.error("Failed to read: {}".format(str(e)))
        except ConnectionResetError as e:
            self.logger.error("Failed to read: {}".format(str(e)))
        except Exception as e:
            self.logger.error("Failed to read: {}".format(str(e)))
            raise
        finally:
            self.logger.info("Close the connection and do exit processing")
            if peername in self.switches:
                if self.contoller_type == "floodlight":
                    self.disconnected_switches.append(peername)
                    flinfo.controller_result.switches_change = ('remove',len(self.disconnected_switches),self.disconnected_switches)
                elif self.contoller_type == "ryu":
                    self.disconnected_switches.append(peername)
                    ryuinfo.controller_result.switches_change = ('remove',len(self.disconnected_switches),self.disconnected_switches)
                elif self.contoller_type == "onos":
                    self.disconnected_switches.append(peername)
                    onosinfo.controller_result.switches_change = ('remove',len(self.disconnected_switches),self.disconnected_switches)
                elif self.contoller_type == "odl":
                    self.disconnected_switches.append(peername)
                    odlinfo.controller_result.switches_change = ('remove',len(self.disconnected_switches),self.disconnected_switches)
                self.switches.remove(peername)
                del self.port_to_dpid_mapper[peername[1]]
            if self.channels.get(peername) is channel:
                self.channels.pop(peername, None)
            if len(self.switches) == 0:
                self.channel_manager.has_switch_join = False
            writer.close()

    async def inject_switch_message(
        self,
        datapath_id,
        data,
        strategy_string,
        wait_timeout_seconds,
    ):
        """Inject one legal switch-originated frame on an established channel."""
        global same_message_process_flag

        strategy = strategy_process(strategy_string)
        if strategy.pkt_type != "of_echo_request" or strategy.action != "DUP,n=1":
            raise ValueError(
                "legal echo injection requires of_echo_request with DUP,n=1"
            )
        if openflow_type_name(ofp.message.parse_header(data)[1]) != "of_echo_request":
            raise ValueError("injected frame must be an OpenFlow echo request")

        deadline = self.loop.time() + wait_timeout_seconds
        while not same_message_process_flag:
            remaining = deadline - self.loop.time()
            if remaining <= 0:
                raise asyncio.TimeoutError(
                    "timed out waiting for the previous controller snapshot"
                )
            await asyncio.sleep(min(0.01, remaining))

        matching_channels = []
        for peername, channel in tuple(self.channels.items()):
            if (
                self.port_to_dpid_mapper.get(peername[1]) == datapath_id
                and not channel.is_closing()
            ):
                matching_channels.append((peername, channel))
        if len(matching_channels) != 1:
            raise RuntimeError(
                "expected one open switch channel for datapath {}, found {}".format(
                    datapath_id,
                    len(matching_channels),
                )
            )

        peername, channel = matching_channels[0]
        completion = self.loop.create_future()
        if self.pending_injection is not None and not self.pending_injection.done():
            raise RuntimeError("another injected control is still pending")
        self.pending_injection = completion
        try:
            await self.data_process(data, channel, strategy, peername)
            remaining = deadline - self.loop.time()
            if remaining <= 0:
                raise asyncio.TimeoutError(
                    "timed out before controller comparison completed"
                )
            await asyncio.wait_for(completion, timeout=remaining)
        finally:
            if self.pending_injection is completion:
                self.pending_injection = None

    def notify_injection_complete(self):
        """Complete an injected control on the proxy's owning event loop."""
        try:
            self.loop.call_soon_threadsafe(self._complete_pending_injection)
        except RuntimeError:
            self.logger.warning("proxy loop closed before injection completion")

    def _complete_pending_injection(self):
        completion = self.pending_injection
        if completion is not None and not completion.done():
            completion.set_result(None)

    async def send_to_switch(self, writer, data):
        """send data to switch if queue has data

        Args:
            writer (asyncio.StreamWriter) :
            data (bytes) : data from controller

        Returns:

        """
        try:
            if not writer.is_closing():
                writer.write(data)
                await writer.drain()
                self.logger.debug("sent data to switch: {}".format(data))
            else:
                self.logger.debug("channel is closed")
        except ConnectionResetError as e:
            self.logger.info("Connection reset: {}".format(str(e)))

    async def data_process(self,data,channel,strategy,peername):
        tasks = []
        
        global exec_flag
        global ryu_exec_flag
        global fl_exec_flag
        global onos_exec_flag
        global odl_exec_flag
        global compare_different_controller

        loop = asyncio.get_running_loop()
        try:
            msg_type = ofp.message.parse_header(data)[1]
        except ProtocolError as error:
            self.logger.warning(
                "Skipping malformed switch frame before controller processing: %s",
                error,
            )
            return
        sub_type = ""
        msg_name = openflow_type_name(msg_type)
        if msg_name == 'of_multipart_reply':
            try:
                sub_type = "of_"+ofp.message.parse_message(data).__class__.__name__
            except ProtocolError:
                pass
        new_task = loop.create_task(channel.send_to_controller(data,strategy,None,None,self.controller_result_queue))
        print("fl_exec_flag :",fl_exec_flag,"ryu_exec_flag",ryu_exec_flag,"onos_exec_flag",onos_exec_flag,"odl_exec_flag",odl_exec_flag)
        if msg_type < 30 and exec_flag == False:
            if msg_name == 'of_multipart_reply' and sub_type == strategy.pkt_type and not self.strategy_processing_started and self.port_to_dpid_mapper[peername[1]] == 1 :
                self.controller_process_case(new_task,loop,channel,data,strategy)
            elif msg_name == strategy.pkt_type and not self.strategy_processing_started and self.port_to_dpid_mapper[peername[1]] == 1 :
                self.controller_process_case(new_task,loop,channel,data,strategy)
            elif msg_name == strategy.pkt_type == "of_hello" and not self.strategy_processing_started:
                self.controller_process_case(new_task,loop,channel,data,strategy)
            elif msg_name == strategy.pkt_type and msg_name in ("of_features_reply", "of_get_config_reply"):
                self.controller_process_case(new_task,loop,channel,data,strategy)
            else:
                await new_task
        elif exec_flag == True and compare_different_controller == False:
            print("Floodlight Info:")
            flinfo.controller_result.to_str()
            print("Ryu Info:")
            ryuinfo.controller_result.to_str()
            print("Onos Info:")
            onosinfo.controller_result.to_str()
            print("ODL Info:")
            odlinfo.controller_result.to_str()
            if self.contoller_type == "ryu":
                print("ryu controller result queue",self.controller_result_queue)
            elif self.contoller_type == "floodlight":
                print("fl controller result queue",self.controller_result_queue)
            elif self.contoller_type == "onos":
                print("onos controller result queue",self.controller_result_queue)
            elif self.contoller_type == "odl":
                print("odl controller result queue",self.controller_result_queue)

            difference1 = ryuinfo.controller_result.controller_compare(flinfo.controller_result)
            difference2 = ryuinfo.controller_result.controller_compare(onosinfo.controller_result)
            difference3 = ryuinfo.controller_result.controller_compare(odlinfo.controller_result)
            difference = difference1 or difference2 or difference3
            print("difference :",difference)
            if self.controller_result_queue.size() != 0:
                await asyncio.sleep(0.5)
                compare_different_controller = True
        else:
            tasks.append(new_task)
            await asyncio.gather(*tasks)
    
    def controller_process_case(self,new_task,loop,channel,data,strategy):
        self.strategy_processing_started = True
        print("exec_flag:",exec_flag,"compare_different_controller:",compare_different_controller)
        if self.contoller_type == "floodlight" and fl_exec_flag == False:
            global flinfo
            flinfo.switches_before_test = set(self.switches)
            new_task.cancel()
            run_coroutine_in_thread(
                flinfo.getSwitchInfoBeforeExec(loop,channel,data,strategy,flinfo,self),
                name="floodlight-before-rest",
            )
        elif self.contoller_type == "ryu" and ryu_exec_flag == False:
            global ryuinfo
            ryuinfo.switches_before_test = set(self.switches)
            new_task.cancel()
            run_coroutine_in_thread(
                ryuinfo.getSwitchInfoBeforeExec(loop,channel,data,strategy,ryuinfo,self),
                name="ryu-before-rest",
            )
        elif self.contoller_type == "onos" and onos_exec_flag == False:
            global onosinfo
            onosinfo.switches_before_test = set(self.switches)
            new_task.cancel()
            run_coroutine_in_thread(
                onosinfo.getSwitchInfoBeforeExec(loop,channel,data,strategy,onosinfo,self),
                name="onos-before-rest",
            )
        elif self.contoller_type == "odl" and odl_exec_flag == False:
            global odlinfo
            odlinfo.switches_before_test = set(self.switches)
            new_task.cancel()
            run_coroutine_in_thread(
                odlinfo.getSwitchInfoBeforeExec(loop,channel,data,strategy,odlinfo,self),
                name="odl-before-rest",
            )

    def data_split(self,data,data_list):
        data_list.extend(split_openflow_messages(data))

class ControllerHandler:
    """client communicating with controller

    Attributes:
        host (str) :
        port (int) :
        loop (asyncio.AbstractEventLoop) :
        channel_manager (ChannelManager) :
    """
    def __init__(self, host, port, loop, channel_manager,logger_name):
        """init SwitchHandler

        Args:
            host (str) : controller ip address
            port (int) : controller listen port
            loop (asyncio.AbstractEventLoop) : event loop
            channel_manager (ChannelManager) : channel manager
        """
        self.host = host
        self.port = port
        self.loop = loop
        self.channel_manager = channel_manager
        self.exec_flag = False
        self.logger = getLogger(logger_name+"." + __name__)

        self.controllers = set()

    async def open_connection(self, channel):
        """try to connect to controller

        Args:
            channel (Channel) :

        Returns:
            asyncio.StreamWriter or None : if succeeded to connect, return writer, else None
        """
        try:
            reader, writer = await asyncio.open_connection(host=self.host, port=self.port, loop=self.loop)
            asyncio.ensure_future(self.handle_controller(reader, writer, channel))
        except ConnectionRefusedError as e:
            self.logger.error("Failed to connect to controller : {}".format(str(e)))
            return None
        else:
            return writer

    async def handle_controller(self, reader, writer, channel):
        """handle controller connection

        Args:
            reader (asyncio.StreamReader) :
            writer (asyncio.StreamWriter) :
            channel (Channel) :
        """
        peername = writer.get_extra_info('peername')
        self.logger.info("connected Controller {}".format(peername))
        self.controllers.add(peername)
        self.channel_manager.has_controller_join = True
        stream_buffer = OpenFlowStreamBuffer()
        try:
            while True:
                self.logger.debug("waiting data ......")
                data = await reader.read(64000)
                self.logger.debug("read {}".format(data))
                if not data:
                    self.logger.debug("no data from controller read")
                    remainder = stream_buffer.discard_incomplete()
                    if remainder:
                        self.logger.warning(
                            "Discarding %d-byte incomplete controller OpenFlow frame at EOF",
                            len(remainder),
                        )
                    break
                if not channel.is_closing():
                    for data_item in stream_buffer.feed(data):
                        await channel.send_to_switch(data_item)
                else:
                    self.logger.debug("the channel is close")
                    if channel.controller_writer is not None:
                        break
                await asyncio.sleep(0.01)
        except Exception as e:
            self.logger.error("Failed to read: {}".format(str(e)))
            raise
        finally:
            self.logger.info("Close the connection and do exit processing")
            if peername in self.controllers:
                self.controllers.remove(peername)
            if len(self.controllers) == 0:
                self.channel_manager.has_controller_join = False
            writer.close()
            try:
                await asyncio.wait_for(writer.wait_closed(), timeout=0.5)
            except (Exception, asyncio.TimeoutError):
                pass

    async def send_to_controller(self, writer, data):
        """send data to controller if queue has data

        Args:
            writer (asyncio.StreamWriter) :
            data (bytes) :
        """

        try:
            if not writer.is_closing():
                    writer.write(data)
                    await writer.drain()
                    self.logger.debug("sent data to controller: {}".format(data))
            else:
                self.logger.debug("channel is closed")
        except ConnectionResetError as e:
            self.logger.info("Connection reset: {}".format(str(e)))
        except Exception as e:
            self.logger.error("Connection error: {}".format(str(e)))
            raise e

    def data_split(self,data,data_list):
        data_list.extend(split_openflow_messages(data))
