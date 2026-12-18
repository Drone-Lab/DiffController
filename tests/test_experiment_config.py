import argparse
import random
import sys
import unittest
from pathlib import Path


GENERATION_DIR = Path(__file__).resolve().parents[1] / "generation"
sys.path.insert(0, str(GENERATION_DIR))

from experiment_config import (  # noqa: E402
    DEFAULT_EXPERIMENT_CONFIG,
    ExperimentConfig,
    add_experiment_arguments,
    choose_action_list_operation,
    choose_evolution_operation,
    choose_mutation_operation,
    experiment_config_from_mapping,
    random_delay_seconds,
    select_initial_population,
    stable_digest,
)


class DummyStrategy:
    def __init__(self, name, pkt_type):
        self.name = name
        self.pkt_type = pkt_type


class ExperimentConfigTest(unittest.TestCase):
    def test_canonical_defaults(self):
        config = DEFAULT_EXPERIMENT_CONFIG

        self.assertEqual(config.initial_population_size, 50)
        self.assertEqual((config.add_probability, config.delete_probability), (0.8, 0.2))
        self.assertEqual(
            (config.crossover_probability, config.mutation_probability),
            (0.4, 0.6),
        )
        self.assertEqual(
            (
                config.action_list_mutation_probability,
                config.individual_mutation_probability,
            ),
            (0.5, 0.5),
        )

    def test_invalid_population_and_probability_pairs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "at least 50"):
            ExperimentConfig(initial_population_size=49)
        with self.assertRaisesRegex(ValueError, "add/delete probabilities must sum"):
            ExperimentConfig(add_probability=0.7, delete_probability=0.2)

    def test_probability_decisions_use_canonical_boundaries(self):
        self.assertEqual(choose_action_list_operation(0.799999), "add")
        self.assertEqual(choose_action_list_operation(0.8), "delete")
        self.assertEqual(choose_evolution_operation(0.399999), "crossover")
        self.assertEqual(choose_evolution_operation(0.4), "mutation")
        self.assertEqual(choose_mutation_operation(0.499999), "action_list")
        self.assertEqual(choose_mutation_operation(0.5), "individual")

    def test_delay_is_an_integer_in_half_open_interval(self):
        values = [
            random_delay_seconds(rng=random.Random(seed)) for seed in range(200)
        ]

        self.assertTrue(all(isinstance(value, int) for value in values))
        self.assertTrue(all(0 <= value < 20 for value in values))
        self.assertIn(0, values)
        self.assertIn(19, values)

    def test_stable_digest_is_content_based(self):
        self.assertEqual(stable_digest("strategy\n"), stable_digest(b"strategy\n"))
        self.assertNotEqual(stable_digest("strategy\n"), stable_digest("strategy"))

    def test_initial_population_is_seeded_and_spans_message_types(self):
        strategies = ["# comment"]
        for type_index in range(10):
            for strategy_index in range(8):
                strategies.append(
                    DummyStrategy(
                        "type-{}-{}".format(type_index, strategy_index),
                        "of_type_{}".format(type_index),
                    )
                )

        first = select_initial_population(strategies, 50, random.Random(1234))
        second = select_initial_population(strategies, 50, random.Random(1234))

        self.assertEqual([item.name for item in first], [item.name for item in second])
        self.assertEqual(len(first), 50)
        self.assertEqual(len({item.pkt_type for item in first}), 10)

    def test_cli_arguments_build_a_valid_config(self):
        parser = add_experiment_arguments(argparse.ArgumentParser())
        values = vars(
            parser.parse_args(
                [
                    "--seed",
                    "17",
                    "--initial-population-size",
                    "60",
                    "--crossover-probability",
                    "0.25",
                    "--mutation-probability",
                    "0.75",
                ]
            )
        )

        config = experiment_config_from_mapping(values)
        self.assertEqual(config.seed, 17)
        self.assertEqual(config.initial_population_size, 60)
        self.assertEqual(config.crossover_probability, 0.25)
        self.assertEqual(config.mutation_probability, 0.75)


if __name__ == "__main__":
    unittest.main()
