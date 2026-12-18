# WP3 Schema-v2 and WP5 DELAY Closure

Date: 2026-08-04

## Decoder schema-v2

The Decoder outcome implementation now maps adapter-specific details into a
finite diagnostic taxonomy while retaining the raw detail in a separate field.
Selection continues to depend only on the four-controller parse-status vector.

- All-success smoke: `revision/runs/smoke/decoder-schema-v2-all-success-20260804/`
- Mixed smoke: `revision/runs/smoke/decoder-schema-v2-mixed-20260804/`
- Both runs: two repeats, `schema_version=2`, expected predicate reproduced,
  normalized-vector SHA-256 recorded, and `exit_code.txt=0`.
- Mixed vector: Ryu `fail`; Floodlight, ONOS, and OpenDaylight `success` in both
  repeats.

A clean-environment replication was then created at
`revision/runs/clean-schema-v2-20260804/` with a new Python 3.8 virtual
environment installed from the pinned constraints and runtime/analysis
requirements. `pip check` passed. Its independent `all-success/` and `mixed/`
runs reproduce the same normalized-vector hashes as the first schema-v2 runs:

- all-success: `d9f23d3cc6183da19b62c9a0c4acd3174cd65e5fa2db4df8a064c6309822b171`;
- mixed: `429ee7e793c4ff3c949580249b3f13081741a763ada120bdc3e580e2901d556f`.

The clean run preserves `python-freeze.txt`, `pip-check.txt`, and a verified
top-level `SHA256SUMS` covering the requirements and both summaries.

The earlier 2026-07-19 smoke remains preserved as legacy tuple evidence but is
no longer cited as proof of the schema-v2 intermediate-output contract.

## DELAY safeguards

The isolated OpenFlow Proxy now enforces:

- integer DELAY values from 0 through 19 seconds;
- a 20-second timeout around action-list application;
- one DELAY action per normalized action list through the existing strategy
  normalization rule;
- at most eight in-flight DELAY actions shared across channels on one event
  loop;
- at most 16 DELAY starts in a sliding one-second window, with asynchronous
  waiting above the bound;
- a separate bounded 4,096-record observation queue with producer backpressure;
- sequential case execution, per-case queue/channel-state cleanup, and harness
  health checks before subsequent cases.

The DELAY concurrency/rate limiter is independent of the observation queue.
Unit tests cover cross-channel concurrency, sliding-window queuing, exception
release, event-loop reuse, and the 0/19-second boundaries.

These are test-harness controls. They do not turn DELAY into a production API
and do not establish external exploitability.

## Verification

Command:

```text
PYTHONPATH=$PWD/DiffController:$PWD/DiffController/generation:$PWD/DiffController/networkcontrol:$PWD \
revision/.venv/bin/python -m pytest DiffController/tests -q
```

Result: `128 passed` with no failures. Existing deprecation/escape warnings remain;
they do not affect the tested behavior.
