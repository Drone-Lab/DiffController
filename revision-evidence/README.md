# Revision Evidence

This directory contains the aggregate result files and environment records
that support the evaluation in the manuscript. It is organized as:

- `supplement/wp3/` — decoder-guidance and state-space summaries, including
  the per-seed values of Supplementary Table S1 and parser-coverage records.
- `supplement/wp4/` — baseline and probability-sensitivity summaries
  (Supplementary Tables S2–S3).
- `supplement/wp5/` — proxy overhead, bounded-load, input-validity, and
  topology-sensitivity summaries.
- `cnvd/` — screenshots and index of the 12 CNVD records.
- `reproducibility/` — controller-stack build files, host/Python manifests,
  checksum manifests, and the description of the source archive.

Raw per-run traces and controller-state snapshots are omitted because of
their size. The files here are the aggregate results; the checksum manifests
identify the archived source and environment used for each analysis.
`DifferenceStrategies/differences_strategy.txt` in the repository root lists
the 847 strategies that produced the reported differential cases.
