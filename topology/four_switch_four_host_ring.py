"""Four-switch/four-host ring topology for revision topology sensitivity tests."""

import re

from mininet.topo import Topo


PREFIX_PATTERN = re.compile(r"^[a-z][a-z0-9]{0,5}$")


class FourSwitchFourHostRingTopo(Topo):
    """Four OpenFlow switches in a ring, with one host attached to each switch."""

    def build(self, prefix="dc"):
        if not PREFIX_PATTERN.fullmatch(prefix):
            raise ValueError(
                "topology prefix must match {}".format(PREFIX_PATTERN.pattern)
            )

        switches = [
            self.addSwitch("{}-s{}".format(prefix, index), dpid=str(index))
            for index in range(1, 5)
        ]
        hosts = [
            self.addHost("{}-h{}".format(prefix, index), ip="10.0.0.{}/24".format(index))
            for index in range(1, 5)
        ]

        for switch, host in zip(switches, hosts):
            self.addLink(switch, host)

        self.addLink(switches[0], switches[1])
        self.addLink(switches[1], switches[2])
        self.addLink(switches[2], switches[3])
        self.addLink(switches[3], switches[0])


topos = {
    "mytopo": lambda prefix="dc": FourSwitchFourHostRingTopo(prefix=prefix),
}
