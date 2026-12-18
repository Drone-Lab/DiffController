import sys
import unittest
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))


class StandardTopologyTests(unittest.TestCase):
    def test_all_controller_topologies_have_the_same_declared_shape(self):
        from topology.two_switch_four_host import topos

        for prefix in ("ryu", "fl", "onos", "odl"):
            with self.subTest(controller=prefix):
                topology = topos["mytopo"](prefix=prefix)

                self.assertEqual(topology.switches(), ["{}-s1".format(prefix), "{}-s2".format(prefix)])
                self.assertEqual(
                    topology.hosts(),
                    ["{}-h{}".format(prefix, index) for index in range(1, 5)],
                )
                self.assertEqual(len(topology.links()), 5)
                self.assertIn(
                    ("{}-s1".format(prefix), "{}-s2".format(prefix)),
                    topology.links(),
                )

    def test_each_switch_has_two_hosts(self):
        from topology.two_switch_four_host import TwoSwitchFourHostTopo

        topology = TwoSwitchFourHostTopo(prefix="test")
        links = {frozenset(link) for link in topology.links()}

        self.assertIn(frozenset(("test-s1", "test-h1")), links)
        self.assertIn(frozenset(("test-s1", "test-h2")), links)
        self.assertIn(frozenset(("test-s2", "test-h3")), links)
        self.assertIn(frozenset(("test-s2", "test-h4")), links)


if __name__ == "__main__":
    unittest.main()
