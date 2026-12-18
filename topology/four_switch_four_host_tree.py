"""Historical four-switch/four-host topology used by the 2023 experiments."""

import re

from mininet.topo import Topo


PREFIX_PATTERN = re.compile(r"^[a-z][a-z0-9]{0,5}$")


class FourSwitchFourHostTreeTopo(Topo):
    """Four switches in the preserved s1-s2, s1-s3, s3-s4 tree."""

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
        self.addLink(switches[0], switches[2])
        self.addLink(switches[2], switches[3])


topos = {
    "mytopo": lambda prefix="dc": FourSwitchFourHostTreeTopo(prefix=prefix),
}
