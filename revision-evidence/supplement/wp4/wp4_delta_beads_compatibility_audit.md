# WP4 DELTA/BEADS Compatibility Audit

Date: 2026-07-19

Scope: static compatibility check for original DELTA and BEADS artifacts before
deciding whether they can be used as fair, equivalent baselines for the revised
DiffController evaluation. No controller experiment was started by this audit.

## Retrieved Sources

- BEADS repository: `https://github.com/samueljero/BEADS.git`
  - Local path: `revision/external_tools/BEADS`
  - Retrieved commit: `2cf78b8d375ccb250da175b3031fd29cb0cb2b92`
- ONF DELTA pointer repository: `https://github.com/opennetworkingfoundation/delta.git`
  - Local path: `revision/external_tools/ONF_delta`
  - Retrieved commit: `58255473d9223abeb6277944018f742eabbb8cd9`
  - Its README points users to `https://github.com/seungsoo-lee/DELTA`.
- Maintainer DELTA repository: `https://github.com/seungsoo-lee/DELTA.git`
  - `git ls-remote` succeeded. HEAD at audit time was
    `f17c41af67c7204d908e87a72c0fed84bfc1e917`.
  - A shallow clone was attempted but did not complete after more than two
    minutes, so it was interrupted. This is recorded as an incomplete retrieval,
    not as a build failure.
  - A second shallow-clone attempt on 2026-07-19 also timed out after 240
    seconds with return code 124 and left no usable local `DELTA` checkout.
    This remains an incomplete retrieval result, not a controller experiment
    and not evidence of runtime behavior.

## BEADS Compatibility Findings

The BEADS README states that building/running BEADS requires Python 2.7, Qemu
tested with 1.7.0/2.3.0, limited sudo access to legacy `tunctl`, `ifconfig`, and
`brctl` commands, downloaded controller VMs, and `make` for its OpenFlow proxy
and VeriFlow components.

The checked BEADS configuration files are single-controller VM configurations:

- `config/config.pox.py`: POX, controller port 6633, Ubuntu 14.04 VM base.
- `config/config.ryu.py`: Ryu, controller port 6633, Ubuntu 14.04 VM base.
- `config/config.floodlight.py`: Floodlight, controller port 6653, Ubuntu 14.04
  VM base.
- `config/config.onos.py`: ONOS, controller port 6633, Ubuntu 14.04 VM base.

The top-level execution path is a Python 2 script (`run.py`) that starts VMs,
connects to a Python 2 coordinator (`coordinator/coordinator.py`), and executes
tests through a C++ switch proxy. The current DiffController revision harness is
a pinned Python 3.8/Docker/Mininet/OVS setup that runs four controllers
serially through the same regenerated two-switch/four-host OpenFlow 1.3
experiment contract.

Additional non-executing checks on 2026-07-19 confirmed that `python2` is
available on the revision host, but `qemu-system-x86_64` is not installed. A
dry-run `make -n` shows that the BEADS top-level build would create `logs`, run
`make` in `veriflow/VeriFlow`, and run `make` in `switch_proxy/`. This was not
promoted to a real build/run during the active WP4 queue because BEADS also
requires downloaded controller VMs and legacy Qemu/tap/bridge setup, which is
not equivalent to the revised Docker/Mininet four-controller harness and would
risk interfering with the running controlled experiments.

## DELTA Compatibility Findings

The ONF DELTA repository retrieved locally is only a redirect README, not a
buildable artifact. The maintainer repository is reachable by `git ls-remote`,
but repeated shallow-clone attempts did not complete during the audit windows.
No fair DELTA run can be claimed from the evidence available now.

## Paper-Facing Boundary

These checks do not support a direct superiority claim against original DELTA or
BEADS under the revised experiment contract. The fair, evidence-backed WP4
comparison should therefore prioritize the controlled in-harness baselines that
share the same controller stack, topology, seeds, budget, and metrics:

- full DiffController / no-Decoder paired WP3 runs,
- WP4 no-GA baseline,
- WP4 random-mutation baseline,
- WP4 probability-sensitivity configurations.

Original DELTA/BEADS should be discussed as related tools and as external
compatibility-limited baselines unless a later build/run attempt produces
matched evidence under an equivalent controller subset, OpenFlow version,
hardware, time/strategy budget, and metric definition.
