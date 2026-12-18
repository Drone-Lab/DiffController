"""Canonical two-switch/four-host topology used by revision experiments."""

import re

from mininet.topo import Topo


PREFIX_PATTERN = re.compile(r"^[a-z][a-z0-9]{0,5}$")


class TwoSwitchFourHostTopo(Topo):
    """Two OpenFlow switches with two hosts attached to each switch."""

    def build(self, prefix="dc"):
        if not PREFIX_PATTERN.fullmatch(prefix):
            raise ValueError(
                "topology prefix must match {}".format(PREFIX_PATTERN.pattern)
            )

        switch1 = self.addSwitch("{}-s1".format(prefix), dpid="1")
        switch2 = self.addSwitch("{}-s2".format(prefix), dpid="2")
        hosts = [
            self.addHost("{}-h{}".format(prefix, index), ip="10.0.0.{}/24".format(index))
            for index in range(1, 5)
        ]

        self.addLink(switch1, hosts[0])
        self.addLink(switch1, hosts[1])
        self.addLink(switch2, hosts[2])
        self.addLink(switch2, hosts[3])
        self.addLink(switch1, switch2)


topos = {
    "mytopo": lambda prefix="dc": TwoSwitchFourHostTopo(prefix=prefix),
}
