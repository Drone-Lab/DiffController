import argparse
import ast
import datetime
import asyncio
import math
from logging import getLogger, DEBUG, StreamHandler, Formatter, handlers, INFO
import queue
import subprocess
import threading
from threading import Lock,Thread
import time,os,sys
from pathlib import Path

sys.path.append(os.getcwd()+"/generation")
sys.path.append(os.getcwd()+"/networkcontrol")
sys.path.append(os.getcwd()+"/DifferenceAnalyzer")
sys.path.append(os.getcwd()+"/DifferenceStrategies")
import socket
from StrategyQueue import StrategyQueue

from OpenFlowProxy.proxy import (
	ChannelManager,
	SwitchHandler,
	build_legal_echo_request,
	come_back_to_init_state,
	strategy_process,
)
from OpenFlowProxy.observable import ObservableData
from capture.capture import CaptureBase, SimpleCapture
from DifferenceAnalyzer.ControllerResQueue import ControllerResQueue
from networkcontrol.mininet_runner import MininetControl
from DifferenceAnalyzer.DifferenceAnalyzer import DifferenceAnalyzer
import faulthandler;faulthandler.enable()


# logger = getLogger("ofcapture")
default_logfile = "log/" + "ofcapture-" + datetime.datetime.now().strftime('%Y-%m-%d-%H-%M') + ".log" 

# global var
wait_exec_controller_strategy = StrategyQueue()
finished_controller_strategy = StrategyQueue()

DEFAULT_STRATEGY_RESULT_TIMEOUT_SECONDS = 60.0
DEFAULT_GENERATOR_CONNECT_TIMEOUT_SECONDS = 30.0
RESULT_WAIT_POLL_INTERVAL_SECONDS = 0.05
MAIN_LOOP_POLL_INTERVAL_SECONDS = 0.05
MININET_START_STAGGER_SECONDS = 2.0
GENERATOR_RETRY_INTERVAL_SECONDS = 1.0
CONTROLLER_EXECUTION_TIMEOUT_SECONDS = 30.0
DEFAULT_TOPOLOGY_RESTART_DELAY_SECONDS = 5.0
DEFAULT_TOPOLOGY_SETTLE_SECONDS = 0.0
DEFAULT_TOPOLOGY_READY_TIMEOUT_SECONDS = 15.0
DEFAULT_EXPECTED_SWITCHES_PER_CONTROLLER = 2
POST_SETTLE_CONTROLS = ("none", "echo-request")
GENERATOR_DONE_GRACE_SECONDS = 0.5
CASE_CLEANUP_TIMEOUT_SECONDS = 60.0
MININET_CLEANUP_PREFIXES = ("ryu-", "fl-", "onos-", "odl-")

# Shared shutdown flag used by the generator client and the harness loop.
test_finish_flag = True
harness_failure_reason = None
case_cleanup_done = threading.Event()
case_cleanup_done.set()

def set_logger(log_level=DEBUG, filename=default_logfile, logger_name="of"):
	logger = getLogger(logger_name)
	logger.setLevel(log_level)
	formatter = Formatter(
		"%(asctime)s | %(process)d | %(name)s, %(funcName)s, %(lineno)d | %(levelname)s | %(message)s")
	handler = handlers.RotatingFileHandler(filename=filename,
										   maxBytes=16777216,
										   backupCount=2)
	handler.setLevel(log_level)
	handler.setFormatter(formatter)
	logger.addHandler(handler)
	return logger

class OFCaptureBase:
	"""OpenFlow proxy to capture

	Attributes:
		channel_manager (ChannelManager) :
		observable (Observable) : observable instance
		switch_handler (SwitchHandler) : local server
		event_loop (asyncio.EventLoop) : event loop
	"""
	def __init__(self, local_ip='127.0.0.1', local_port=3456, controller_ip='127.0.0.1', controller_port=6653,
				 event_loop=None, log_file=None, log_level=INFO,logger_name="",controller_type ="",
				 strategy_queue="",controller_result=None):
		if controller_result is None:
			controller_result = []
		self.event_loop = event_loop if event_loop else asyncio.get_event_loop()
		# TCP client
		self.channel_manager = ChannelManager(loop=self.event_loop,
												controller_ip=controller_ip,
												controller_port=controller_port,
												logger_name=logger_name)
		# observable OpenFlow message
		self.observable = ObservableData(self.channel_manager.q_all,logger_name=logger_name)

		# local server
		self.switch_handler = SwitchHandler(host=local_ip,
											port=local_port,
											loop=self.event_loop,
											channel_manager=self.channel_manager,
											logger_name=logger_name,
											controller_type = controller_type,
											strategy_queue=strategy_queue,
											result_queue=controller_result
											)

		# capture
		self.capture:CaptureBase = SimpleCapture(observable=self.observable,logger_name=logger_name)

		if log_file:
			self.logger = set_logger(log_level=log_level, filename=log_file,logger_name=logger_name)
			self.logger.info("OFCapture ready (lip={}, lport={}, cip={}, cport={}, async_queue={})".format(
			local_ip, local_port, controller_ip, controller_port, self.channel_manager.q_all
		))
	
	def start_server(self,coro:list = None):
		self.event_loop.run_until_complete(self.start_server_coro(coro))

	async def start_server_coro(self, coro: list = None):
		coro = coro if coro is not None else []
		await asyncio.gather(*[
			self.switch_handler.start_server(),
			self.observable.start_search(),
			*coro
		], loop=self.event_loop)

	def stop_server(self):
		self.event_loop.stop()
		self.event_loop.close()

	def on(self, msg_type, handler=None):
		"""
		Examples:
			# 10 represent type packet in 
			# get only packet in message
			@ofcapture.on(10)
			def packetin_handler(msg):
				print(msg)

			# get all message
			@ofcapture.on("*")
			def all_msg_handler(msg):
				print(msg)
		"""
		def set_handler(handler):
			self.capture.handlers[msg_type] = handler
			return handler
		if handler is None:
			return set_handler
		set_handler(handler)

	def proxy_reset(self):
		come_back_to_init_state()
		self._clear_runtime_state()

	def _clear_runtime_state(self):
		def clear_on_proxy_loop():
			self.channel_manager.clear_runtime_state()
			self.switch_handler.clear_runtime_state()
			if hasattr(self.capture, "clear_runtime_state"):
				self.capture.clear_runtime_state()

		if self.event_loop.is_running():
			try:
				running_loop = asyncio.get_running_loop()
			except RuntimeError:
				running_loop = None
			if running_loop is self.event_loop:
				clear_on_proxy_loop()
				return

			done = threading.Event()
			errors = []

			def guarded_clear():
				try:
					clear_on_proxy_loop()
				except Exception as error:
					errors.append(error)
				finally:
					done.set()

			self.event_loop.call_soon_threadsafe(guarded_clear)
			if not done.wait(2.0):
				if hasattr(self, "logger"):
					self.logger.warning("Timed out while clearing proxy runtime state")
				return
			if errors:
				raise errors[0]
			return

		clear_on_proxy_loop()


def _positive_seconds(value):
	seconds = float(value)
	if not math.isfinite(seconds) or seconds <= 0:
		raise argparse.ArgumentTypeError("must be positive")
	return seconds


def _nonnegative_seconds(value):
	seconds = float(value)
	if not math.isfinite(seconds) or seconds < 0:
		raise argparse.ArgumentTypeError("must be non-negative")
	return seconds


def _port_number(value):
	port = int(value)
	if not 1 <= port <= 65535:
		raise argparse.ArgumentTypeError("must be in [1, 65535]")
	return port


def _positive_integer(value):
	number = int(value)
	if number <= 0:
		raise argparse.ArgumentTypeError("must be positive")
	return number


def _nonempty(value):
	if not value:
		raise argparse.ArgumentTypeError("must not be empty")
	return value


def get_args(argv=None):
	parser = argparse.ArgumentParser()
	parser.add_argument('-v', '--verbose', action='store_true')
	parser.add_argument(
		'--log-file-prefix',
		'--log_file',
		dest='log_file_prefix',
		help="legacy proxy log prefix; defaults to OUTPUT_DIR/logs",
		default=None,
	)
	parser.add_argument('--output-dir', type=Path, default=Path('DifferenceStrategies'))
	parser.add_argument('--generator-host', type=_nonempty, default='127.0.0.1')
	parser.add_argument('--generator-port', type=_port_number, default=3333)
	parser.add_argument(
		'--generator-connect-timeout-seconds',
		type=_positive_seconds,
		default=DEFAULT_GENERATOR_CONNECT_TIMEOUT_SECONDS,
	)
	parser.add_argument('--proxy-bind-host', type=_nonempty, default='127.0.0.1')
	parser.add_argument('--ryu-proxy-port', type=_port_number, default=3456)
	parser.add_argument('--floodlight-proxy-port', type=_port_number, default=3457)
	parser.add_argument('--onos-proxy-port', type=_port_number, default=3458)
	parser.add_argument('--opendaylight-proxy-port', type=_port_number, default=3459)
	parser.add_argument('--ryu-controller-host', type=_nonempty, default='127.0.0.1')
	parser.add_argument('--ryu-controller-port', type=_port_number, default=16653)
	parser.add_argument('--floodlight-controller-host', type=_nonempty, default='127.0.0.1')
	parser.add_argument('--floodlight-controller-port', type=_port_number, default=16654)
	parser.add_argument('--onos-controller-host', type=_nonempty, default='127.0.0.1')
	parser.add_argument('--onos-controller-port', type=_port_number, default=16655)
	parser.add_argument('--opendaylight-controller-host', type=_nonempty, default='127.0.0.1')
	parser.add_argument('--opendaylight-controller-port', type=_port_number, default=16656)
	parser.add_argument('--topology-file', type=_nonempty, default='two_switch_four_host.py')
	parser.add_argument('--topology-name', type=_nonempty, default='mytopo')
	parser.add_argument(
		'--mininet-executable',
		type=_nonempty,
		default=os.environ.get('DIFFCONTROLLER_MININET_EXECUTABLE', 'mn'),
	)
	parser.add_argument(
		'--controller-execution-timeout-seconds',
		type=_positive_seconds,
		default=CONTROLLER_EXECUTION_TIMEOUT_SECONDS,
	)
	parser.add_argument(
		'--strategy-result-timeout-seconds',
		type=_positive_seconds,
		default=DEFAULT_STRATEGY_RESULT_TIMEOUT_SECONDS,
	)
	parser.add_argument(
		'--topology-restart-delay-seconds',
		type=_nonnegative_seconds,
		default=DEFAULT_TOPOLOGY_RESTART_DELAY_SECONDS,
	)
	parser.add_argument(
		'--topology-settle-seconds',
		type=_nonnegative_seconds,
		default=DEFAULT_TOPOLOGY_SETTLE_SECONDS,
		help=(
			"start the topology without an active strategy, wait for controller "
			"state to settle, then arm the strategy"
		),
	)
	parser.add_argument(
		'--topology-ready-timeout-seconds',
		type=_positive_seconds,
		default=DEFAULT_TOPOLOGY_READY_TIMEOUT_SECONDS,
	)
	parser.add_argument(
		'--expected-switches-per-controller',
		type=_positive_integer,
		default=DEFAULT_EXPECTED_SWITCHES_PER_CONTROLLER,
	)
	parser.add_argument(
		'--post-settle-control',
		choices=POST_SETTLE_CONTROLS,
		default="none",
	)

	args = parser.parse_args(argv)
	return args

class OFCaptureThread(threading.Thread):
	def __init__(self,local_ip,local_port,controller_ip,controller_port,log_file,logger_name,controller_type,strategy_queue,result_queue=None):
		super(OFCaptureThread,self).__init__()
		self.daemon = True
		if result_queue is None:
			result_queue = []
		self.local_ip = local_ip
		self.local_port = local_port
		self.controller_ip = controller_ip
		self.controller_port = controller_port
		self.log_file = log_file
		self.logger_name = logger_name
		self.controller_type = controller_type
		self._strategy_queue = strategy_queue
		self.result_queue = result_queue
		self.lock = threading.Lock()

	def run(self):
		event_loop = asyncio.new_event_loop()
		self.ofcapture = OFCaptureBase(local_ip=self.local_ip,local_port=self.local_port,controller_ip=self.controller_ip,
			controller_port=self.controller_port,log_file=self.log_file,event_loop=event_loop,logger_name=self.logger_name,
			controller_type=self.controller_type,strategy_queue=self._strategy_queue,controller_result=self.result_queue)
		try:
			self.ofcapture.start_server()
		except KeyboardInterrupt as e:
			self.ofcapture.logger.info("keyboardInterrupt : {}".format(str(e)))
		exit()

	def proxy_reset(self):
		self.ofcapture.proxy_reset()

	def inject_legal_echo_request(
		self,
		strategy_string,
		datapath_id=1,
		timeout_seconds=CONTROLLER_EXECUTION_TIMEOUT_SECONDS,
	):
		if not hasattr(self, "ofcapture"):
			raise RuntimeError("proxy event loop is not ready")
		coroutine = self.ofcapture.switch_handler.inject_switch_message(
			datapath_id,
			build_legal_echo_request(),
			strategy_string,
			timeout_seconds,
		)
		future = asyncio.run_coroutine_threadsafe(
			coroutine,
			self.ofcapture.event_loop,
		)
		return future.result(timeout=timeout_seconds + 1.0)
	
	def restart(self):
		event_loop = asyncio.new_event_loop()
		self.ofcapture = OFCaptureBase(local_ip=self.local_ip,local_port=self.local_port,controller_ip=self.controller_ip,
			controller_port=self.controller_port,log_file=self.log_file,event_loop=event_loop,logger_name=self.logger_name,
			controller_type=self.controller_type,strategy_queue=self._strategy_queue,controller_result=self.result_queue)

def reconnect(
	addr,
	timeout_seconds=DEFAULT_GENERATOR_CONNECT_TIMEOUT_SECONDS,
	retry_interval_seconds=GENERATOR_RETRY_INTERVAL_SECONDS,
	monotonic=time.monotonic,
	sleep=time.sleep,
):
	deadline = monotonic() + timeout_seconds
	last_error = None
	while monotonic() < deadline:
		try:
			remaining = deadline - monotonic()
			sock = socket.create_connection(addr, timeout=min(5.0, remaining))
			sock.settimeout(None)
			return sock
		except Exception as e:
			last_error = e
			print("[%s] Failed to connect to strategy generator (%s:%d): %s...retrying" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),addr[0], addr[1], e))
			remaining = deadline - monotonic()
			if remaining > 0:
				sleep(min(retry_interval_seconds, remaining))
	raise TimeoutError(
		"timed out after {:.3f} seconds connecting to strategy generator {}:{}: {}".format(
			timeout_seconds,
			addr[0],
			addr[1],
			last_error,
		)
	)


def parse_wire_message(value):
	if isinstance(value, bytes):
		value = value.decode("utf-8")
	message = ast.literal_eval(value)
	if not isinstance(message, dict) or not isinstance(message.get("msg"), str):
		raise ValueError("wire message must be a mapping with a string msg field")
	return message


def wait_for_strategy_result(
	strategy,
	result_queue,
	timeout_seconds,
	poll_interval_seconds=RESULT_WAIT_POLL_INTERVAL_SECONDS,
	monotonic=time.monotonic,
	sleep=time.sleep,
):
	if timeout_seconds <= 0:
		raise ValueError("strategy result timeout must be positive")
	if poll_interval_seconds <= 0:
		raise ValueError("strategy result poll interval must be positive")

	deadline = monotonic() + timeout_seconds
	while True:
		result = result_queue.get_strategy_result(strategy)
		if result[1] != "Not finish test":
			return result, True

		remaining_seconds = deadline - monotonic()
		if remaining_seconds <= 0:
			return (
				False,
				"Harness failure: timed out after {:.3f} seconds waiting for controller result".format(timeout_seconds),
				[],
			), False
		sleep(min(poll_interval_seconds, remaining_seconds))


def wait_for_case_cleanup(cleanup_event, timeout_seconds=CASE_CLEANUP_TIMEOUT_SECONDS):
	if timeout_seconds <= 0:
		raise ValueError("case cleanup timeout must be positive")
	if cleanup_event.wait(timeout_seconds):
		return True, None
	return False, (
		"Harness failure: timed out after {:.3f} seconds waiting for prior-case cleanup"
		.format(timeout_seconds)
	)


def should_reset_networks_after_strategy(
	generation_thread,
	waiting_strategy_queue,
	grace_seconds=GENERATOR_DONE_GRACE_SECONDS,
	poll_interval_seconds=MAIN_LOOP_POLL_INTERVAL_SECONDS,
	monotonic=time.monotonic,
	sleep=time.sleep,
):
	if grace_seconds < 0:
		raise ValueError("generator done grace period must be non-negative")
	if poll_interval_seconds <= 0:
		raise ValueError("generator done poll interval must be positive")

	deadline = monotonic() + grace_seconds
	while True:
		if not test_finish_flag or not generation_thread.is_alive():
			return False
		if waiting_strategy_queue.size() != 0:
			return True
		remaining_seconds = deadline - monotonic()
		if remaining_seconds <= 0:
			return test_finish_flag
		sleep(min(poll_interval_seconds, remaining_seconds))


def analyze_successful_execution(diff_analyzer):
	diff_analyzer.ControllerResultPrint()
	diff_analyzer.compareListBuild()
	difference = diff_analyzer.diffanalysis()
	compare_list = list(diff_analyzer.compare_list)
	diff_analyzer.clear_pending_results()
	return difference, compare_list


def analyze_partial_execution(diff_analyzer):
	diff_analyzer.ControllerResultPrint()
	if diff_analyzer.OnlyExec():
		diff_analyzer.clear_pending_results()
		return False, []
	diff_analyzer.compareListBuild()
	difference = diff_analyzer.diffanalysis()
	compare_list = list(diff_analyzer.compare_list)
	diff_analyzer.clear_pending_results()
	return difference, compare_list


def connect_to_strategy_generator(
	instance,
	addr,
	num,
	sock,
	rf,
	pause_flag,
	strategy_result_timeout_seconds=DEFAULT_STRATEGY_RESULT_TIMEOUT_SECONDS,
	generator_connect_timeout_seconds=DEFAULT_GENERATOR_CONNECT_TIMEOUT_SECONDS,
	strategy_trace_file="./DifferenceStrategies/strategy_trace.txt",
	differences_file="./DifferenceStrategies/differences_strategy.txt",
): #(tester, instance, log, addr=("127.0.0.1",3333)):
	global test_finish_flag
	global harness_failure_reason
	global wait_exec_controller_strategy
	global finished_controller_strategy
	ready_flag = True
	while True:
		print("****************")
		#Ask for Next Strategy
		print("[%s] Asking for Next Strategy..." % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))))
		# todo : write log file
		try:
			if ready_flag:
				msg = {'msg':'READY','instance':"%s:%d"%(socket.gethostname(),instance)}
				send_str = "%s\n" %(repr(msg))
				sock.send(send_str.encode())
				ready_flag = False
		except Exception as e:
			print("Failed to send on socket...")
			print("e:",e)
			rf.close()
			sock.close()
			sock = reconnect(addr, generator_connect_timeout_seconds)
			rf = sock.makefile()
			ready_flag = True
			continue

		#Get Reply
		try:
			line = rf.readline()
		except Exception as e:
			print("Failed to send on socket...")
			rf.close()
			sock.close()
			sock = reconnect(addr, generator_connect_timeout_seconds)
			rf = sock.makefile()
			ready_flag = True
			continue

		if line in ("", b""):
			rf.close()
			sock.close()
			sock = reconnect(addr, generator_connect_timeout_seconds)
			rf = sock.makefile()
			ready_flag = True
			continue
		try:
			msg = parse_wire_message(line)
		except Exception as e:
			print("Ignoring invalid generator message: {}".format(e))
			continue

		if msg['msg']=="DONE":
			# Done, shutdown
			print("[%s] Finished... Shutting down..." % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))))
			test_finish_flag = False
			return
		elif msg['msg'] == "ERROR":
			harness_failure_reason = "Strategy generator failure: {}".format(
				msg.get("reason", "unspecified generator error")
			)
			print(harness_failure_reason)
			test_finish_flag = False
			return
		elif msg['msg']=="STRATEGY":
			#Test Strategy
			strategy = msg['data']
			wait_exec_controller_strategy.enqueue(strategy)
			print ("[%s] Test %d: %s" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
				finished_controller_strategy.size(), str(strategy)))
			
			# todo : write log file
			case_number = num
			res, strategy_finished = wait_for_strategy_result(
				strategy,
				finished_controller_strategy,
				strategy_result_timeout_seconds,
			)
			num+=1
			if strategy_finished:
				cleanup_finished, cleanup_error = wait_for_case_cleanup(case_cleanup_done)
				if not cleanup_finished:
					res = (False, cleanup_error, [])
					strategy_finished = False
			controller_result_str = ""
			for item in res[2]:
				controller_result_str = controller_result_str + "# Controller: " + item.controller_type+ "\n"
				controller_result_str = controller_result_str + item.to_file()
			

			write_to_file(strategy_trace_file,strategy,case_number,res[0],res[1],controller_result_str)
			if res[0] == True:
				write_to_difference_file(differences_file,strategy,case_number,res[1])

			#Return Result and Feedback
			print ("[%s] Test Result: %s, Reason: %s" %(str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),str(res[0]), res[1]))
			
			feedback = "of_hello"

			# todo : write log file

	
			try:
				msg = {'msg':'RESULT','instance':"%s:%d"%(socket.gethostname(),instance), 'value':res[0], 'reason':res[1],'feedback':feedback,'casenumber':case_number}
				send_str = "%s\n" %(repr(msg))
				sock.send(send_str.encode())
			except Exception as e:
				print("Failed to send on socket...")
				sock = reconnect(addr, generator_connect_timeout_seconds)
			if not strategy_finished:
				harness_failure_reason = res[1]
				test_finish_flag = False
				return
			ready_flag = True
		elif msg['msg'] == 'WAIT':
			time.sleep(3)
			continue

class OFGenerationHandler(threading.Thread):

	def __init__(
		self,
		instance,
		addr,
		strategy_result_timeout_seconds=DEFAULT_STRATEGY_RESULT_TIMEOUT_SECONDS,
		generator_connect_timeout_seconds=DEFAULT_GENERATOR_CONNECT_TIMEOUT_SECONDS,
		strategy_trace_file="./DifferenceStrategies/strategy_trace.txt",
		differences_file="./DifferenceStrategies/differences_strategy.txt",
	):
		super( OFGenerationHandler,self).__init__()
		self.daemon = True
		self.__flag = threading.Event() # the flag to pause thread
		self.__flag.set() # the flag set True
		self.__running = threading.Event()  # the flag to stop thread
		self.__running.set() # the flag set True
		self.instance = instance
		self.addr = addr
		self.strategy_result_timeout_seconds = strategy_result_timeout_seconds
		self.generator_connect_timeout_seconds = generator_connect_timeout_seconds
		self.strategy_trace_file = strategy_trace_file
		self.differences_file = differences_file

	def run(self):
		global test_finish_flag
		global harness_failure_reason
		num = 1
		
		#Connect
		try:
			sock = socket.create_connection(
				self.addr,
				timeout=self.generator_connect_timeout_seconds,
			)
			sock.settimeout(None)
		except Exception as e:
			print("[%s] Failed to connect to strategy generator(%s:%d): %s" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),self.addr[0], self.addr[1], e))
			test_finish_flag = False
			return
		rf = sock.makefile()

		try:
			if self.__running.isSet():
				connect_to_strategy_generator(
					self.instance,
					self.addr,
					num,
					sock,
					rf,
					self.__flag,
					self.strategy_result_timeout_seconds,
					self.generator_connect_timeout_seconds,
					self.strategy_trace_file,
					self.differences_file,
				)
		except Exception as e:
			harness_failure_reason = "Harness failure: strategy generator connection failed: {}".format(e)
			print(harness_failure_reason)
			test_finish_flag = False
		finally:
			rf.close()
			sock.close()
			

	def pause(self):
		self.__flag.clear()

	def resume(self):
		self.__flag.set()

	def stop(self):
		self.__flag.set() # restore from block state , if thread is paused
		self.__running.clear() 

"""
	queue put according to controller type , 
"""
def exec_strategy_queue_put(strategy_queue_list,item):
	for strategy_queue in strategy_queue_list: 
		strategy_queue.enqueue(item)

def write_to_file(f,strategy,case_number,res,reason,controller_result_str):
	with open(file=f, mode='a+', encoding="utf-8") as result_file:
		result_file.write("# test case {} \t result : {}\n".format(case_number,res))
		result_file.write("# excution situation : {}\n".format(reason))
		result_file.write(controller_result_str)
		result_file.write(strategy+"\n")
		result_file.write("\n")

def write_to_difference_file(f,strategy,case_number,reason):
	with open(file=f, mode='a+', encoding="utf-8") as result_file:
		result_file.write("# test case {} \n".format(case_number))
		result_file.write("# excution situation : {}\n".format(reason))
		result_file.write(strategy+"\n")
		result_file.write("\n")

def mininetStart(mininet_thread):
	for index, mn_thread in enumerate(mininet_thread):
		mn_thread.start()
		if index + 1 < len(mininet_thread):
			time.sleep(MININET_START_STAGGER_SECONDS)

def mininetStop(mininet_thread):
	for mn_thread in mininet_thread:
		mn_thread.stop()


def wait_for_mininet_stop(mininet_threads, timeout_seconds=15):
	"""Block cleanup until every runtime exposes a fully stopped topology."""
	for mn_thread in mininet_threads:
		wait_for_stop = getattr(mn_thread, "wait_for_stop", None)
		if wait_for_stop is None:
			continue
		if not wait_for_stop(timeout_seconds):
			raise RuntimeError("Mininet process did not stop within {} seconds".format(timeout_seconds))

def mininetRestart(mininet_thread):
	for index, mn_thread in enumerate(mininet_thread):
		mn_thread.restart()
		if index + 1 < len(mininet_thread):
			time.sleep(MININET_START_STAGGER_SECONDS)

def proxyStart(proxy_threads):
	for proxy_thread in proxy_threads:
		proxy_thread.start()

def proxyStop(proxy_threads):
	for proxy_thread in proxy_threads:
		proxy_thread.stop()

def proxyReset(proxy_threads):
	for proxy_thread in proxy_threads:
		proxy_thread.proxy_reset()


def _cleanup_command(command, timeout=15, tolerate_returncodes=(0,)):
	completed = subprocess.run(
		command,
		check=False,
		stdout=subprocess.PIPE,
		stderr=subprocess.PIPE,
		text=True,
		timeout=timeout,
	)
	if completed.returncode not in tolerate_returncodes:
		raise RuntimeError(
			"cleanup command failed with return code {}: {}".format(
				completed.returncode,
				" ".join(command),
			)
		)
	return completed


def _experiment_owned_name(name):
	return any(name.startswith(prefix) for prefix in MININET_CLEANUP_PREFIXES)


def _list_ovs_bridges():
	completed = _cleanup_command(
		["sudo", "-n", "ovs-vsctl", "--timeout=1", "list-br"],
		timeout=10,
	)
	return [line.strip() for line in completed.stdout.splitlines() if line.strip()]


def _delete_ovs_bridges(bridges):
	targets = [bridge for bridge in bridges if _experiment_owned_name(bridge)]
	if not targets:
		return
	command = ["sudo", "-n", "ovs-vsctl", "--timeout=5"]
	for index, bridge in enumerate(targets):
		if index:
			command.append("--")
		command.extend(["--if-exists", "del-br", bridge])
	_cleanup_command(command, timeout=15)


def _list_experiment_interfaces():
	completed = _cleanup_command(["ip", "-o", "link", "show"], timeout=10)
	interfaces = []
	for line in completed.stdout.splitlines():
		parts = line.split(": ", 2)
		if len(parts) < 2:
			continue
		name = parts[1].split("@", 1)[0]
		if _experiment_owned_name(name) and "-eth" in name:
			interfaces.append(name)
	return interfaces


def _delete_interfaces(interfaces):
	for interface in sorted(set(interfaces)):
		_cleanup_command(
			["sudo", "-n", "ip", "link", "del", interface],
			timeout=10,
			tolerate_returncodes=(0, 1),
		)


def cleanup_mininet(mininet_executable=None):
	"""Clean only DiffController-owned Mininet artifacts.

	Mininet's built-in ``mn --clean`` kills processes named ``ryu-manager``.
	The revision controller stack runs Ryu in Docker on the same host, so that
	global cleanup terminates the external controller and turns later cases into
	partial executions.  This cleanup intentionally removes only local Mininet
	node processes, experiment-prefixed OVS bridges, and experiment-prefixed
	veth interfaces.
	"""
	_cleanup_command(
		["sudo", "-n", "pkill", "-9", "-f", "[s]udo mnexec"],
		timeout=10,
		tolerate_returncodes=(0, 1),
	)
	_cleanup_command(
		["sudo", "-n", "pkill", "-9", "-f", "[m]ininet:"],
		timeout=10,
		tolerate_returncodes=(0, 1),
	)
	_delete_ovs_bridges(_list_ovs_bridges())
	_delete_interfaces(_list_experiment_interfaces())


def reset_test_networks(mininet_threads, proxy_threads, args):
	mininetStop(mininet_threads)
	wait_for_mininet_stop(mininet_threads)
	if args.topology_restart_delay_seconds:
		time.sleep(args.topology_restart_delay_seconds)
	cleanup_mininet(args.mininet_executable)
	proxyReset(proxy_threads)
	mininetRestart(mininet_threads)


def start_strategy_networks(mininet_threads, networks_started):
	if networks_started:
		mininetRestart(mininet_threads)
	else:
		mininetStart(mininet_threads)
	return True


def proxy_datapath_counts(proxy_threads):
	counts = {}
	for proxy_thread in proxy_threads:
		controller = proxy_thread.controller_type
		try:
			mapper = proxy_thread.ofcapture.switch_handler.port_to_dpid_mapper
			values = tuple(mapper.values())
		except (AttributeError, RuntimeError):
			values = ()
		counts[controller] = len({value for value in values if value})
	return counts


def wait_for_topology_ready(
	proxy_threads,
	expected_switches_per_controller,
	timeout_seconds,
	poll_interval_seconds=MAIN_LOOP_POLL_INTERVAL_SECONDS,
	monotonic=time.monotonic,
	sleep=time.sleep,
):
	deadline = monotonic() + timeout_seconds
	while True:
		counts = proxy_datapath_counts(proxy_threads)
		if counts and all(
			count >= expected_switches_per_controller for count in counts.values()
		):
			return True, counts
		remaining = deadline - monotonic()
		if remaining <= 0:
			return False, counts
		sleep(min(poll_interval_seconds, remaining))


def start_strategy_networks_and_arm(
	strategy,
	strategy_queues,
	mininet_threads,
	proxy_threads,
	networks_started,
	topology_settle_seconds,
	topology_ready_timeout_seconds=DEFAULT_TOPOLOGY_READY_TIMEOUT_SECONDS,
	expected_switches_per_controller=DEFAULT_EXPECTED_SWITCHES_PER_CONTROLLER,
	post_settle_control="none",
	control_timeout_seconds=CONTROLLER_EXECUTION_TIMEOUT_SECONDS,
	sleep=time.sleep,
):
	"""Start one case and arm its strategy at the configured phase."""
	if topology_settle_seconds:
		networks_started = start_strategy_networks(mininet_threads, networks_started)
		ready, counts = wait_for_topology_ready(
			proxy_threads,
			expected_switches_per_controller,
			topology_ready_timeout_seconds,
		)
		if not ready:
			return networks_started, (
				"Harness failure: topology readiness timed out after {:.3f} seconds; "
				"expected {} switches per controller, observed {}".format(
					topology_ready_timeout_seconds,
					expected_switches_per_controller,
					counts,
				)
			)
		sleep(topology_settle_seconds)
		if post_settle_control == "none":
			exec_strategy_queue_put(strategy_queues, strategy)
		else:
			control_error = inject_post_settle_control(
				proxy_threads,
				strategy,
				post_settle_control,
				control_timeout_seconds,
			)
			if control_error:
				return networks_started, control_error
	else:
		# Handshake-targeting experiments retain the historical queue-before-start
		# behavior unless a manifest explicitly requests a settled topology.
		exec_strategy_queue_put(strategy_queues, strategy)
		networks_started = start_strategy_networks(mininet_threads, networks_started)
	return networks_started, None


def inject_post_settle_control(
	proxy_threads,
	strategy_string,
	control,
	timeout_seconds,
):
	strategy = strategy_process(strategy_string)
	if control != "echo-request":
		return "Harness failure: unsupported post-settle control {}".format(control)
	if strategy.pkt_type != "of_echo_request":
		return (
			"Harness failure: echo-request control requires an of_echo_request "
			"strategy, got {}".format(strategy.pkt_type)
		)
	if strategy.action != "DUP,n=1":
		return (
			"Harness failure: echo-request control requires the identity action "
			"DUP,n=1, got {}".format(strategy.action)
		)

	deadline = time.monotonic() + timeout_seconds
	for proxy_thread in proxy_threads:
		remaining = deadline - time.monotonic()
		if remaining <= 0:
			return "Harness failure: echo-request control timed out"
		try:
			proxy_thread.inject_legal_echo_request(
				strategy_string,
				datapath_id=1,
				timeout_seconds=remaining,
			)
		except Exception as error:
			return (
				"Harness failure: {} echo-request injection failed: {}: {}".format(
					proxy_thread.controller_type,
					type(error).__name__,
					error,
				)
			)
	return None


def cleanup_after_finished_strategy(mininet_threads, proxy_threads, args):
	# Stop and clean the topology after each case, but do not restart it until
	# the next strategy has been queued into the proxies.  This keeps handshake
	# messages aligned with the strategy under test.
	proxyReset(proxy_threads)
	mininetStop(mininet_threads)
	wait_for_mininet_stop(mininet_threads)
	if args.topology_restart_delay_seconds:
		time.sleep(args.topology_restart_delay_seconds)
	cleanup_mininet(args.mininet_executable)
	proxyReset(proxy_threads)


def reset_after_finished_strategy(
	proxy_threads,
	mininet_threads,
	args,
	generation_thread,
	waiting_strategy_queue,
):
	# Per-strategy proxy globals must be reset even when this is the final
	# strategy and the Mininet networks are not restarted.
	proxyReset(proxy_threads)
	if should_reset_networks_after_strategy(generation_thread, waiting_strategy_queue):
		reset_test_networks(mininet_threads, proxy_threads, args)


def prepare_output_paths(args):
	output_dir = args.output_dir.expanduser().resolve()
	output_dir.mkdir(parents=True, exist_ok=True)
	log_dir = output_dir / "logs"
	log_dir.mkdir(parents=True, exist_ok=True)
	if args.log_file_prefix:
		proxy_logs = {
			name: Path("{}-{}.log".format(args.log_file_prefix, name)).expanduser().resolve()
			for name in ("ryu", "floodlight", "onos", "opendaylight")
		}
		for path in proxy_logs.values():
			path.parent.mkdir(parents=True, exist_ok=True)
	else:
		proxy_logs = {
			name: log_dir / "{}-ofcapture.log".format(name)
			for name in ("ryu", "floodlight", "onos", "opendaylight")
		}
	return {
		"output_dir": output_dir,
		"proxy_logs": proxy_logs,
		"strategy_trace": output_dir / "strategy_trace.txt",
		"differences": output_dir / "differences_strategy.txt",
	}


def validate_runtime_args(args):
	proxy_ports = (
		args.ryu_proxy_port,
		args.floodlight_proxy_port,
		args.onos_proxy_port,
		args.opendaylight_proxy_port,
	)
	if len(set(proxy_ports)) != len(proxy_ports):
		raise ValueError("proxy ports must be unique")
	if args.post_settle_control != "none" and args.topology_settle_seconds <= 0:
		raise ValueError("post-settle control requires a positive topology settle time")
	return args

def main():
	global test_finish_flag
	global harness_failure_reason
	args = validate_runtime_args(get_args())
	test_finish_flag = True
	harness_failure_reason = None
	case_cleanup_done.set()
	output_paths = prepare_output_paths(args)
	loglevel = DEBUG if args.verbose else INFO
	exec_strategy_queue = []
	ryu_exec_strategy_queue = StrategyQueue()
	fl_exec_strategy_queue = StrategyQueue()
	onos_exec_strategy_queue = StrategyQueue()
	odl_exec_strategy_queue = StrategyQueue()
	exec_strategy_queue.append(ryu_exec_strategy_queue)
	exec_strategy_queue.append(fl_exec_strategy_queue)
	exec_strategy_queue.append(onos_exec_strategy_queue)
	exec_strategy_queue.append(odl_exec_strategy_queue)
	"""queue is not reference passing , while list is"""
	ryu_exec_result_queue = ControllerResQueue("ryu")
	fl_exec_result_queue = ControllerResQueue("fl")
	onos_exec_result_queue = ControllerResQueue("onos")
	odl_exec_result_queue = ControllerResQueue("odl")
	
	controller_result_queues = []
	controller_result_queues.append(ryu_exec_result_queue)
	controller_result_queues.append(fl_exec_result_queue)
	controller_result_queues.append(onos_exec_result_queue)
	controller_result_queues.append(odl_exec_result_queue)
	diff_analyzer = DifferenceAnalyzer(controller_result_queues)

	proxy_thread = []
	mininet_thread = []
	single_strategy = ""
	exec_strategy_queue_put(exec_strategy_queue,single_strategy)
	ryu_thread = OFCaptureThread(local_ip=args.proxy_bind_host,local_port=args.ryu_proxy_port, controller_ip=args.ryu_controller_host,
								controller_port=args.ryu_controller_port,log_file=str(output_paths["proxy_logs"]["ryu"]),logger_name="ryu_ofcapture",
								controller_type="ryu",strategy_queue=ryu_exec_strategy_queue,result_queue=ryu_exec_result_queue)
	fl_thread = OFCaptureThread(local_ip=args.proxy_bind_host,local_port=args.floodlight_proxy_port, controller_ip=args.floodlight_controller_host,
								controller_port=args.floodlight_controller_port,log_file=str(output_paths["proxy_logs"]["floodlight"]),logger_name="floodlight_ofcapture",
								controller_type="floodlight",strategy_queue=fl_exec_strategy_queue,result_queue=fl_exec_result_queue)
	onos_thread = OFCaptureThread(local_ip=args.proxy_bind_host,local_port=args.onos_proxy_port, controller_ip=args.onos_controller_host,
							controller_port=args.onos_controller_port,log_file=str(output_paths["proxy_logs"]["onos"]),logger_name="onos_ofcapture",
							controller_type="onos",strategy_queue=onos_exec_strategy_queue,result_queue=onos_exec_result_queue)
	odl_thread = OFCaptureThread(local_ip=args.proxy_bind_host,local_port=args.opendaylight_proxy_port, controller_ip=args.opendaylight_controller_host,
								controller_port=args.opendaylight_controller_port,log_file=str(output_paths["proxy_logs"]["opendaylight"]),logger_name="opendaylight_ofcapture",
								controller_type="odl",strategy_queue=odl_exec_strategy_queue,result_queue=odl_exec_result_queue)
	ofgenhandler = OFGenerationHandler(
		0,
		(args.generator_host,args.generator_port),
		args.strategy_result_timeout_seconds,
		args.generator_connect_timeout_seconds,
		str(output_paths["strategy_trace"]),
		str(output_paths["differences"]),
	)
	proxy_thread.append(ryu_thread)
	proxy_thread.append(fl_thread)
	proxy_thread.append(onos_thread)
	proxy_thread.append(odl_thread)
	proxyStart(proxy_thread)
	ofgenhandler.start()
	
	ryu_mn_thread = MininetControl(args.proxy_bind_host,args.ryu_proxy_port,args.topology_file,'{},prefix=ryu'.format(args.topology_name),args.mininet_executable)
	fl_mn_thread = MininetControl(args.proxy_bind_host,args.floodlight_proxy_port,args.topology_file,'{},prefix=fl'.format(args.topology_name),args.mininet_executable)
	onos_mn_thread = MininetControl(args.proxy_bind_host,args.onos_proxy_port,args.topology_file,'{},prefix=onos'.format(args.topology_name),args.mininet_executable)
	odl_mn_thread = MininetControl(args.proxy_bind_host,args.opendaylight_proxy_port,args.topology_file,'{},prefix=odl'.format(args.topology_name),args.mininet_executable)
	mininet_thread.append(ryu_mn_thread)
	mininet_thread.append(fl_mn_thread)
	mininet_thread.append(onos_mn_thread)
	mininet_thread.append(odl_mn_thread)
	networks_started = False
	strategy_started_at = None
	new_strategy = None

	try:
		while test_finish_flag:
			if new_strategy is None:
				if wait_exec_controller_strategy.size() == 0:
					time.sleep(MAIN_LOOP_POLL_INTERVAL_SECONDS)
					continue

				ofgenhandler.pause()
				new_strategy = wait_exec_controller_strategy.dequeue()
				case_cleanup_done.clear()
				networks_started, preparation_error = start_strategy_networks_and_arm(
					new_strategy,
					exec_strategy_queue,
					mininet_thread,
					proxy_thread,
					networks_started,
					args.topology_settle_seconds,
					args.topology_ready_timeout_seconds,
					args.expected_switches_per_controller,
					args.post_settle_control,
					args.controller_execution_timeout_seconds,
				)
				if preparation_error:
					raise RuntimeError(preparation_error)
				strategy_started_at = time.monotonic()

			consume_time = time.monotonic()-strategy_started_at
			if diff_analyzer.allExec():
				difference, compare_list = analyze_successful_execution(diff_analyzer)
				finished_controller_strategy.enqueue(new_strategy)
				finished_controller_strategy.set_strategy_result(new_strategy,(difference,"success execution",compare_list))
				finished_controller_strategy.mapper_print()
				new_strategy = None
				cleanup_after_finished_strategy(mininet_thread, proxy_thread, args)
				case_cleanup_done.set()
			elif consume_time > args.controller_execution_timeout_seconds:
				if diff_analyzer.notExec():
					difference = False
					finished_controller_strategy.enqueue(new_strategy)
					finished_controller_strategy.set_strategy_result(new_strategy,(difference,"Not execution at all",[]))
					finished_controller_strategy.mapper_print()
					diff_analyzer.clear_pending_results()
					cleanup_after_finished_strategy(mininet_thread, proxy_thread, args)
				else:
					difference, compare_list = analyze_partial_execution(diff_analyzer)

					finished_controller_strategy.enqueue(new_strategy)
					finished_controller_strategy.set_strategy_result(new_strategy,(difference,"Partial execution",compare_list))

					cleanup_after_finished_strategy(mininet_thread, proxy_thread, args)
				new_strategy = None
				case_cleanup_done.set()
			else:
				time.sleep(MAIN_LOOP_POLL_INTERVAL_SECONDS)
	finally:
		if networks_started:
			mininetStop(mininet_thread)
			cleanup_mininet(args.mininet_executable)
		ofgenhandler.stop()
	if harness_failure_reason:
		raise RuntimeError(harness_failure_reason)

if __name__ == "__main__":
	main()
