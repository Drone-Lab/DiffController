import hashlib
import math
import random
import threading
import time
from dataclasses import dataclass


MIN_INITIAL_POPULATION_SIZE = 50
DEFAULT_STRATEGY_BUDGET = 1000
DEFAULT_WALL_CLOCK_BUDGET_SECONDS = 3600.0


@dataclass(frozen=True)
class ExperimentConfig:
    seed: int = 0
    initial_population_size: int = MIN_INITIAL_POPULATION_SIZE
    strategy_budget: int = DEFAULT_STRATEGY_BUDGET
    wall_clock_budget_seconds: float = DEFAULT_WALL_CLOCK_BUDGET_SECONDS
    add_probability: float = 0.80
    delete_probability: float = 0.20
    crossover_probability: float = 0.40
    mutation_probability: float = 0.60
    action_list_mutation_probability: float = 0.50
    individual_mutation_probability: float = 0.50
    delay_min_seconds: int = 0
    delay_max_seconds_exclusive: int = 20

    def __post_init__(self):
        if self.initial_population_size < MIN_INITIAL_POPULATION_SIZE:
            raise ValueError(
                "initial population size must be at least {}".format(
                    MIN_INITIAL_POPULATION_SIZE
                )
            )

        if (
            isinstance(self.strategy_budget, bool)
            or not isinstance(self.strategy_budget, int)
            or self.strategy_budget <= 0
        ):
            raise ValueError("strategy budget must be positive")
        if (
            not math.isfinite(self.wall_clock_budget_seconds)
            or self.wall_clock_budget_seconds <= 0
        ):
            raise ValueError("wall-clock budget must be positive")

        probability_pairs = (
            ("add/delete", self.add_probability, self.delete_probability),
            (
                "crossover/mutation",
                self.crossover_probability,
                self.mutation_probability,
            ),
            (
                "action-list/individual mutation",
                self.action_list_mutation_probability,
                self.individual_mutation_probability,
            ),
        )
        for name, first, second in probability_pairs:
            if not 0.0 <= first <= 1.0 or not 0.0 <= second <= 1.0:
                raise ValueError("{} probabilities must be in [0, 1]".format(name))
            if not math.isclose(first + second, 1.0, rel_tol=0.0, abs_tol=1e-9):
                raise ValueError("{} probabilities must sum to 1".format(name))

        if self.delay_min_seconds < 0:
            raise ValueError("minimum DELAY must be non-negative")
        if self.delay_max_seconds_exclusive <= self.delay_min_seconds:
            raise ValueError("DELAY range must be non-empty")


DEFAULT_EXPERIMENT_CONFIG = ExperimentConfig()


class ExperimentBudget:
    """Thread-safe strategy and wall-clock budget for one experiment run."""

    def __init__(self, config=DEFAULT_EXPERIMENT_CONFIG, monotonic=time.monotonic):
        self._strategy_budget = config.strategy_budget
        self._wall_clock_budget_seconds = config.wall_clock_budget_seconds
        self._monotonic = monotonic
        self._started_at = monotonic()
        self._completed_strategies = 0
        self._in_flight_strategies = 0
        self._lock = threading.Lock()

    @property
    def completed_strategies(self):
        with self._lock:
            return self._completed_strategies

    @property
    def in_flight_strategies(self):
        with self._lock:
            return self._in_flight_strategies

    def exhaustion_reason(self):
        with self._lock:
            return self._exhaustion_reason_unlocked()

    def try_reserve_strategy(self):
        """Reserve one executable strategy without exceeding either budget."""
        with self._lock:
            reason = self._exhaustion_reason_unlocked()
            if reason is not None:
                return False, reason
            self._in_flight_strategies += 1
            return True, None

    def complete_strategy(self):
        with self._lock:
            if self._in_flight_strategies <= 0:
                raise RuntimeError("no in-flight strategy to complete")
            self._in_flight_strategies -= 1
            self._completed_strategies += 1

    def cancel_strategy(self):
        with self._lock:
            if self._in_flight_strategies <= 0:
                raise RuntimeError("no in-flight strategy to cancel")
            self._in_flight_strategies -= 1

    def _exhaustion_reason_unlocked(self):
        reserved_strategies = (
            self._completed_strategies + self._in_flight_strategies
        )
        if reserved_strategies >= self._strategy_budget:
            return "strategy_budget"
        if self._monotonic() - self._started_at >= self._wall_clock_budget_seconds:
            return "wall_clock_budget"
        return None


def add_experiment_arguments(parser):
    parser.add_argument("--seed", type=int, default=DEFAULT_EXPERIMENT_CONFIG.seed)
    parser.add_argument(
        "--initial-population-size",
        type=int,
        default=DEFAULT_EXPERIMENT_CONFIG.initial_population_size,
    )
    parser.add_argument(
        "--strategy-budget",
        type=int,
        default=DEFAULT_EXPERIMENT_CONFIG.strategy_budget,
    )
    parser.add_argument(
        "--wall-clock-budget-seconds",
        type=float,
        default=DEFAULT_EXPERIMENT_CONFIG.wall_clock_budget_seconds,
    )
    parser.add_argument(
        "--add-probability",
        type=float,
        default=DEFAULT_EXPERIMENT_CONFIG.add_probability,
    )
    parser.add_argument(
        "--delete-probability",
        type=float,
        default=DEFAULT_EXPERIMENT_CONFIG.delete_probability,
    )
    parser.add_argument(
        "--crossover-probability",
        type=float,
        default=DEFAULT_EXPERIMENT_CONFIG.crossover_probability,
    )
    parser.add_argument(
        "--mutation-probability",
        type=float,
        default=DEFAULT_EXPERIMENT_CONFIG.mutation_probability,
    )
    parser.add_argument(
        "--action-list-mutation-probability",
        type=float,
        default=DEFAULT_EXPERIMENT_CONFIG.action_list_mutation_probability,
    )
    parser.add_argument(
        "--individual-mutation-probability",
        type=float,
        default=DEFAULT_EXPERIMENT_CONFIG.individual_mutation_probability,
    )
    return parser


def experiment_config_from_mapping(values):
    return ExperimentConfig(
        seed=values["seed"],
        initial_population_size=values["initial_population_size"],
        strategy_budget=values["strategy_budget"],
        wall_clock_budget_seconds=values["wall_clock_budget_seconds"],
        add_probability=values["add_probability"],
        delete_probability=values["delete_probability"],
        crossover_probability=values["crossover_probability"],
        mutation_probability=values["mutation_probability"],
        action_list_mutation_probability=values[
            "action_list_mutation_probability"
        ],
        individual_mutation_probability=values[
            "individual_mutation_probability"
        ],
    )


def seed_random_generators(seed):
    random.seed(seed)


def stable_digest(value):
    if isinstance(value, str):
        value = value.encode("utf-8")
    if not isinstance(value, bytes):
        raise TypeError("stable_digest expects str or bytes")
    return int.from_bytes(hashlib.sha256(value).digest(), byteorder="big")


def random_delay_seconds(config=DEFAULT_EXPERIMENT_CONFIG, rng=random):
    return rng.randrange(
        config.delay_min_seconds,
        config.delay_max_seconds_exclusive,
    )


def choose_action_list_operation(draw, config=DEFAULT_EXPERIMENT_CONFIG):
    _validate_draw(draw)
    if draw < config.add_probability:
        return "add"
    return "delete"


def choose_evolution_operation(draw, config=DEFAULT_EXPERIMENT_CONFIG):
    _validate_draw(draw)
    if draw < config.crossover_probability:
        return "crossover"
    return "mutation"


def choose_mutation_operation(draw, config=DEFAULT_EXPERIMENT_CONFIG):
    _validate_draw(draw)
    if draw < config.action_list_mutation_probability:
        return "action_list"
    return "individual"


def select_initial_population(
    strategy_list,
    population_size,
    rng=random,
):
    if population_size < MIN_INITIAL_POPULATION_SIZE:
        raise ValueError(
            "initial population size must be at least {}".format(
                MIN_INITIAL_POPULATION_SIZE
            )
        )

    population = [item for item in strategy_list if not isinstance(item, str)]
    if len(population) < population_size:
        raise ValueError(
            "requested {} initial strategies, but only {} are available".format(
                population_size,
                len(population),
            )
        )

    strategies_by_type = {}
    for index, strategy in enumerate(population):
        strategies_by_type.setdefault(strategy.pkt_type, []).append(index)

    selected_indices = []
    type_groups = list(strategies_by_type.values())
    if len(type_groups) <= population_size:
        for group in type_groups:
            selected_indices.append(rng.choice(group))
    else:
        for group in rng.sample(type_groups, population_size):
            selected_indices.append(rng.choice(group))

    selected_index_set = set(selected_indices)
    remaining_indices = [
        index for index in range(len(population)) if index not in selected_index_set
    ]
    remaining_count = population_size - len(selected_indices)
    if remaining_count:
        selected_indices.extend(rng.sample(remaining_indices, remaining_count))

    return [population[index] for index in selected_indices]


def _validate_draw(draw):
    if not 0.0 <= draw < 1.0:
        raise ValueError("probability draw must be in [0, 1)")
