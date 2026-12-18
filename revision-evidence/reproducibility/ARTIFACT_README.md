# DiffController Revision Reproducibility Bundle

The default supplement includes `artifact_source.zip`, a checksum manifest,
and its sorted source inventory. The package assembler verifies every archived
file against that manifest. The archive contains the current revision
implementation and experiment infrastructure needed to reconstruct the core
WP1-WP5 workflows:

- the DiffController working source, fixed Decoder JARs, and Decoder PCAP;
- the manifest validator, experiment launcher, and resumable queue;
- pinned controller-stack Dockerfiles, Compose configuration, and source
  manifest;
- Ubuntu/Python bootstrap, prerequisite, run, analysis, and audit scripts;
- pinned Python requirement/constraint files, run manifests, and top-level
  queue definitions.

Excluded material includes Git object databases, editor settings, Python byte
code, transient logs, local `.env` credentials, raw multi-gigabyte run trees,
and confidential vendor-disclosure drafts. Aggregate results and canonical
run checksums are supplied separately in the WP3-WP5 supplement directories.

## Clean-host sequence

1. Extract `artifact_source.zip` at a workspace root on Ubuntu 20.04.
2. Review `revision/README.md` and run
   `revision/scripts/bootstrap_ubuntu20.sh`.
3. Re-login if Docker group membership changed, then run the environment
   capture and prerequisite checks documented in `revision/README.md`.
4. Build and validate the four-controller stack using
   `revision/controller_stack/README.md`.
5. Validate a frozen manifest with `revision/runner/manifest_loader.py`, then
   execute it through `revision/runner/run_experiment.py` or the resumable queue.

For a bounded clean-container check of artifact extraction and the archived
Decoder PCAP/JAR path, run from a Docker-capable host:

```bash
revision/scripts/run_clean_artifact_decoder_smoke.sh \
  path/to/artifact_source.zip path/to/new-output-directory
```

This command pins the resolved Ubuntu 20.04 image digest in its output and
records the container environment, dependency check, schema-v2 Decoder result,
and checksums. It is a core artifact smoke, not a substitute for the complete
four-controller Mininet workflow above.

After the host controller stack and Mininet/OVS prerequisites are available, a
second bounded check can verify a source archive and run its own archived
topology/smoke code sequentially against all four accepted controller images:

```bash
revision/scripts/run_clean_artifact_controller_smoke.sh \
  path/to/artifact_source.zip path/to/new-controller-smoke-output
```

This check records the immutable image IDs, OpenFlow connectivity, 12/12
standard-topology reachability, REST JSON observations, cleanup, and checksums.
It uses already built digest-checked controller images and therefore is not a
claim that the images were rebuilt from an empty host or that a full campaign
was rerun.

Controller credentials are inherited through environment-variable names in
the manifests and are not embedded in this archive. The historical baseline
commit remains `586bdb1d38967e50824c2979b2c5759f22141dfa`; the archive contains
the revision working source, including post-baseline correctness and
reproducibility changes.
