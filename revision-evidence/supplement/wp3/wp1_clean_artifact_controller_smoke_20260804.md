# WP1 Clean Extracted-Artifact Four-Controller Smoke

Date: 2026-08-04

## Scope

This record validates that a newly built source artifact can be verified,
extracted into a fresh directory, and used to drive a real Mininet/OpenFlow/REST
smoke against all four digest-checked controllers. It complements the clean
Ubuntu Decoder-only smoke. It does not claim that the controller images were
rebuilt from an empty host during this run.

## Inputs

- Executed source bundle: `revision/runs/clean-artifact-source-build-20260804-r4/artifact_source.zip`
- Executed archive SHA-256: `6482d0ceb53a979cb652aaf33b25c18637c0643ab248e7adfbc3fba0a4b4f5c0`
- Executed verified source inventory: 924 files
- Deterministic post-tracking candidates: `revision/runs/clean-artifact-source-build-20260804-r7/` and `r8/`
- Candidate archive SHA-256: `a7aba73594f515da4996e44fe66e7abc66601a7da676c1b8bd90abca0f970065`
- Candidate verified source inventory: 925 files; r7 and r8 archives and checksum manifests are byte-identical
- Launcher: `revision/scripts/run_clean_artifact_controller_smoke.sh`
- Completed evidence: `revision/runs/clean-artifact-controller-smoke-20260804-r3/`

The provisional package archive tested in r2 was older than the latest WP1
image-identity and Floodlight capability-gate fixes. It passed the controller
smokes, but it is not the current candidate source bundle. The r3 run uses the
rebuilt r4 bundle and is the authoritative evidence. The r1 run is explicitly
marked incomplete because its first launcher version failed during cleanup
after all controller summaries had passed.

After r3, tracking status was corrected and a narrow response-mapping sync tool
was added. Deterministic r7/r8 assembly differs from the executed r4 bundle only
in `normalize_provisional_tracking_20260804.py`,
`update_post_implementation_tracking_20260804.py`, and the new
`sync_response_comment_mapping_tracking.py`. Controller-stack, topology,
Mininet, REST, Decoder, and experiment-runtime files are unchanged, so a third
controller smoke is not attributed to untested runtime changes.

## Controller Boundary

The archived `check_stack.sh` passed before Mininet execution and matched the
running containers to these accepted image IDs:

- Ryu: `515a29e9f910e0c5c3eee32e659c0cab08fbb74f4df33ca7601bd85b6da3e43d`
- Floodlight: `0632dce48e444fda9b4c4ead4e1e8ec4669e48792e167ca433b5ee606174c67e`
- ONOS: `aa705ff67cc68c81a8c25e63bd4fd60ae3bb50696f3dc45b682423ba01addfc4`
- OpenDaylight: `d2d0f8724acc60f007ae9b4a61c37d5d0c4204138e31b773ab2d41649e26a745`

Floodlight meter and legacy static-entry dimensions remain explicitly
unobservable and are excluded by capability guards; supported switch, port,
link, host, flow, and group dimensions remain available.

## Result

| Controller | Connected | Ping reachability | REST JSON endpoints | Duration (s) |
|---|---:|---:|---|---:|
| Ryu | yes | 12/12 | switches, links, hosts | 18.119 |
| Floodlight | yes | 12/12 | switches, links, hosts | 18.865 |
| ONOS | yes | 12/12 | devices, links, hosts | 19.963 |
| OpenDaylight | yes | 12/12 | topology, inventory | 28.016 |

- Aggregate status: passed
- Launcher exit code: 0
- Extracted workspace removed after completion
- Top-level and per-controller checksum manifests: verified
- Controller stack remained healthy after the run

## Reproducibility Boundary

This closes the archive-to-real-four-controller standard-topology smoke at the
source, Mininet, OpenFlow-connectivity, and REST-observation levels. A full
clean-host campaign still requires the documented host bootstrap, image build
or pull, Mininet/OVS kernel prerequisites, credentials, and campaign runtime.
The run must not be described as a from-zero controller rebuild or as a full end-to-end campaign rerun.
