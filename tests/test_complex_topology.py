import sys
import unittest
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))


class ComplexTopologyTests(unittest.TestCase):
    def test_historical_tree_supports_controller_prefixes(self):
        from topology.four_switch_four_host_tree import topos

        for prefix in ("ryu", "fl", "onos", "odl"):
            with self.subTest(controller=prefix):
                topology = topos["mytopo"](prefix=prefix)

                self.assertEqual(
                    topology.switches(),
                    ["{}-s{}".format(prefix, index) for index in range(1, 5)],
                )
                self.assertEqual(
                    topology.hosts(),
                    ["{}-h{}".format(prefix, index) for index in range(1, 5)],
                )
                self.assertEqual(len(topology.links()), 7)

    def test_historical_tree_matches_preserved_2023_edges(self):
        from topology.four_switch_four_host_tree import FourSwitchFourHostTreeTopo

        topology = FourSwitchFourHostTreeTopo(prefix="test")
        links = {frozenset(link) for link in topology.links()}

        for index in range(1, 5):
            self.assertIn(
                frozenset(("test-s{}".format(index), "test-h{}".format(index))),
                links,
            )
        for left, right in ((1, 2), (1, 3), (3, 4)):
            self.assertIn(
                frozenset(("test-s{}".format(left), "test-s{}".format(right))),
                links,
            )

    def test_four_switch_ring_supports_controller_prefixes(self):
        from topology.four_switch_four_host_ring import topos

        for prefix in ("ryu", "fl", "onos", "odl"):
            with self.subTest(controller=prefix):
                topology = topos["mytopo"](prefix=prefix)

                self.assertEqual(
                    topology.switches(),
                    ["{}-s{}".format(prefix, index) for index in range(1, 5)],
                )
                self.assertEqual(
                    topology.hosts(),
                    ["{}-h{}".format(prefix, index) for index in range(1, 5)],
                )
                self.assertEqual(len(topology.links()), 8)

    def test_ring_links_are_present(self):
        from topology.four_switch_four_host_ring import FourSwitchFourHostRingTopo

        topology = FourSwitchFourHostRingTopo(prefix="test")
        links = {frozenset(link) for link in topology.links()}

        for index in range(1, 5):
            self.assertIn(
                frozenset(("test-s{}".format(index), "test-h{}".format(index))),
                links,
            )
        for left, right in ((1, 2), (2, 3), (3, 4), (4, 1)):
            self.assertIn(
                frozenset(("test-s{}".format(left), "test-s{}".format(right))),
                links,
            )


if __name__ == "__main__":
    unittest.main()
