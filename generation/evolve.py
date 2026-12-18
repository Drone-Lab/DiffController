import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/DecoderGuider")
import copy
import datetime as dt
import json
import math
import random
import re
import time
from pathlib import Path
from StrategyGenerator import Strategy
from StrategyGenerator import StrategyGenerator
from ryu_parser import ryu_decoder_parsered_result
from floodlight_parser import fl_decoder_parsered_result
from onos_parser import onos_decoder_parsered_result
from odl_parser import odl_decoder_parsered_result
from experiment_config import (
    DEFAULT_EXPERIMENT_CONFIG,
    choose_evolution_operation,
    choose_mutation_operation,
    seed_random_generators,
    select_initial_population,
    stable_digest,
)
import jpype


DECODER_DIRECTORY = Path(__file__).resolve().parents[1] / "DecoderGuider"
DEFAULT_JAVA8_JVM = Path(
    "/usr/lib/jvm/java-8-openjdk-amd64/jre/lib/amd64/server/libjvm.so"
)
DEFAULT_DECODER_RESOURCES = {
    "pcap": DECODER_DIRECTORY / "of13_sequence.pcap",
    "floodlight_jar": DECODER_DIRECTORY / "openflowjtest-1.0-SNAPSHOT.jar",
    "onos_jar": DECODER_DIRECTORY / "onosopenflowtest-1.0-SNAPSHOT.jar",
    "opendaylight_jar": DECODER_DIRECTORY / "odlopenflowtest-1.0-SNAPSHOT.jar",
    "jvm": DEFAULT_JAVA8_JVM,
    "interesting_strategy_file": Path("interesting_strategy.txt"),
    "decoder_vector_file": Path("decoder_vectors.jsonl"),
}


def shutdown_decoder_jvm():
    """Release the embedded Decoder JVM before the generator process exits."""

    if jpype.isJVMStarted():
        jpype.shutdownJVM()

DECODER_EXCEPTION_FAMILIES = (
    "none",
    "truncated_or_underflow",
    "invalid_value",
    "unsupported_message",
    "protocol_parse_error",
    "adapter_dependency_error",
    "timeout",
    "unspecified_decode_failure",
    "unknown_adapter_status",
)


def _normalize_exception_family(status, detail):
    """Map adapter-specific exception text into a finite diagnostic taxonomy."""
    if status == "success":
        return "none"
    if status not in ("fail", "failure"):
        return "unknown_adapter_status"
    lowered = detail.lower().strip()
    if not lowered or lowered in ("none", "nonetype"):
        return "unspecified_decode_failure"
    if any(term in lowered for term in ("underflow", "truncated", "short buffer", "buffer too small", "indexerror")):
        return "truncated_or_underflow"
    if any(term in lowered for term in ("illegalargument", "valueerror", "invalid value", "out of range")):
        return "invalid_value"
    if any(term in lowered for term in ("unsupported", "unknown message", "unrecognized")):
        return "unsupported_message"
    if any(term in lowered for term in ("classnotfound", "noclassdef", "importerror", "modulenotfound")):
        return "adapter_dependency_error"
    if "timeout" in lowered:
        return "timeout"
    if any(term in lowered for term in ("parse", "protocolerror", "decoder", "malformed")):
        return "protocol_parse_error"
    return "unspecified_decode_failure"


def normalize_decoder_resources(resources=None):
    normalized = dict(DEFAULT_DECODER_RESOURCES)
    if resources:
        normalized.update(resources)
    return {
        name: Path(path).expanduser().resolve()
        for name, path in normalized.items()
    }


def _normalize_decoder_outcome(controller, result):
    """Convert legacy adapter tuples into a stable WP3 outcome schema."""
    status = "unknown"
    detail = ""
    failing_message_index = None
    failing_message_type = ""
    decoded_message_type = ""
    if isinstance(result, (tuple, list)) and len(result) >= 1:
        legacy_status = result[0]
        if legacy_status == "succeed":
            status = "success"
        elif legacy_status == "fail":
            status = "fail"
        else:
            status = str(legacy_status)
        if len(result) >= 2 and result[1] is not None:
            detail = str(result[1])
        if len(result) >= 3 and result[2] not in (None, ""):
            try:
                failing_message_index = int(result[2])
            except (TypeError, ValueError):
                failing_message_index = result[2]
        if len(result) >= 4 and result[3] is not None:
            failing_message_type = str(result[3])
        if len(result) >= 5 and result[4] is not None:
            decoded_message_type = str(result[4])
    else:
        detail = str(result)

    return {
        "controller": controller,
        "parse_status": status,
        "normalized_exception_family": _normalize_exception_family(status, detail),
        "adapter_exception_detail": detail if status != "success" else "",
        "failing_message_index": failing_message_index,
        "failing_message_type": failing_message_type,
        "decoded_message_type": decoded_message_type,
        "legacy_result": [str(item) for item in result]
        if isinstance(result, (tuple, list))
        else str(result),
    }


def _decoder_vector_predicate(decoder_vector):
    statuses = [
        decoder_vector[controller]["parse_status"]
        for controller in ("ryu", "floodlight", "onos", "opendaylight")
    ]
    if all(status == "success" for status in statuses):
        return "all_success"
    if all(status != "success" for status in statuses):
        return "all_fail"
    return "mixed"


def append_decoder_vector_record(
    decoder_resources,
    father_strategy,
    child_strategy,
    ryu_result,
    floodlight_result,
    onos_result,
    odl_result,
):
    """Append normalized Decoder outcomes without affecting selection logic."""
    vector_path = decoder_resources.get("decoder_vector_file")
    if vector_path is None:
        return
    decoder_vector = {
        "ryu": _normalize_decoder_outcome("ryu", ryu_result),
        "floodlight": _normalize_decoder_outcome("floodlight", floodlight_result),
        "onos": _normalize_decoder_outcome("onos", onos_result),
        "opendaylight": _normalize_decoder_outcome("opendaylight", odl_result),
    }
    record = {
        "schema_version": 2,
        "timestamp_utc": dt.datetime.utcnow().isoformat(timespec="microseconds") + "Z",
        "generation": child_strategy.first_added_time,
        "father_strategy": father_strategy.to_file().strip(),
        "strategy": child_strategy.to_file().strip(),
        "decoder_vector": decoder_vector,
        "parse_status_vector": {
            controller: decoder_vector[controller]["parse_status"]
            for controller in ("ryu", "floodlight", "onos", "opendaylight")
        },
        "discrepancy_predicate": _decoder_vector_predicate(decoder_vector),
        "selection_saved_reason": child_strategy.saved_reason,
        "selection_mutate_weight": child_strategy.mutate_weight,
        "selection_no_good_count": child_strategy.no_good_count,
        "selection_handicap": getattr(child_strategy, "handicap", None),
    }
    vector_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file=vector_path, mode="a+", encoding="utf-8") as vector_file:
        vector_file.write(json.dumps(record, sort_keys=True) + "\n")
        vector_file.write("\n")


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

def action_mutation(population, config=DEFAULT_EXPERIMENT_CONFIG):
    offspring = copy.deepcopy(population)

    del_index = []
    for i in range(len(offspring)):
        mutation_finished = False
        while not mutation_finished:
            strategy_mutated = copy.deepcopy(offspring[i])
            random_float = random.random()
            operation = choose_mutation_operation(random_float, config)
            if operation == "action_list":
                mutate_action_list(strategy_mutated, config)
            else:
                mutate_individual_action(strategy_mutated, config)
            mutation_finished = True
        offspring[i] = strategy_mutated
    return offspring

def crossover(population):
    offspring = copy.deepcopy(population)
    for i in range(1,len(offspring),2):
        ind = offspring[i-1]
        mate(ind,offspring[i])

    return offspring

def crossover_and_action_mutation(population, config=DEFAULT_EXPERIMENT_CONFIG):
    random_float = random.random()
    operation = choose_evolution_operation(random_float, config)
    if operation == "crossover":
        return crossover(population)
    else:
        return action_mutation(population, config)


def mate(ind1,ind2):
    action_str1 = ind1.action
    action_str2 = ind2.action
    action_list1 = action_str1.split("|")
    action_list2 = action_str2.split("|")
    if ind1.pkt_type == ind2.pkt_type:
        action_list1,action_list2 = no_limit_swap(action_list1,action_list2)
        
        action_list1 = action_list_sort(action_list1)
        action_list2 = action_list_sort(action_list2)
        
        new_action_str1 = "|".join(action_list1)
        ind1.action = new_action_str1
        new_action_str2 = "|".join(action_list2)
        ind2.action = new_action_str2
    else:
        action_list1,action_list2 = conditional_swap(action_list1,action_list2)
        
        action_list1 = action_list_sort(action_list1)
        action_list2 = action_list_sort(action_list2)

        new_action_str1 = "|".join(action_list1)
        ind1.action = new_action_str1
        new_action_str2 = "|".join(action_list2)
        ind2.action = new_action_str2
    
def no_limit_swap(action_list1,action_list2): 

    list1_index = random.randint(0,len(action_list1)-1)
    list2_index = random.randint(0,len(action_list2)-1)
    new_action_list1 = action_list1[0:list1_index]+action_list2[list2_index:]
    new_action_list2 = action_list2[0:list2_index]+action_list1[list1_index:]
    return new_action_list1,new_action_list2

def conditional_swap(action_list1,action_list2):
    list1_index = random.randint(0,len(action_list1)-1)
    list2_index = random.randint(0,len(action_list2)-1)

    list1_swap = []
    list2_swap = []
    list1_no_swap = []
    list2_no_swap = []

    for item in action_list1[list1_index:]:
        action_type = item.split(",")[0]
        if action_type == "MOD" or action_type == "ADD"  or action_type == "DEL" :
            list1_no_swap.append(item)
        else:
            list1_swap.append(item)
    for item in action_list2[list2_index:]:
        action_type = item.split(",")[0]
        if action_type == "MOD" or action_type == "ADD"  or action_type == "DEL" :
            list2_no_swap.append(item)
        else:
            list2_swap.append(item)
    new_action_list1 = action_list1[0:list1_index]+list1_no_swap+list2_swap
    new_action_list2 = action_list2[0:list2_index]+list2_no_swap+list1_swap

    return new_action_list1,new_action_list2

def mutate_individual_action(strategy_mutated, config=DEFAULT_EXPERIMENT_CONFIG):
    # individual mutation
    strategy_mutated.mutate(config)
    # check strategy
    now_action_list = strategy_mutated.action.split("|")
    new_action_list = action_list_sort(now_action_list)
    strategy_mutated.action = "|".join(new_action_list)
    return strategy_mutated

def mutate_action_list(strategy_mutated, config=DEFAULT_EXPERIMENT_CONFIG):
    # action list mutation
    strategy_mutated.mutate_action_list(config)
    # check strategy
    now_action_list = strategy_mutated.action.split("|")
    new_action_list = action_list_sort(now_action_list)
    strategy_mutated.action = "|".join(new_action_list)
    return strategy_mutated

def action_list_sort(action_list):
    drop_action_list = []
    dup_action_list = []
    delay_action_list = []
    build_action_list = []
    add_action_list = []
    del_action_list = []
    mod_action_list = []
    for item in action_list:
        action_type = item.split(",")[0]
        if action_type == "DROP":
            drop_action_list.append(item)
        elif action_type == "DUP":
            dup_action_list.append(item)
        elif action_type == "DELAY":
            delay_action_list.append(item)
        elif action_type == "BUILD":
            build_action_list.append(item)
        elif action_type == "ADD":
            add_action_list.append(item)
        elif action_type == "DEL":
            del_action_list.append(item)
        elif action_type == "MOD":
            mod_action_list.append(item)
    
    

    # rule 1 : DROP invalidates operations other than BUILD
    if drop_action_list != []:
        dup_action_list = []
        delay_action_list = []
        add_action_list = []
        del_action_list = []
        mod_action_list = []
    
    # rule2 : multiple DUP,DELAY,DROP only the first one reserved
    if len(dup_action_list) > 1 :
        new_dup_action_list = []
        new_dup_action_list.append(dup_action_list[0])
        dup_action_list = copy.deepcopy(new_dup_action_list)
    if len(delay_action_list) > 1 :
        new_delay_action_list = []
        new_delay_action_list.append(delay_action_list[0])
        delay_action_list = copy.deepcopy(new_delay_action_list)
    if len(drop_action_list) >1 :
        new_drop_action_list = []
        new_drop_action_list.append(drop_action_list[0])
        drop_action_list = copy.deepcopy(new_drop_action_list)

    # rule3 : Mod the same field multiple times, keeping only the last one
    del_index_list = []
    for i in range(0,len(mod_action_list),1):
        for j in range (i+1,len(mod_action_list),1):
            field1 = re.findall('field=\(.*?\)',mod_action_list[i])[0]
            field1 = field1.split("=")[1]
            field1 = field1.replace('(', '')
            field1 = field1.replace(')', '')

            field2 = re.findall('field=\(.*?\)',mod_action_list[j])[0]
            field2 = field2.split("=")[1]
            field2 = field2.replace('(', '')
            field2 = field2.replace(')', '')
            if field1 == field2:
                del_index_list.append(i)
                break
    # dynamic delete the corresponding index , should not use del
    counter = 0 
    for index in del_index_list:
        mod_action_list.pop(index-counter)
        counter += 1

    # rule 4 : MOD type must be the second last in the mod_action_list( length will not be MOD )
    version_index = len(mod_action_list)-1
    if version_index <= 0:
        pass
    else:
        for index in range(0,len(mod_action_list),1):
            field = re.findall('field=\(.*?\)',mod_action_list[index])[0]
            field = field.split("=")[1]
            field = field.replace('(', '')
            field = field.replace(')', '')
            if field == "type":
                version_index = index
                break
        if version_index != len(mod_action_list)-1:
            mod_action_list[version_index],mod_action_list[len(mod_action_list)-1] = mod_action_list[len(mod_action_list)-1],mod_action_list[version_index]

    # rule 5 : MOD version must be the last in the mod_action_list( length will not be MOD )
    version_index = len(mod_action_list)-1
    if version_index <= 0:
        pass
    else:
        for index in range(0,len(mod_action_list),1):
            field = re.findall('field=\(.*?\)',mod_action_list[index])[0]
            field = field.split("=")[1]
            field = field.replace('(', '')
            field = field.replace(')', '')
            if field == "version":
                version_index = index
                break
        if version_index != len(mod_action_list)-1:
            mod_action_list[version_index],mod_action_list[len(mod_action_list)-1] = mod_action_list[len(mod_action_list)-1],mod_action_list[version_index]

    # rule 6 : action list execution order
    new_action_list = add_action_list+del_action_list+mod_action_list+drop_action_list+build_action_list+delay_action_list+dup_action_list
    return new_action_list 


def population_str_to_strategy(population_str_list):
    population = []
    for strategy_str in population_str_list:
        strategy = strategy_process(strategy_str)
        population.append(strategy)
    return population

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

def comment_reomved(init_population):
    init_population = [individual for individual in init_population if type(individual) is not str]
    return init_population


def genetic_solve(config=DEFAULT_EXPERIMENT_CONFIG):
    seed_random_generators(config.seed)
    
    hall = {}

    strategy_Gen = StrategyGenerator(config=config)
    
    strategy_Gen.build_strategies()
    
    # initialize population generation
    population = select_initial_population(
        strategy_Gen.strategy_list,
        config.initial_population_size,
    )
    before_hash = []
    before_hash = [stable_digest(ind.to_str()) for ind in population]
    offsprings = []
    try:
        offspring = []
        gen = 0
        while(True):
            if (len(population)==0): break
            gen += 1
            strategy_index = 0
            priority_population = []
            current_seed_source = 'population'
            fuzz_time = 0
            
            while strategy_index < len(population):
                pickpb = random.random()
                if len(priority_population)!=0 and pickpb < 0.66:
                    current_seed_source = 'priority'
                    population.append(copy.deepcopy(priority_population[0]))
                    seed_ind = population[-1]
                    seed_ind.was_fuzzed = True
                    del priority_population[0]
                
                else:
                    current_seed_source = 'population'
                    seed_ind = population[strategy_index]
                    strategy_index += 1
                
                # same individual has been mutation
                if seed_ind.was_fuzzed == True and current_seed_source == 'population':
                    continue
                fuzz_time += 1
                task_sequence = [copy.deepcopy(seed_ind) for x in range(math.ceil(seed_ind.perf_score/100))]
                offspring  = crossover_and_action_mutation(task_sequence, config)
                for seed in offspring:
                    if current_seed_source == 'priority':
                        seed.source_dict["priority"] += 1
                    else:
                        seed.source_dict["population"] += 1
                    seed.hash = stable_digest(seed.to_str())
                
                # judge whether offspring should be added
                offspring = selection_next_generation(offspring,seed_ind,gen,before_hash)

                if len(offspring) != 0:
                    seed_ind.has_child = True
                
                add2priority = 0
                add2pop = 0
                for new_ind in offspring:
                    if new_ind.saved_reason == '++':
                        priority_population.append(new_ind)
                        add2priority += 1
                    else:
                        population.append(new_ind)
                        add2pop += 1
            population = list(filter(lambda x: x.no_good_count <= 4 or (x.no_good_count <= 8 and x.has_child == False),population))  
    except KeyboardInterrupt:
        pass

    finally:
        pass

    return hall

def genetic_solve_one_generation(
    population,
    gen,
    before_hash,
    config=DEFAULT_EXPERIMENT_CONFIG,
    decoder_resources=None,
):
    population = comment_reomved(population)
    strategy_index = 0
    priority_population = []
    original_len = len(population)
    current_seed_source = 'population'
    offsprings = []
    while strategy_index < len(population):
        pickpb = random.random()
        if len(priority_population)!=0 and pickpb < 0.66:
            current_seed_source = 'priority'
            population.append(copy.deepcopy(priority_population[0]))
            seed_ind = population[-1]
            seed_ind.was_fuzzed = True
            del priority_population[0]
        
        else:
            current_seed_source = 'population'
            seed_ind = population[strategy_index]
            strategy_index += 1
        
        # same individual has been mutation
        if seed_ind.was_fuzzed == True and current_seed_source == 'population':
            continue
        
        task_sequence = [copy.deepcopy(seed_ind) for x in range(math.ceil(seed_ind.perf_score/100))]

        offspring  = crossover_and_action_mutation(task_sequence, config)
        
        for seed in offspring:
            if current_seed_source == 'priority':
                seed.source_dict["priority"] += 1
            else:
                seed.source_dict["population"] += 1
            seed.hash = stable_digest(seed.to_file())
        
        # judge whether offspring should be added
        offspring = selection_next_generation(
            offspring,
            seed_ind,
            gen,
            before_hash,
            decoder_resources=decoder_resources,
        )
        if len(offspring) != 0:
            seed_ind.has_child = True

        offsprings += offspring
    
    add2priority = 0
    add2pop = 0
    for new_ind in offsprings:
        if new_ind.saved_reason == '++':
            priority_population.append(new_ind)
            population.append(new_ind)
            add2priority += 1
        else:
            population.append(new_ind)
            add2pop += 1
    next_population = list(filter(lambda x: x.no_good_count <= 7 or (x.no_good_count <= 14 and x.has_child == False),population))
    
    if len(next_population) > original_len:
        next_population.sort(key=lambda x:x.perf_score)
        next_population = next_population[0:original_len]
    return next_population,offsprings,priority_population

def genetic_solve_one_generation_without_decoder(
    population,
    gen,
    before_hash,
    config=DEFAULT_EXPERIMENT_CONFIG,
):
    population = comment_reomved(population)

    strategy_index = 0
    priority_population = []
    current_seed_source = 'population'
    offsprings = []
    while strategy_index < len(population):
        pickpb = random.random()
        if len(priority_population)!=0 and pickpb < 0.66:
            current_seed_source = 'priority'
            population.append(copy.deepcopy(priority_population[0]))
            seed_ind = population[-1]
            seed_ind.was_fuzzed = True
            del priority_population[0]
        else:
            current_seed_source = 'population'
            seed_ind = population[strategy_index]
            strategy_index += 1
        
        # same individual has been mutation
        if seed_ind.was_fuzzed == True and current_seed_source == 'population':
            continue
        
        task_sequence = [copy.deepcopy(seed_ind) for x in range(math.ceil(seed_ind.perf_score/100))]

        offspring  = crossover_and_action_mutation(task_sequence, config)
        
        for seed in offspring:
            if current_seed_source == 'priority':
                seed.source_dict["priority"] += 1
            else:
                seed.source_dict["population"] += 1
            seed.hash = stable_digest(seed.to_file())
        
        # judge whether offspring should be added
        offspring = selection_next_generation_without_decoder(offspring,seed_ind,gen,before_hash)
        if len(offspring) != 0:
            seed_ind.has_child = True

        offsprings += offspring
    
    add2priority = 0
    add2pop = 0
    for new_ind in offsprings:
        if new_ind.saved_reason == '++':
            priority_population.append(new_ind)
            population.append(new_ind)
            add2priority += 1
        else:
            population.append(new_ind)
            add2pop += 1
    next_population = list(filter(lambda x: x.no_good_count <= 4 or (x.no_good_count <= 8 and x.has_child == False),population))
    return next_population,offsprings,priority_population


def selection_next_generation(
    individuals,
    seed_ind,
    gen,
    before_hash,
    decoder_resources=None,
):
    """
    Select individual from the last generation based on OpenFlow Decoder 
    Core thought : if one packet sequence can be parsed successfully by one Decoder while failing in other Decoder,
    good sign for difference in multiple controller
    """
    chosen = []
    father_strategy = seed_ind
    handicap = 0 
    resources = normalize_decoder_resources(decoder_resources)

    for i in range(len(individuals)):
        child_strategy = individuals[i]
        child_strategy.first_added_time = gen
        if child_strategy.hash not in before_hash:
            before_hash.append(child_strategy.hash)
            # whether to limit the length of action list??
            pcap_path = str(resources["pcap"])
            ryu_result = ryu_decoder_parsered_result(pcap_path,child_strategy.to_file())
            fl_jar_path = str(resources["floodlight_jar"])
            onos_jar_path = str(resources["onos_jar"])
            odl_jar_path = str(resources["opendaylight_jar"])
            jvmPath = str(resources["jvm"])
            if not jpype.isJVMStarted():
                jpype.startJVM(jvmPath, "-ea",classpath=[fl_jar_path,onos_jar_path,odl_jar_path])
            floodlight_result = fl_decoder_parsered_result(pcap_path,child_strategy.to_file())
            onos_result = onos_decoder_parsered_result(pcap_path,child_strategy.to_file())
            odl_result = odl_decoder_parsered_result(pcap_path,child_strategy.to_file())

            # all succeed , bad
            if ryu_result[0] == "succeed" and floodlight_result[0] == "succeed" and onos_result[0]== "succeed" and odl_result[0] == "succeed":
                father_strategy.no_good_count += 1
                child_strategy.mutate_weight = 0
                handicap += 1

            # one decoder failed, but others succeed ,very very interesting
            elif ryu_result[0] == "succeed" or floodlight_result[0] == "succeed" or onos_result[0]== "succeed" or odl_result[0] == "succeed":
                child_strategy.mutate_weight += 2
                child_strategy.saved_reason = "++"
                if father_strategy.no_good_count >= 2 :
                    father_strategy.no_good_count -= 2
                else:
                    father_strategy.no_good_count = 0
                child_strategy.no_good_count = 0
            
            # all decoder failed ,little interesting 
            else:
                file_name = resources["interesting_strategy_file"]
                interest_str = "father_strategy:{}strategy:{}ryu:{} floodlight:{},onos:{},odl:{}\n\n".format(father_strategy.to_file(),child_strategy.to_file(),ryu_result,floodlight_result,onos_result,odl_result)
                with open(file=file_name, mode='a+', encoding="utf-8") as interest_file:
                    interest_file.write(interest_str)
                if child_strategy.mutate_weight >= 1:
                    child_strategy.mutate_weight -= 1
                child_strategy.saved_reason = "+"
                child_strategy.no_good_count += 1

            try:
                append_decoder_vector_record(
                    resources,
                    father_strategy,
                    child_strategy,
                    ryu_result,
                    floodlight_result,
                    onos_result,
                    odl_result,
                )
            except Exception:
                pass
            
            if child_strategy.saved_reason == "+" or child_strategy.saved_reason == "++":
                child_strategy.handicap = handicap
                chosen.append(copy.deepcopy(child_strategy))
                handicap -= 1
        else:
            pass
        
    
    for i in range(len(chosen)):
        chosen[i].perf_score = calculate_score(chosen[i])
  
    return chosen

def selection_next_generation_without_decoder(individuals,seed_ind,gen,before_hash):
    """
    Select individual from the last generation based on OpenFlow Decoder 
    Core thought : if one packet sequence can be parsed successfully by one Decoder while failing in other Decoder,
    good sign for difference in multiple controller
    """
    chosen = []
    father_strategy = seed_ind
    handicap = 0 

    for i in range(len(individuals)):

        child_strategy = individuals[i]
        child_strategy.first_added_time = gen

        if child_strategy.hash not in before_hash:
            child_strategy.mutate_weight += 2
            child_strategy.saved_reason = "++"
            if father_strategy.no_good_count >= 2 :
                father_strategy.no_good_count -= 2
            else:
                father_strategy.no_good_count = 0
            child_strategy.no_good_count = 0
            child_strategy.handicap = handicap
            chosen.append(copy.deepcopy(child_strategy))
            handicap -= 1
    
    for i in range(len(chosen)):
        chosen[i].perf_score = calculate_score(chosen[i])
  
    return chosen

def calculate_score(individual):
    """
    Like afl, we calculate mutate weight based on individual's depth handicap and init mutate_weight

    Args:
        individual (Strategy): Single Strategy
    """
    if individual.mutate_weight <=4: perf_score = 1000     # 8 100 |2
    #elif individual.mutate_weight <=4: perf_score = 200
    elif individual.mutate_weight <=8: perf_score = 1500   # 16 200 | 8 400
    elif individual.mutate_weight <=12: perf_score = 2000  # 24 400 | 12 800
    else :                              perf_score = 3000   # 800 | 1200

    # Adjust score based on handicap . Handicap is proportional to how late in the game we learned about this path. Latecommers are allowed to run for a bit longer 
    # until they catch up 
    if (individual.handicap >= 4):
        perf_score *=2     # 4
    elif (individual.handicap):
        perf_score *=1     # 2

    # Adjust score based on input depth , under the assumption that fuzzing deeper test cases is more likely to reveal security problem
    if   individual.get_action_list_len() < 2 : pass
    elif individual.get_action_list_len() >=2 and individual.depth <=3 : perf_score*=3 
    elif individual.depth >=4 and individual.depth <=5 : perf_score*=4 
    else :                                                 perf_score*=5 

    # reduce + mutate_time
    if individual.saved_reason == '+':
        perf_score = perf_score/2
    # Make sure that we don't go over limit
    if (perf_score > 40 * 100) : perf_score = 4000

    return perf_score/2

if __name__ == "__main__":
    strategy1 = "[0,of_aggregate_stats_reply,*,DROP,f=True]"
    strategy2 = "[0,of_aggregate_stats_reply,*,DELAY,s=1]"
    strategy3 = "[0,of_table_stats_reply,*,DUP,n=2]"
    strategy4 = "[0,of_aggregate_stats_reply,*,MOD,field=(version)&val=(0x66)]"
    strategy5 = "[0,of_packet_in,*,ADD,field=(match.match)&val=({'in_port': '0xa28b8e02', 'in_phy_port': '0xf715434d', 'eth_src': [142, 140, 73, 151, 166, 54], 'eth_dst': [86, 117, 108, 238, 140, 246], 'eth_type': '0x3b96', 'ip_proto': '0xf1'})]"
    strategy6 = "[0,of_packet_in,*,DEL,field=(match.match)]"
    strategy7 = "[0,of_queue_get_config_reply,*,BUILD,type=(of_aggregate_stats_reply)&val=({'xid': '0x5502c42f', 'flags': '0xf6b6', 'packet_count': '0xe514eba1e014f151', 'byte_count': '0x693aadae70d1749c', 'flow_count': '0x6142bbc7'})]"
    strategy8 = "[0,of_flow_removed,*,MOD,field=(match.match.oxm_list.eth_type)&val=(0x93a2)]"
    strategy9 = "[0,of_role_reply,*,MOD,field=(role)&val=(0x2b20471b)]"
    strategy10 = "[0,of_packet_in,*,ADD,field=(match.match)&val=({'in_phy_port': '0xfffffff7'})]"
    strategy11 = "[0,of_port_stats_reply,*,ADD,field=(entries.port_stats_entry)&val=({'port_no': '0xba100c09', 'rx_packets': 0, 'tx_packets': '0xae69831f1f1da02a', 'rx_bytes': '0xb362e76ae0e72589', 'tx_bytes': '0x2a757497757bd8f2', 'rx_dropped': '0x63ee2b03667c4ba5', 'tx_dropped': '0xfd270ac6a114252a', 'rx_errors': '0xc68dad04d417c2a6', 'tx_errors': '0x47180883473bd817', 'rx_frame_err': '0xee11c8dc09335abc', 'rx_over_err': '0x57cfbbf9dc41f5d3', 'rx_crc_err': '0xd1b24e4cadeb8461', 'collisions': '0xc1aca9cca8fc20a2', 'duration_sec': '0x6e656fea', 'duration_nsec': '0x80875690'})]"
    strategy12 = "[0,of_aggregate_stats_reply,*,BUILD,type=(of_port_status)&val=({'xid': '0xed03e81c', 'reason': '0x31', 'desc': {'port_desc': {'port_no': '0x4356bc10', 'hw_addr': '[101, 135, 129, 252, 29, 29]', 'name': 'ZR53fFHwpamnNYhA9vB', 'config': '0xb929481f', 'state': '0xa0a0d76f', 'curr': '0x24def02f', 'advertised': '0x5fef1881', 'supported': '0xdcac5049', 'peer': '0x280b1a5c', 'curr_speed': '0xff5941b9', 'max_speed': '0xaf325c5a'}}})]"

    strategy13 = "[0,of_packet_in,*,BUILD,type=(of_flow_stats_reply)&val=({'xid': '0xaf1db94c', 'flags': '0x68cc', 'entries': [{'flow_stats_entry': {'table_id': '0xc', 'duration_sec': '0x2c6e0ed', 'duration_nsec': '0xece545af', 'priority': '0x686d', 'idle_timeout': '0xe5b8', 'hard_timeout': '0xf726', 'flags': '0x961a', 'cookie': '0x406e00f3', 'packet_count': '0x9bc37b2f5d8c7692', 'byte_count': '0x2eb650c5c61a1d32', 'match': {'match': {'oxm_list': [{'arp_tha': '[58, 207, 23, 126, 58, 161]', 'eth_dst': '[210, 106, 87, 119, 79, 197]', 'ipv6_dst': 'b5258bcbeec178a66388a30a008e068b', 'arp_spa': '0xe9d25247', 'tcp_dst': '0xe55b', 'ipv4_dst': '0xb4e2d23e', 'icmpv4_type': '0x82', 'ipv6_nd_target': '287d1e55fd6833b681801e660d651bbb', 'vlan_pcp': '0xe3', 'metadata': '0x8a3df42501df75e8', 'mpls_label': '0x9a9c60ad', 'arp_sha': '[10, 150, 119, 153, 34, 48]', 'sctp_src': '0x5292', 'eth_type': '0xc705', 'in_phy_port': '0x2629bd89', 'vlan_vid': '0x5dd5', 'ipv6_nd_tll': '[168, 2, 100, 204, 16, 190]', 'ipv6_flabel': '0xfec190a0', 'arp_tpa': '0x23e92cd0', 'eth_src': '[237, 204, 70, 231, 187, 64]', 'sctp_dst': '0x5734', 'in_port': '0xfa58adac', 'ipv6_src': '3a7b40a408130c33a7cb2323e30f8284', 'arp_op': '0x4a9e'}]}}, 'instructions': [{}]}}]})]"
    strategy14 = "[0,of_packet_in,*,MOD,field=(total_len)&val=(0x810b)|MOD,field=(version)&val=(0x07)]"
    strategy15 = "[0,of_packet_in,*,MOD,field=(total_len)&val=(0x810b)|DUP,n=2|BUILD,type=(of_features_request)&val=({'xid': '0xde000f6f'})|DROP,f=True]"
    strategy16 = "[0,of_role_reply,*,DELAY,s=1|MOD,field=(role)&val=(0x2b20471b)|DUP,n=5|DROP,f=True]"
    strategy17 = "[0,of_role_reply,*,DELAY,s=1|MOD,field=(role)&val=(0x2b20471b)|DUP,n=5|DELAY,s=2|DELAY,s=3|DELAY,s=4]"
    strategy18 = "[0,of_role_reply,*,DELAY,s=1|DUP,n=5|DUP,n=6|DUP,n=7|DUP,n=8|DUP,n=9]"
    strategy19 = "[0,of_role_reply,*,DELAY,s=1|MOD,field=(role)&val=(0x2b20471b)|MOD,field=(role)&val=(0x12345678)|MOD,field=(role)&val=(0x76543210)|MOD,field=(role)&val=(0x22223333)|MOD,field=(role)&val=(0x44445555)]"
    strategy20 = "[0,of_role_reply,*,MOD,field=(total_len)&val=(0x810b)|MOD,field=(version)&val=(0x07)|DELAY,s=1|MOD,field=(role)&val=(0x2b20471b)]"

    genetic_solve()
