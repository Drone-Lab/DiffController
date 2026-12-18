# Baseline Manifests

Run the capture script from any directory:

```bash
revision/manifests/capture_baseline.sh
```

It creates an immutable, timestamped directory under `baseline/`. An optional
ASCII capture ID can be supplied as the only argument. Existing captures are
never overwritten. `baseline/INITIAL_CAPTURE` records the first capture and is
not changed by later runs.

Each capture records both nested repositories' commits and raw status output,
the EOL-insensitive DiffController check, PDF metadata, SHA-256 hashes for the
plan and intake files, hashes for paper materials, SHA-256 hashes of every
tracked working-tree file, and Git tree listings. Remote URLs are deliberately
excluded because they can contain credentials.

Verify a capture's own files with:

```bash
capture=$(cat revision/manifests/baseline/INITIAL_CAPTURE)
cd "revision/manifests/baseline/$capture"
sha256sum -c baseline_contents.sha256
```

Verify paper and intake files from the workspace root with:

```bash
capture=$(cat revision/manifests/baseline/INITIAL_CAPTURE)
sha256sum -c "revision/manifests/baseline/$capture/paper_materials.sha256"
sha256sum -c "revision/manifests/baseline/$capture/intake_materials.sha256"
```

The two `*.tracked-worktree.sha256` files can likewise verify exact repository
working-tree bytes immediately after a capture. They are expected to report
changes once revision work begins; use the recorded commit and Git tree files
to verify the preserved repository baseline after that point.
The complete artifact archive is available as `revision-evidence/reproducibility/artifact_source.zip` in the submission supplement. Its expected SHA-256 is recorded in `ARTIFACT_SOURCE_SHA256SUMS`; archive contents are inventoried in `artifact_source_inventory.txt`.
