import random
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


GENERATION_DIR = Path(__file__).resolve().parents[1] / "generation"
sys.path.insert(0, str(GENERATION_DIR))

try:
    import interval3  # noqa: F401
except ImportError:
    interval3_was_stubbed = True
    interval3 = types.ModuleType("interval3")
    interval3.Interval = object
    interval3.IntervalSet = object
    sys.modules["interval3"] = interval3
else:
    interval3_was_stubbed = False

from experiment_config import ExperimentConfig  # noqa: E402
from StrategyGenerator import Strategy, StrategyGenerator  # noqa: E402

if interval3_was_stubbed:
    del sys.modules["interval3"]


class StrategyConfigurationTest(unittest.TestCase):
    def test_delay_generation_and_mutation_use_half_open_range(self):
        config = ExperimentConfig(seed=9)
        generator = StrategyGenerator(config=config)

        random.seed(config.seed)
        generated = [
            generator.action_parameters(["DELAY", "DELAY,s={0}", [1]])[0]
            for _ in range(200)
        ]

        strategy = Strategy()
        strategy.action = "DELAY,s=1"
        mutated = []
        for _ in range(200):
            strategy.mutate(config)
            mutated.append(int(strategy.action.split("=")[1]))

        self.assertTrue(all(0 <= value < 20 for value in generated + mutated))
        self.assertIn(0, generated + mutated)
        self.assertIn(19, generated + mutated)

    def test_action_list_mutation_uses_configured_add_delete_probabilities(self):
        strategy = Strategy()
        strategy.pkt_type = "of_hello"
        strategy.action = "DELAY,s=1|DUP,n=2"

        add_config = ExperimentConfig(add_probability=1.0, delete_probability=0.0)
        with mock.patch.object(
            StrategyGenerator,
            "build_action_by_type",
            return_value=["DROP,f=True"],
        ):
            strategy.mutate_action_list(add_config)
        self.assertEqual(len(strategy.action.split("|")), 3)

        delete_config = ExperimentConfig(add_probability=0.0, delete_probability=1.0)
        strategy.mutate_action_list(delete_config)
        self.assertEqual(len(strategy.action.split("|")), 2)

    def test_seed_controls_uint128_generation(self):
        generator = StrategyGenerator()

        random.seed(123)
        first = [generator.process_by_type("uint128") for _ in range(5)]
        random.seed(123)
        second = [generator.process_by_type("uint128") for _ in range(5)]

        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
