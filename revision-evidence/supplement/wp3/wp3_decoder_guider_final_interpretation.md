# WP3 Decoder Guider Population and 30-Completer Interpretation

Generated after postprocessing seed 9435. This note freezes the paper-facing
interpretation for the prespecified seed population and the conditional set of
30 completed pairs. It does not classify any differential signal as a
vulnerability.

## Prespecified population and sensitivity set

- Prespecified population: seeds 9401--9430. Full completed 25/30; no-Decoder
  completed 30/30.
- Primary time-to-first and completion evidence:
  `revision/findings/wp3_itt_time_to_first_km_rmst.md`.
- Conditional 30-completer sensitivity set: the 25 completed original pairs
  plus later replacement seeds 9431--9435.

- Included seeds: 9401, 9402, 9403, 9404, 9405, 9406, 9407, 9408, 9409, 9410,
  9411, 9412, 9413, 9414, 9415, 9417, 9418, 9419, 9420, 9421, 9422, 9425,
  9426, 9429, 9430, 9431, 9432, 9433, 9434, and 9435.
- Experimental unit: one completed full Decoder-Guider run paired with one
  completed no-Decoder run for the same seed.
- Budget per run: 60 executed strategies.
- Primary statistics:
  `revision/findings/wp3_formal_completed_pairs_final_analysis.md` and
  `revision/statistics/wp3_formal_completed_pairs_final_analysis.csv`.
- Completed-pair table:
  `revision/statistics/wp3_formal_completed_pairs_summary.csv`.
- State-space/path-proxy table:
  `revision/findings/wp3_state_space_details_completed_runs.md`.
- Decoder parse-validity proxy:
  `revision/findings/wp5_decoder_input_validity_proxy_completed_full_runs.md`.

## Original incomplete runs

Seeds 9416, 9423, 9424, 9427, and 9428 remain in the prespecified completion
and time-to-first population, but are excluded from conditional complete-pair
count, state-space, and completed-run cost statistics because their full
Decoder-Guider halves did not complete the same 60-strategy budget as their
no-Decoder controls. They are also retained as diagnostic runtime/cost
evidence. The rule is recorded in the analysis record.

## Results

Within the conditional 30-completer population, the full Decoder-Guider
configuration produced more unique controller-state delta signatures than the
no-Decoder configuration:

- Full mean: 12.63 unique state-delta signatures per run.
- No-Decoder mean: 11.03 unique state-delta signatures per run.
- Paired mean delta: +1.60 signatures.
- 95% paired bootstrap CI: +0.87 to +2.37.
- Wilcoxon p: 0.000373; Holm-adjusted p: 0.00261.
- Paired rank-biserial effect: 0.78.

The differential-case and state-delta-case counts show positive paired deltas,
but they should be described conservatively because the Holm-adjusted p-values
are above 0.05:

- Differential cases: full mean 11.27, no-Decoder mean 10.00, paired mean
  delta +1.27, 95% CI +0.37 to +2.17, Holm p 0.0958.
- State-delta cases: full mean 13.83, no-Decoder mean 12.63, paired mean delta
  +1.20, 95% CI +0.37 to +2.10, Holm p 0.0958.

Decoder Guider did not materially improve time to first differential signal in
the original 30-seed population:

- Full RMST: 135.53 seconds.
- No-Decoder RMST: 134.03 seconds.
- RMST delta: +1.50 seconds.
- All 30 arms in both configurations observed the event by tau=457 seconds.

The conditional 30-completer sensitivity gives an RMST delta of +4.17 seconds;
the all-35 descriptive population gives +1.34 seconds.

Decoder Guider consistently increased runtime cost:

- Full mean duration: 1642.04 seconds per run.
- No-Decoder mean duration: 1567.75 seconds per run.
- Paired mean duration delta: +74.29 seconds.
- 95% CI: +67.55 to +81.85 seconds.
- Holm p: 1.49e-08.

## Decoder parse-validity proxy

Across the 30 completed full Decoder-Guider runs, the Decoder-side proxy
contains 14,553 Decoder-candidate records:

- All four Decoder adapters parsed successfully: 7,152 records (49.14%).
- At least one Decoder adapter parsed successfully: 14,035 records (96.44%).
- Mixed success/fail Decoder vectors: 6,883 records (47.30%).
- All four Decoder adapters failed: 518 records (3.56%).

This is an input-validity proxy for Decoder-candidate records only. It is not a
complete controller-harness validity rate and is not a false-positive rate.

## Required wording boundary

Use this interpretation:

- Among runs that complete both arms, Decoder Guider increases the diversity of
  controller-state observations under the state-delta-signature proxy. The
  25/30 versus 30/30 completion difference prevents an unconditional claim.
- The observed improvement in differential-case and state-delta-case counts is
  positive but should not be called statistically significant after Holm
  correction.
- Decoder Guider adds measurable runtime overhead.
- The evidence supports candidate differential-signal discovery and exploration
  efficiency discussion only; it does not confirm vulnerabilities or 0-day
  findings.

Avoid these unsupported statements:

- Do not claim that Decoder Guider significantly increases confirmed
  vulnerabilities.
- Do not claim that Decoder Guider significantly reduces time to first
  differential signal.
- Do not treat branch-transition or state-signature diversity as literal code
  path coverage.
