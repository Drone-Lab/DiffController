# WP4 Final Freeze and Discussion Report

- Freeze reviewed: `2026-07-22`
- Manuscript integration: intentionally not performed; user discussion gate is active.
- Primary analysis: original r1 intent-to-run population under the declared
  wall-clock envelope (`r1-wall-clock`, 80/80 rows).
- Sensitivity analysis: complete 60-case runs only (`strict60`, 72/80 rows).
- Retry role: engineering robustness evidence only; r2-r4 do not replace r1.

## Completion and integrity evidence

- Controlled baselines: 20/20 completed.
- Probability sensitivity r1: 52/60 completed at 60 cases; 8/60 reached the
  2520-second launcher guard after 50 cases and are conservatively labeled
  `launcher_timeout_at_wall_clock_envelope`.
- Retrying those eight rows in r2, r3, and r4 recovered 0/8 in every round.
  All 24 retry attempts repeated return code 124 near 2520 seconds and 50
  cases. This supports a reproducible budget/generation interaction rather
  than a transient host failure.
- The dual finalizer produced 72/80 strict-completer rows and 80/80 r1
  wall-clock rows.
- A fresh rerun of both analyzer modes reproduced the six frozen
  Markdown/CSV/JSON outputs byte-for-byte.
- Independent `sha256sum -c` verification passed for all 84 WP4 sensitivity
  run directories (60 r1 plus 24 retries).
- No WP4 experiment or controller process was running at this review.

Frozen output SHA-256 values:

The same entries are stored as a machine-checkable manifest at
`revision/manifests/wp4_final_analysis_sha256_20260722.txt`.

| Artifact | SHA-256 |
|---|---|
| `wp4_baseline_sensitivity_summary.md` | `8a3c68df56226ff5a214c52742aea02094b2557f5ad36d8e26821f4c110a50e0` |
| `wp4_baseline_sensitivity_summary.csv` | `0135260a3a633b46ccabaf4a3676464a4a5c16550f98ebd1fb076e662b610231` |
| `wp4_baseline_sensitivity_summary.json` | `138a29502304bc286cc94dfcc41df82e66c3fdf64ea59a7be6be99b95e3fec02` |
| `wp4_baseline_sensitivity_r1_wall_clock_summary.md` | `a7325f862d0648baf367ef4de3a2ebb019c85b6a630f7ee5115152e773cf4ea4` |
| `wp4_baseline_sensitivity_r1_wall_clock_summary.csv` | `d59b1be801e6c4217a2a487d58c955457bafdc36fc71cefb001d98927e8f4dab` |
| `wp4_baseline_sensitivity_r1_wall_clock_summary.json` | `28110737aa8493cde38691f3049c7dcc214d13efecaf4fd2aa24407d6b72fcef` |

## Primary r1 wall-clock results

Every value below compares the WP4 configuration with the same-seed default
full DiffController run. Counts are candidate differential signals and
state-delta proxies, not confirmed vulnerabilities.

| Configuration | Completion | Differential mean default/WP4; delta [95% CI] | State-signature mean default/WP4; delta [95% CI] | Differential/case | Differential/hour | RMST default/WP4 s |
|---|---:|---|---|---:|---:|---:|
| No GA | 10/10 | 15.3/7.4; -7.9 [-10.8, -5.2] | 15.5/7.8; -7.7 [-9.5, -5.7] | 0.255/0.123 | 34.77/17.27 | 89.2/202.7 |
| Random mutation | 10/10 | 15.3/5.7; -9.6 [-12.1, -7.0] | 15.5/6.8; -8.7 [-10.7, -6.6] | 0.255/0.095 | 34.77/12.92 | 89.2/310.8 |
| Add/delete 50/50 | 8/10 full; 10/10 r1 | 15.3/5.7; -9.6 [-13.0, -6.1] | 15.5/7.4; -8.1 [-10.4, -5.7] | 0.255/0.099 | 34.77/11.70 | 89.2/361.2 |
| Add/delete 20/80 | 9/10 full; 10/10 r1 | 15.3/6.8; -8.5 [-12.0, -5.0] | 15.5/7.7; -7.8 [-10.2, -5.1] | 0.255/0.115 | 34.77/15.13 | 89.2/258.1 |
| Crossover/mutation 20/80 | 9/10 full; 10/10 r1 | 15.3/6.2; -9.1 [-12.5, -5.6] | 15.5/6.9; -8.6 [-11.2, -6.1] | 0.255/0.106 | 34.77/12.62 | 89.2/322.5 |
| Crossover/mutation 80/20 | 10/10 | 15.3/8.3; -7.0 [-10.6, -2.7] | 15.5/9.0; -6.5 [-9.4, -3.5] | 0.255/0.138 | 34.77/19.21 | 89.2/219.8 |
| Action-list/individual 80/20 | 7/10 full; 10/10 r1 | 15.3/6.1; -9.2 [-12.5, -5.7] | 15.5/7.4; -8.1 [-10.5, -5.6] | 0.255/0.108 | 34.77/11.85 | 89.2/275.1 |
| Action-list/individual 20/80 | 9/10 full; 10/10 r1 | 15.3/6.5; -8.8 [-12.3, -5.0] | 15.5/7.7; -7.8 [-10.5, -5.1] | 0.255/0.111 | 34.77/13.83 | 89.2/262.0 |

All ten runs in every r1 configuration observed a first differential event.
The larger WP4 RMST values therefore mean slower first candidate discovery,
not an artifact from dropping event-free runs.

## Statistical interpretation

- The paired bootstrap intervals for differential counts and unique state
  signatures are below zero for every alternative configuration.
- The unadjusted paired Wilcoxon tests are small for many comparisons, but the
  analyzer applies a single Holm correction across the configured family of
  configuration/metric tests. The resulting Holm-adjusted p-values for the
  headline differential/state metrics are approximately 0.15-0.19 in the r1
  analysis and do not cross 0.05.
- The percentile bootstrap confidence intervals are not multiplicity-adjusted;
  therefore their exclusion of zero is not inconsistent with Holm-adjusted
  p-values above 0.05 and must not be presented as an adjusted-significance
  result.
- Therefore the defensible statement is an observed, directionally consistent
  advantage for the default full configuration under these bounded runs. The
  paper must not claim multiplicity-adjusted statistical significance,
  theoretical optimality, or universal superiority.
- The default manuscript probabilities are best described as heuristics that
  performed better than the tested one-factor alternatives on candidate-signal
  and state-diversity proxies in this experiment.

## Validity and efficiency trade-off

- Several sensitivity alternatives increased the Decoder all-success
  parse-validity proxy while reducing candidate-signal yield. In the r1
  analysis, delete-heavy and individual-heavy configurations reached about
  0.619 and 0.616 parse validity versus 0.491 for the default, while their
  differential rates fell to 15.13/hour and 13.83/hour versus 34.77/hour.
- The crossover-heavy alternative was the closest tested alternative on
  candidate yield (8.3 differential cases, 9.0 state signatures, and
  19.21 differential cases/hour), but remained below the default on all three
  proxies.
- No-GA and random-mutation baselines lacked Decoder-vector instrumentation,
  so parse validity is `NA`, not zero.
- Confirmed-vulnerability yield is not estimated in WP4 because candidate confirmation is outside the scope of these measurements.

## Timeout distribution

The eight r1 launcher-envelope outcomes were distributed as follows:

| Configuration | r1 launcher-envelope rows |
|---|---:|
| Action-list heavy | 3/10 |
| Add/delete balanced | 2/10 |
| Add/delete deletion-heavy | 1/10 |
| Crossover light | 1/10 |
| Individual heavy | 1/10 |
| Crossover heavy | 0/10 |

The manuscript should report this completion behavior as part of the result,
not discard it and not treat retry attempts as new independent observations.

## Recommended manuscript position for discussion

1. Use the r1 wall-clock population as the primary probability-sensitivity
   analysis and the strict60 table as a completer-only sensitivity check.
2. State that full DiffController produced more candidate differential signals
   and state signatures than the matched no-GA and random baselines.
3. State that the default heuristic probabilities outperformed the tested
   one-factor alternatives on candidate-signal/state-diversity proxies, while
   some alternatives increased parse validity.
4. Report the Holm-adjusted non-significance and avoid `optimal`, `proven`,
   `confirmed vulnerability yield`, or unmatched DELTA/BEADS superiority.
5. Treat DELTA and BEADS as compatibility-limited original-tool baselines;
   rely on the matched in-harness controls for quantitative comparison.
6. Wrap every later visible manuscript addition in `\cx{...}` until the final
   black-text submission gate.
