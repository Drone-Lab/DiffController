# WP1 Clean Artifact-to-Decoder Smoke

Date: 2026-08-04

## Scope

This record validates a fresh artifact extraction and the core Decoder smoke;
it is not presented as a complete four-controller Mininet campaign. The host
launcher created a new Ubuntu 20.04 container from a digest-pinned image,
mounted only the regenerated artifact source ZIP and an empty output directory,
installed the declared runtime dependencies, and executed the archived Decoder
smoke against the archived PCAP and three Java Decoder JARs.

## Inputs

- Image: `ubuntu@sha256:8feb4d8ca5354def3d8fce243717141ce31e2c428701f6682bd2fafe15388214`
- Artifact ZIP: `revision/runs/clean-artifact-source-build-20260804-r3/artifact_source.zip`
- Artifact ZIP SHA-256: `79571e513fa946b595070ac4a231bb48935fad732e6bd9454055d4417821cd4b`
- Inventory: 893 source files; the independent artifact verifier passed.
- Launcher: `revision/scripts/run_clean_artifact_decoder_smoke.sh`

The first `r1` launcher attempt is retained as an invalid diagnostic because
its Docker invocation did not attach the here-document to standard input. The
launcher now uses `docker run -i` and requires both a zero exit record and a
passing schema-v2 summary on the host. Only `r2` is evidence.

## Clean Environment

- Ubuntu 20.04.6 LTS
- Python 3.8.10
- OpenJDK 1.8.0_452
- `pip check`: `No broken requirements found.`

## Result

- Run: `revision/runs/clean-artifact-decoder-smoke-ubuntu20-20260804-r2/`
- Status: passed
- Repeats: 2
- Expected and observed predicate: `all_success`
- Schema version: 2
- Normalized-vector SHA-256:
  `d9f23d3cc6183da19b62c9a0c4acd3174cd65e5fa2db4df8a064c6309822b171`
- The normalized-vector hash matches the prior schema-v2 all-success run.
- Run checksum manifest: 16/16 files verified.

This closes the archive-to-clean-Ubuntu-to-core-smoke reproducibility gate.
Full controller-stack experiments still require the documented Docker,
Mininet, OVS, controller credentials, and resource prerequisites.
