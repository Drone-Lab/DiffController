import argparse
import ast
import datetime
import sys
import traceback
from pathlib import Path

from socketserver import StreamRequestHandler,ThreadingTCPServer
from unittest import result
import StrategyGenerator
import threading
from StrategyQueue import StrategyQueue
from evolve import (
	DEFAULT_DECODER_RESOURCES,
	genetic_solve_one_generation,
	genetic_solve_one_generation_without_decoder,
	normalize_decoder_resources,
	shutdown_decoder_jvm,
)
from experiment_config import (
	DEFAULT_EXPERIMENT_CONFIG,
	ExperimentBudget,
	add_experiment_arguments,
	experiment_config_from_mapping,
	seed_random_generators,
	select_initial_population,
	stable_digest,
)

#Global Strategy Generator
strategy_generator = 0
strategy_lock = threading.Lock()

#Global Strategy Queue
strategy_queue = StrategyQueue()

#Global Logger
log_lock = threading.Lock()
strategy_handler_log = 0
result_log = 0

#Executor List
exec_dict = {}
exec_dict_lock = threading.Lock()

result_file = ""

init_population = []
experiment_config = DEFAULT_EXPERIMENT_CONFIG
experiment_budget = ExperimentBudget(experiment_config)
decoder_guider_mode = "enabled"
decoder_resources = normalize_decoder_resources()
shutdown_on_budget_exhaustion = False


def _port_number(value):
	port = int(value)
	if not 1 <= port <= 65535:
		raise argparse.ArgumentTypeError("must be in [1, 65535]")
	return port


def parse_wire_message(value):
	if isinstance(value, bytes):
		value = value.decode("utf-8")
	message = ast.literal_eval(value)
	if not isinstance(message, dict) or not isinstance(message.get("msg"), str):
		raise ValueError("wire message must be a mapping with a string msg field")
	return message


def generate_next_population(population, gen, before_hash):
	if decoder_guider_mode == "enabled":
		return genetic_solve_one_generation(
			population=population,
			gen=gen,
			before_hash=before_hash,
			config=experiment_config,
			decoder_resources=decoder_resources,
		)
	return genetic_solve_one_generation_without_decoder(
		population=population,
		gen=gen,
		before_hash=before_hash,
		config=experiment_config,
	)


def queue_initial_population(population):
	queue = StrategyQueue()
	for strategy in population:
		queue.enqueue(strategy.to_file())
	return queue

class ProxyHandler(StreamRequestHandler):
	#Called on every new TCP connection
	def fail_generation(self, error):
		reason = "{}: {}".format(error.__class__.__name__, error)
		traceback_text = traceback.format_exc()
		self.server.generation_error = reason
		with log_lock:
			strategy_handler_log.write(
				"[{}] Fatal generation error: {}\n".format(
					datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
					reason,
				)
			)
			strategy_handler_log.write(traceback_text)
			strategy_handler_log.flush()
		print("Fatal generation error: {}".format(reason), file=sys.stderr)
		print(traceback_text, file=sys.stderr, end="")
		try:
			self.request.send(
				("%s\n" % repr({"msg": "ERROR", "reason": reason})).encode()
			)
		except Exception:
			pass
		self.server.shutdown()

	def handle(self):
		instance = ""
		strategy = None
		gen = 1 
		exec_list = []
		before_hash  = []
		global init_population
		global experiment_config
		global experiment_budget
		population = init_population

		# start from break point
		global strategy_queue
		i = 0
		while i > 0:
			strategy_queue.dequeue()
			i = i-1

		while True:
			#Get Message
			msg = ""
			try:
				msg = self.rfile.readline()
			except Exception as e:
				print(e)
			if msg in ("", b""):
				#Connection Error!
				if strategy is not None:
					strategy_lock.acquire()
					strategy_queue.enqueue(strategy)
					experiment_budget.cancel_strategy()
					strategy_lock.release()
				exec_dict_lock.acquire()
				if len(instance) > 0 and instance in exec_dict:
					del exec_dict[instance]
				exec_dict_lock.release()
				strategy_lock.acquire()
				strategy_handler_log.write("[%s] Executor (%s) failed\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),instance))
				print("[%s] Executor (%s) failed" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),instance))
				strategy_lock.release()
				break
			
			#Parse Message
			try:
				msg = parse_wire_message(msg)
			except Exception as e:
				continue

			if msg['msg'] == 'READY':
				#New Strategy Request
				instance = msg['instance']

				# Check the run budget before doing any work for a new generation.
				budget_reason = None
				if strategy is None:
					try:
						with strategy_lock:
							budget_reason = experiment_budget.exhaustion_reason()
							if budget_reason is None and strategy_queue.size() == 0:
								before_hash = []
								for ind in exec_list:
									before_hash.append(stable_digest(ind+"\n"))
								population,offspring,priority_population = generate_next_population(
									population,
									gen,
									before_hash,
								)
								for ind in offspring:
									strategy_queue.enqueue(ind.to_file())
								gen += 1
							budget_reason = experiment_budget.exhaustion_reason()
							if budget_reason is None and strategy_queue.size() != 0:
								reserved, budget_reason = experiment_budget.try_reserve_strategy()
								if reserved:
									strategy = strategy_queue.dequeue()
									strategy = strategy.replace("\n","")
					except Exception as error:
						self.fail_generation(error)
						return

				if budget_reason is not None:
					log_lock.acquire()
					strategy_handler_log.write("[%s] Budget exhausted (%s); executor (%s) done\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),budget_reason,instance))
					strategy_handler_log.flush()
					print("[%s] Budget exhausted (%s); executor (%s) done" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),budget_reason,instance))
					log_lock.release()
					msg = {
						'msg':'DONE',
						'reason':budget_reason,
						'completed_strategies':experiment_budget.completed_strategies,
					}
					try:
						self.request.send(("%s\n" % (repr(msg))).encode())
					except Exception as e:
						pass
					if shutdown_on_budget_exhaustion:
						self.server.shutdown()
					return

				#Check if Executor is new
				exec_dict_lock.acquire()
				if instance not in exec_dict:
					#New executor
					log_lock.acquire()
					strategy_handler_log.write("[%s] New Executor: %s\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),instance))
					print("[%s] New Executor: %s" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),instance))
					log_lock.release()
					exec_dict[instance] = []
				exec_dict_lock.release()
	
				#Check if Finished
				if strategy is None:
					log_lock.acquire()
					strategy_handler_log.write("[%s] Finished Testing\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))))
					print("[%s] Finished Testing" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))))
					log_lock.release()
					
					# wait strategy to produce
					msg = {'msg':'WAIT'}
					send_str = "%s\n"%(repr(msg))
					try:
						self.request.send(send_str.encode())
					except Exception as e:
						pass

					continue

				#Send strategy
				log_lock.acquire()
				strategy_handler_log.write("[%s] Executor (%s) testing strategy: %s\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),instance, strategy))
				
				
				print("\n[%s] Executor (%s) testing strategy: %s" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),instance, strategy))
				log_lock.release()
				msg = {'msg':'STRATEGY', 'data':strategy}
				send_str = "%s\n"%(repr(msg))
				try:
					self.request.send(send_str.encode())
				except Exception as e:
					#Connection Error!
					if strategy is not None:
						strategy_lock.acquire()
						# Strategy didn't exec
						strategy_queue.enqueue(strategy)
						experiment_budget.cancel_strategy()
						strategy_lock.release()
					exec_dict_lock.acquire()
					del exec_dict[instance]
					exec_dict_lock.release()
					log_lock.acquire()
					strategy_handler_log.write("[%s] Executor (%s) failed\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),instance))
					print("[%s] Executor (%s) failed" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),instance))
					log_lock.release()
					break
			
			elif msg['msg']=="RESULT":
				#Testing Results
				res = msg['value']
				reason = msg['reason']
				feedback = msg['feedback']
				case_number = msg['casenumber']

				#Print Result
				log_lock.acquire()
				strategy_handler_log.write("[%s] Executor (%s) Result: %s\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),instance, str(res)))
				strategy_handler_log.write("[%s] Executor (%s) Reason: %s\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),instance, str(reason)))
				print("[%s] Executor (%s) Result: %s" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),instance, str(res)))
				print("[%s] Executor (%s) Reason: %s\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),instance, str(reason)))
				
				# global result_file
				
				exec_list.append(strategy)
				log_lock.release()

				#Process Result
				strategy_lock.acquire()
				strategy_queue.strategy_feedback(strategy, feedback, res)
				strategy_queue.set_strategy_result(strategy,(res,reason))
				experiment_budget.complete_strategy()
				strategy_lock.release()

				#Clear Current Strategy
				strategy = None
			
			
			elif msg['msg'] == "FEEDBACK":
				#Testing Feedback
				data = msg['data']

				#Print Result
				log_lock.acquire()
				strategy_handler_log.write("[%s] Executor (%s) sent feedback...\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),instance))
				print("[%s] Executor (%s) sent feedback..." % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),instance))
				log_lock.release()

				#Process Result
				strategy_lock.acquire()
				# strategy_generator.strategy_feedback(strategy, data)
				strategy_lock.release()

			else:
				print("Unknown Message: %s" % msg)
			log_lock.acquire()
			strategy_handler_log.flush()
			log_lock.release()

	def write_to_file(self,f,strategy,case_number,res,reason):
		result_file = open( file = f,mode = 'a+', encoding = "utf-8")
		result_file.write("# test case {} \t result : {}\n".format(case_number,res))
		result_file.write("# excution situation : {}\n".format(reason))
		result_file.write(strategy+"\n")
		result_file.write("\n")

	def write_to_difference_file(self,f,strategy,case_number,reason):
		result_file = open( file = f,mode = 'a+', encoding = "utf-8")
		result_file.write("# test case {} \n".format(case_number))
		result_file.write("# excution situation : {}\n".format(reason))
		result_file.write(strategy+"\n")

		result_file.write("\n")


def build_argument_parser():
	argp = argparse.ArgumentParser(description='Testing OFProxy Strategy Handler')
	argp.add_argument('--bind-host', default='127.0.0.1')
	argp.add_argument('-p','--port', type=_port_number, default=3333)
	argp.add_argument('-c','--checkpoint', default="../log/checkpoint.ck")
	argp.add_argument('-r','--restore', action='store_true')
	argp.add_argument('-l','--load', default="")
	argp.add_argument('-o','--output',default="differences_strategy.txt")
	argp.add_argument('--log-dir', type=Path, default=Path('../log'))
	argp.add_argument(
		'--decoder-guider-mode',
		choices=('enabled', 'disabled'),
		default='enabled',
	)
	argp.add_argument(
		'--decoder-pcap',
		type=Path,
		default=DEFAULT_DECODER_RESOURCES['pcap'],
	)
	argp.add_argument(
		'--floodlight-decoder-jar',
		type=Path,
		default=DEFAULT_DECODER_RESOURCES['floodlight_jar'],
	)
	argp.add_argument(
		'--onos-decoder-jar',
		type=Path,
		default=DEFAULT_DECODER_RESOURCES['onos_jar'],
	)
	argp.add_argument(
		'--opendaylight-decoder-jar',
		type=Path,
		default=DEFAULT_DECODER_RESOURCES['opendaylight_jar'],
	)
	argp.add_argument(
		'--decoder-jvm-path',
		type=Path,
		default=DEFAULT_DECODER_RESOURCES['jvm'],
	)
	argp.add_argument('--interesting-strategy-file', type=Path, default=None)
	argp.add_argument('--decoder-vector-file', type=Path, default=None)
	argp.add_argument('--generated-strategy-file', type=Path, default=None)
	argp.add_argument('--shutdown-on-budget-exhaustion', action='store_true')
	add_experiment_arguments(argp)
	return argp


def configure_decoder(parsed_args, parser):
	global decoder_guider_mode, decoder_resources
	decoder_guider_mode = parsed_args['decoder_guider_mode']
	interesting_strategy_file = parsed_args['interesting_strategy_file']
	if interesting_strategy_file is None:
		interesting_strategy_file = parsed_args['log_dir'] / 'interesting_strategy.txt'
	decoder_vector_file = parsed_args['decoder_vector_file']
	if decoder_vector_file is None:
		decoder_vector_file = parsed_args['log_dir'] / 'decoder_vectors.jsonl'
	decoder_resources = normalize_decoder_resources(
		{
			'pcap': parsed_args['decoder_pcap'],
			'floodlight_jar': parsed_args['floodlight_decoder_jar'],
			'onos_jar': parsed_args['onos_decoder_jar'],
			'opendaylight_jar': parsed_args['opendaylight_decoder_jar'],
			'jvm': parsed_args['decoder_jvm_path'],
			'interesting_strategy_file': interesting_strategy_file,
			'decoder_vector_file': decoder_vector_file,
		}
	)
	if decoder_guider_mode == 'enabled':
		for name in ('pcap', 'floodlight_jar', 'onos_jar', 'opendaylight_jar', 'jvm'):
			if not decoder_resources[name].is_file():
				parser.error(
					"decoder resource {} does not exist: {}".format(
						name,
						decoder_resources[name],
					)
				)
	decoder_resources['interesting_strategy_file'].parent.mkdir(
		parents=True,
		exist_ok=True,
	)
	decoder_resources['decoder_vector_file'].parent.mkdir(
		parents=True,
		exist_ok=True,
	)


def main(args):
	global strategy_handler_log, result_log, strategy_generator, experiment_config, experiment_budget
	global shutdown_on_budget_exhaustion

	argp = build_argument_parser()
	args = vars(argp.parse_args(args[1:]))
	try:
		experiment_config = experiment_config_from_mapping(args)
	except ValueError as exc:
		argp.error(str(exc))
	seed_random_generators(experiment_config.seed)
	experiment_budget = ExperimentBudget(experiment_config)
	shutdown_on_budget_exhaustion = args['shutdown_on_budget_exhaustion']
	args['log_dir'] = args['log_dir'].expanduser().resolve()
	args['log_dir'].mkdir(parents=True, exist_ok=True)
	configure_decoder(args, argp)
	if args['restore'] == True:
		mode = "a"
	else:
		mode = "w"
	print("Starting OFProxy Strategy Handler...")

	#Open Log file
	strategy_handler_log = open(args['log_dir'] / "strategy.log", mode)
	strategy_handler_log.write("[%s] Starting Strategy Handler\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))))
	strategy_handler_log.write("Experiment configuration: {}\n".format(experiment_config))
	strategy_handler_log.write("Decoder Guider mode: {}\n".format(decoder_guider_mode))
	strategy_handler_log.write("Decoder resources: {}\n".format(decoder_resources))
	strategy_handler_log.flush()

	#Open Results File
	result_log = open(args['log_dir'] / "results.log", mode)
	result_log.write("#Started %s\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))))
	result_log.flush()

	#Create Strategy Generator
	global strategy_queue
	global result_file
	strategy_generator = StrategyGenerator.StrategyGenerator(config=experiment_config)
	global init_population
	if len(args['load']) > 0:

		result_file = args['output']
		#Load fixed list of strategies
		print("Loading Strategies from File...")
		strategy_handler_log.write("[%s] Loading Strategies from File\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))))
		with open(args['load'], "r") as strategy_file:
			strategy_generator.load_from_file(strategy_file)
		strategy_queue = strategy_generator.strategy_queue
	else:
		#Generate Strategies
		print("Generating Strategies...")
		result_file = args['output']
		strategy_handler_log.write("[%s] Generating Strategies\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))))
		strategy_generator.build_strategies()
		
		strategy_queue = strategy_generator.strategy_queue
		generated_strategy_file = args['generated_strategy_file']
		if generated_strategy_file is None:
			generated_strategy_file = args['log_dir'] / 'generated_strategy.txt'
		generated_strategy_file = generated_strategy_file.expanduser().resolve()
		generated_strategy_file.parent.mkdir(parents=True, exist_ok=True)
		with open(file=generated_strategy_file, mode='w', encoding="utf-8") as strategy_file:
			strategy_generator.write_to_file(strategy_file)

	try:
		init_population = select_initial_population(
			strategy_generator.strategy_list,
			experiment_config.initial_population_size,
		)
	except ValueError as exc:
		argp.error(str(exc))
	strategy_queue = queue_initial_population(init_population)
	strategy_handler_log.write(
		"Initial execution queue: {} seeded, message-type-stratified strategies\n".format(
			strategy_queue.size()
		)
	)
	strategy_handler_log.flush()

	#Restore, if needed
	if args['restore'] == True:
		ck = open(args['checkpoint'], "r")
		if strategy_generator.restore(ck) == False:
			return

	ThreadingTCPServer.allow_reuse_address = True
	ThreadingTCPServer.daemon_threads = True
	server = ThreadingTCPServer((args['bind_host'],args['port']),ProxyHandler)
	server.generation_error = None
	try:
		server.serve_forever()
	finally:
		server.server_close()
		shutdown_decoder_jvm()
		strategy_handler_log.write("[%s] Close Strategy Handler\n" % (str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))) + "\n")
		strategy_handler_log.close()
		result_log.close()
	if server.generation_error is not None:
		return 1
	return 0

if __name__ == "__main__":
	sys.exit(main(sys.argv))
