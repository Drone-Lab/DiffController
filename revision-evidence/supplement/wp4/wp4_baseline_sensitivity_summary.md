# WP4 Baseline and Sensitivity Analysis

This analysis compares WP4 baseline and probability-sensitivity runs
against the same-seed WP3 full DiffController runs under the standard
two-switch/four-host topology. Metrics are candidate differential-signal
and state-delta proxies, not confirmed vulnerability counts.

- Inclusion policy: `strict60`
- Wall-clock budget: 2400.000 seconds
- Planned configuration/seed rows: 80

## Configuration aggregates

| Configuration | Completed pairs | Diff mean default/WP4 | Diff delta | State-signature mean default/WP4 | State-signature delta | Duration delta s |
|---|---:|---:|---:|---:|---:|---:|
| baseline-noga | 10/10 | 15.300/7.400 | -7.900 | 15.500/7.800 | -7.700 | -51.313 |
| baseline-random-mutation | 10/10 | 15.300/5.700 | -9.600 | 15.500/6.800 | -8.700 | -4.273 |
| sensitivity-action-list-heavy | 7/10 | 14.571/6.143 | -8.429 | 15.143/7.286 | -7.857 | 72.723 |
| sensitivity-adddelete-balanced | 8/10 | 14.875/5.625 | -9.250 | 15.125/7.250 | -7.875 | 27.093 |
| sensitivity-adddelete-delete-heavy | 9/10 | 14.889/7.000 | -7.889 | 15.444/7.889 | -7.556 | -19.910 |
| sensitivity-crossover-heavy | 10/10 | 15.300/8.300 | -7.000 | 15.500/9.000 | -6.500 | -35.145 |
| sensitivity-crossover-light | 9/10 | 14.889/6.000 | -8.889 | 15.444/6.778 | -8.667 | 99.358 |
| sensitivity-individual-heavy | 9/10 | 14.889/6.333 | -8.556 | 15.444/7.778 | -7.667 | 28.655 |

## Budget-normalized proxies

These normalized measures accompany the raw counts because a
wall-clock-budget-exhausted run may execute fewer than 60 cases.

| Configuration | Differential/case default/WP4 | Delta [95% CI] | State signatures/case default/WP4 | Delta [95% CI] | Differential/hour default/WP4 | Cost/strategy delta s |
|---|---:|---:|---:|---:|---:|---:|
| baseline-noga | 0.255/0.123 | -0.132 [-0.180, -0.087] | 0.258/0.130 | -0.128 [-0.158, -0.093] | 34.774/17.272 | -0.855 |
| baseline-random-mutation | 0.255/0.095 | -0.160 [-0.202, -0.117] | 0.258/0.113 | -0.145 [-0.178, -0.110] | 34.774/12.922 | -0.071 |
| sensitivity-action-list-heavy | 0.243/0.102 | -0.140 [-0.193, -0.083] | 0.252/0.121 | -0.131 [-0.176, -0.083] | 33.075/13.250 | 1.212 |
| sensitivity-adddelete-balanced | 0.248/0.094 | -0.154 [-0.215, -0.087] | 0.252/0.121 | -0.131 [-0.179, -0.083] | 33.802/12.477 | 0.452 |
| sensitivity-adddelete-delete-heavy | 0.248/0.117 | -0.131 [-0.194, -0.072] | 0.257/0.131 | -0.126 [-0.170, -0.078] | 33.854/16.016 | -0.332 |
| sensitivity-crossover-heavy | 0.255/0.138 | -0.117 [-0.177, -0.045] | 0.258/0.150 | -0.108 [-0.157, -0.058] | 34.774/19.206 | -0.586 |
| sensitivity-crossover-light | 0.248/0.100 | -0.148 [-0.211, -0.083] | 0.257/0.113 | -0.144 [-0.193, -0.096] | 33.854/12.750 | 1.656 |
| sensitivity-individual-heavy | 0.248/0.106 | -0.143 [-0.206, -0.076] | 0.257/0.130 | -0.128 [-0.178, -0.080] | 33.854/14.095 | 0.478 |

## Valid-input and time-to-finding proxies

The parse-validity proxy is the fraction of Decoder records whose
four-controller status vector is all-success. Time to first
differential signal uses restricted mean survival time (RMST) so
runs without an event remain right-censored rather than discarded.
`NA` denotes a configuration/run without Decoder-vector records;
it is not interpreted as a zero valid-input proportion.

| Configuration | Parse-validity default/WP4 | Paired delta [95% CI] | Time events default/WP4 | RMST default/WP4 s | RMST delta s [95% CI] |
|---|---:|---:|---:|---:|---:|
| baseline-noga | 0.491/NA | NA [NA, NA] | 10/10 | 89.200/202.700 | 113.500 [67.200, 187.700] |
| baseline-random-mutation | 0.491/NA | NA [NA, NA] | 10/10 | 89.200/310.800 | 221.600 [115.800, 347.100] |
| sensitivity-action-list-heavy | 0.501/0.482 | -0.019 [-0.055, 0.024] | 7/7 | 84.000/215.143 | 131.143 [103.286, 186.571] |
| sensitivity-adddelete-balanced | 0.474/0.544 | 0.070 [0.030, 0.110] | 8/8 | 93.625/336.875 | 243.250 [162.875, 319.762] |
| sensitivity-adddelete-delete-heavy | 0.493/0.610 | 0.117 [0.087, 0.145] | 9/9 | 91.222/267.333 | 176.111 [95.222, 268.667] |
| sensitivity-crossover-heavy | 0.491/0.583 | 0.092 [0.044, 0.140] | 10/10 | 89.200/219.800 | 130.600 [67.800, 204.400] |
| sensitivity-crossover-light | 0.493/0.525 | 0.032 [0.001, 0.062] | 9/9 | 91.222/307.444 | 216.222 [142.889, 291.353] |
| sensitivity-individual-heavy | 0.493/0.613 | 0.119 [0.091, 0.152] | 9/9 | 91.222/271.667 | 180.444 [124.222, 257.667] |

Confirmed-vulnerability yield is not computed from these automated
WP4 runs ; candidate confirmation is outside the scope of these measurements.

## Paired inference

Bootstrap intervals are percentile 95% confidence intervals for
the paired mean delta (WP4 configuration minus same-seed default).
Wilcoxon p-values are two-sided and Holm-adjusted across all
configuration/metric tests in this analysis.

| Configuration | Differential delta [95% CI] | Differential Holm p | State-signature delta [95% CI] | State-signature Holm p | Duration delta s [95% CI] | Duration Holm p |
|---|---:|---:|---:|---:|---:|---:|
| baseline-noga | -7.900 [-10.800, -5.200] | 0.152 | -7.700 [-9.500, -5.700] | 0.152 | -51.313 [-70.395, -32.479] | 0.152 |
| baseline-random-mutation | -9.600 [-12.100, -7.000] | 0.152 | -8.700 [-10.700, -6.600] | 0.152 | -4.273 [-20.223, 13.184] | 1.000 |
| sensitivity-action-list-heavy | -8.429 [-11.571, -5.000] | 0.453 | -7.857 [-10.571, -5.143] | 0.453 | 72.723 [51.566, 96.498] | 0.453 |
| sensitivity-adddelete-balanced | -9.250 [-13.000, -5.250] | 0.453 | -7.875 [-10.625, -5.000] | 0.391 | 27.093 [7.879, 47.987] | 0.453 |
| sensitivity-adddelete-delete-heavy | -7.889 [-11.556, -4.222] | 0.391 | -7.556 [-10.222, -4.667] | 0.391 | -19.910 [-36.641, -1.961] | 0.773 |
| sensitivity-crossover-heavy | -7.000 [-10.600, -2.700] | 0.424 | -6.500 [-9.400, -3.500] | 0.391 | -35.145 [-55.813, -13.990] | 0.453 |
| sensitivity-crossover-light | -8.889 [-12.667, -5.000] | 0.391 | -8.667 [-11.556, -5.889] | 0.250 | 99.358 [77.770, 122.850] | 0.250 |
| sensitivity-individual-heavy | -8.556 [-12.556, -4.444] | 0.391 | -7.667 [-10.667, -4.667] | 0.250 | 28.655 [13.661, 41.134] | 0.453 |

## Per-run status

| Seed | Configuration | Default run | WP4 run | Status | Cases default/WP4 | Diff delta | State-signature delta | Duration delta s |
|---:|---|---|---|---|---:|---:|---:|---:|
| 9401 | baseline-noga | `wp3-formal-full-seed-9401-r2` | `wp4-baseline-noga-seed-9401-r1` | completed/completed | 60.000/60.000 | -6.000 | -10.000 | -54.446 |
| 9401 | baseline-random-mutation | `wp3-formal-full-seed-9401-r2` | `wp4-baseline-random-mutation-seed-9401-r1` | completed/completed | 60.000/60.000 | -12.000 | -14.000 | -18.326 |
| 9401 | sensitivity-adddelete-balanced | `wp3-formal-full-seed-9401-r2` | `wp4-sensitivity-adddelete-balanced-seed-9401-r1` | completed/completed | 60.000/60.000 | -9.000 | -10.000 | 66.437 |
| 9401 | sensitivity-adddelete-delete-heavy | `wp3-formal-full-seed-9401-r2` | `wp4-sensitivity-adddelete-delete-heavy-seed-9401-r1` | completed/completed | 60.000/60.000 | -10.000 | -12.000 | -19.518 |
| 9401 | sensitivity-crossover-light | `wp3-formal-full-seed-9401-r2` | `wp4-sensitivity-crossover-light-seed-9401-r1` | completed/completed | 60.000/60.000 | -10.000 | -11.000 | 92.691 |
| 9401 | sensitivity-crossover-heavy | `wp3-formal-full-seed-9401-r2` | `wp4-sensitivity-crossover-heavy-seed-9401-r1` | completed/completed | 60.000/60.000 | -12.000 | -12.000 | -37.127 |
| 9401 | sensitivity-action-list-heavy | `wp3-formal-full-seed-9401-r2` | `wp4-sensitivity-action-list-heavy-seed-9401-r1` | completed/completed | 60.000/60.000 | -10.000 | -10.000 | 69.467 |
| 9401 | sensitivity-individual-heavy | `wp3-formal-full-seed-9401-r2` | `wp4-sensitivity-individual-heavy-seed-9401-r1` | completed/completed | 60.000/60.000 | -15.000 | -15.000 | 30.058 |
| 9402 | baseline-noga | `wp3-formal-full-seed-9402-r1` | `wp4-baseline-noga-seed-9402-r1` | completed/completed | 60.000/60.000 | -10.000 | -9.000 | -41.772 |
| 9402 | baseline-random-mutation | `wp3-formal-full-seed-9402-r1` | `wp4-baseline-random-mutation-seed-9402-r1` | completed/completed | 60.000/60.000 | -10.000 | -10.000 | 2.647 |
| 9402 | sensitivity-adddelete-balanced | `wp3-formal-full-seed-9402-r1` | `wp4-sensitivity-adddelete-balanced-seed-9402-r1` | completed/completed | 60.000/60.000 | -16.000 | -13.000 | 28.785 |
| 9402 | sensitivity-adddelete-delete-heavy | `wp3-formal-full-seed-9402-r1` | `wp4-sensitivity-adddelete-delete-heavy-seed-9402-r1` | completed/completed | 60.000/60.000 | -6.000 | -8.000 | -17.884 |
| 9402 | sensitivity-crossover-light | `wp3-formal-full-seed-9402-r1` | `wp4-sensitivity-crossover-light-seed-9402-r1` | completed/completed | 60.000/60.000 | -14.000 | -9.000 | 106.609 |
| 9402 | sensitivity-crossover-heavy | `wp3-formal-full-seed-9402-r1` | `wp4-sensitivity-crossover-heavy-seed-9402-r1` | completed/completed | 60.000/60.000 | -13.000 | -11.000 | -19.670 |
| 9402 | sensitivity-action-list-heavy | `wp3-formal-full-seed-9402-r1` | `wp4-sensitivity-action-list-heavy-seed-9402-r1` | completed/completed | 60.000/60.000 | -13.000 | -9.000 | 67.511 |
| 9402 | sensitivity-individual-heavy | `wp3-formal-full-seed-9402-r1` | `wp4-sensitivity-individual-heavy-seed-9402-r1` | completed/completed | 60.000/60.000 | -13.000 | -10.000 | 50.474 |
| 9403 | baseline-noga | `wp3-formal-full-seed-9403-r1` | `wp4-baseline-noga-seed-9403-r1` | completed/completed | 60.000/60.000 | -14.000 | -10.000 | -44.459 |
| 9403 | baseline-random-mutation | `wp3-formal-full-seed-9403-r1` | `wp4-baseline-random-mutation-seed-9403-r1` | completed/completed | 60.000/60.000 | -12.000 | -7.000 | 0.185 |
| 9403 | sensitivity-adddelete-balanced | `wp3-formal-full-seed-9403-r1` | `wp4-sensitivity-adddelete-balanced-seed-9403-r1` | completed/completed | 60.000/60.000 | -12.000 | -8.000 | 24.781 |
| 9403 | sensitivity-adddelete-delete-heavy | `wp3-formal-full-seed-9403-r1` | `wp4-sensitivity-adddelete-delete-heavy-seed-9403-r4` | completed/failed | 60.000/50.000 | -11.000 | -8.000 | 931.742 |
| 9403 | sensitivity-crossover-light | `wp3-formal-full-seed-9403-r1` | `wp4-sensitivity-crossover-light-seed-9403-r4` | completed/failed | 60.000/50.000 | -13.000 | -8.000 | 931.826 |
| 9403 | sensitivity-crossover-heavy | `wp3-formal-full-seed-9403-r1` | `wp4-sensitivity-crossover-heavy-seed-9403-r1` | completed/completed | 60.000/60.000 | -8.000 | -5.000 | -22.017 |
| 9403 | sensitivity-action-list-heavy | `wp3-formal-full-seed-9403-r1` | `wp4-sensitivity-action-list-heavy-seed-9403-r4` | completed/failed | 60.000/50.000 | -14.000 | -11.000 | 931.786 |
| 9403 | sensitivity-individual-heavy | `wp3-formal-full-seed-9403-r1` | `wp4-sensitivity-individual-heavy-seed-9403-r4` | completed/failed | 60.000/50.000 | -12.000 | -8.000 | 931.758 |
| 9404 | baseline-noga | `wp3-formal-full-seed-9404-r1` | `wp4-baseline-noga-seed-9404-r1` | completed/completed | 60.000/60.000 | -16.000 | -11.000 | -13.461 |
| 9404 | baseline-random-mutation | `wp3-formal-full-seed-9404-r1` | `wp4-baseline-random-mutation-seed-9404-r1` | completed/completed | 60.000/60.000 | -14.000 | -11.000 | 18.187 |
| 9404 | sensitivity-adddelete-balanced | `wp3-formal-full-seed-9404-r1` | `wp4-sensitivity-adddelete-balanced-seed-9404-r4` | completed/failed | 60.000/50.000 | -16.000 | -13.000 | 961.802 |
| 9404 | sensitivity-adddelete-delete-heavy | `wp3-formal-full-seed-9404-r1` | `wp4-sensitivity-adddelete-delete-heavy-seed-9404-r1` | completed/completed | 60.000/60.000 | -16.000 | -13.000 | 24.804 |
| 9404 | sensitivity-crossover-light | `wp3-formal-full-seed-9404-r1` | `wp4-sensitivity-crossover-light-seed-9404-r1` | completed/completed | 60.000/60.000 | -16.000 | -13.000 | 150.370 |
| 9404 | sensitivity-crossover-heavy | `wp3-formal-full-seed-9404-r1` | `wp4-sensitivity-crossover-heavy-seed-9404-r1` | completed/completed | 60.000/60.000 | -13.000 | -10.000 | 3.759 |
| 9404 | sensitivity-action-list-heavy | `wp3-formal-full-seed-9404-r1` | `wp4-sensitivity-action-list-heavy-seed-9404-r4` | completed/failed | 60.000/50.000 | -16.000 | -12.000 | 961.733 |
| 9404 | sensitivity-individual-heavy | `wp3-formal-full-seed-9404-r1` | `wp4-sensitivity-individual-heavy-seed-9404-r1` | completed/completed | 60.000/60.000 | -15.000 | -12.000 | 48.880 |
| 9405 | baseline-noga | `wp3-formal-full-seed-9405-r1` | `wp4-baseline-noga-seed-9405-r1` | completed/completed | 60.000/60.000 | -10.000 | -8.000 | -0.167 |
| 9405 | baseline-random-mutation | `wp3-formal-full-seed-9405-r1` | `wp4-baseline-random-mutation-seed-9405-r1` | completed/completed | 60.000/60.000 | -16.000 | -12.000 | 53.464 |
| 9405 | sensitivity-adddelete-balanced | `wp3-formal-full-seed-9405-r1` | `wp4-sensitivity-adddelete-balanced-seed-9405-r1` | completed/completed | 60.000/60.000 | -14.000 | -10.000 | 77.418 |
| 9405 | sensitivity-adddelete-delete-heavy | `wp3-formal-full-seed-9405-r1` | `wp4-sensitivity-adddelete-delete-heavy-seed-9405-r1` | completed/completed | 60.000/60.000 | -15.000 | -10.000 | 21.585 |
| 9405 | sensitivity-crossover-light | `wp3-formal-full-seed-9405-r1` | `wp4-sensitivity-crossover-light-seed-9405-r1` | completed/completed | 60.000/60.000 | -13.000 | -12.000 | 160.062 |
| 9405 | sensitivity-crossover-heavy | `wp3-formal-full-seed-9405-r1` | `wp4-sensitivity-crossover-heavy-seed-9405-r1` | completed/completed | 60.000/60.000 | -10.000 | -7.000 | 24.485 |
| 9405 | sensitivity-action-list-heavy | `wp3-formal-full-seed-9405-r1` | `wp4-sensitivity-action-list-heavy-seed-9405-r1` | completed/completed | 60.000/60.000 | -12.000 | -10.000 | 133.513 |
| 9405 | sensitivity-individual-heavy | `wp3-formal-full-seed-9405-r1` | `wp4-sensitivity-individual-heavy-seed-9405-r1` | completed/completed | 60.000/60.000 | -13.000 | -8.000 | 37.234 |
| 9406 | baseline-noga | `wp3-formal-full-seed-9406-r1` | `wp4-baseline-noga-seed-9406-r1` | completed/completed | 60.000/60.000 | -9.000 | -11.000 | -29.232 |
| 9406 | baseline-random-mutation | `wp3-formal-full-seed-9406-r1` | `wp4-baseline-random-mutation-seed-9406-r1` | completed/completed | 60.000/60.000 | -12.000 | -11.000 | 16.917 |
| 9406 | sensitivity-adddelete-balanced | `wp3-formal-full-seed-9406-r1` | `wp4-sensitivity-adddelete-balanced-seed-9406-r1` | completed/completed | 60.000/60.000 | -15.000 | -13.000 | 15.820 |
| 9406 | sensitivity-adddelete-delete-heavy | `wp3-formal-full-seed-9406-r1` | `wp4-sensitivity-adddelete-delete-heavy-seed-9406-r1` | completed/completed | 60.000/60.000 | -14.000 | -11.000 | -11.865 |
| 9406 | sensitivity-crossover-light | `wp3-formal-full-seed-9406-r1` | `wp4-sensitivity-crossover-light-seed-9406-r1` | completed/completed | 60.000/60.000 | -16.000 | -16.000 | 98.389 |
| 9406 | sensitivity-crossover-heavy | `wp3-formal-full-seed-9406-r1` | `wp4-sensitivity-crossover-heavy-seed-9406-r1` | completed/completed | 60.000/60.000 | -13.000 | -13.000 | -26.915 |
| 9406 | sensitivity-action-list-heavy | `wp3-formal-full-seed-9406-r1` | `wp4-sensitivity-action-list-heavy-seed-9406-r1` | completed/completed | 60.000/60.000 | -13.000 | -14.000 | 89.936 |
| 9406 | sensitivity-individual-heavy | `wp3-formal-full-seed-9406-r1` | `wp4-sensitivity-individual-heavy-seed-9406-r1` | completed/completed | 60.000/60.000 | -13.000 | -12.000 | 45.651 |
| 9407 | baseline-noga | `wp3-formal-full-seed-9407-r1` | `wp4-baseline-noga-seed-9407-r1` | completed/completed | 60.000/60.000 | -6.000 | -8.000 | -104.822 |
| 9407 | baseline-random-mutation | `wp3-formal-full-seed-9407-r1` | `wp4-baseline-random-mutation-seed-9407-r1` | completed/completed | 60.000/60.000 | -7.000 | -7.000 | -50.345 |
| 9407 | sensitivity-adddelete-balanced | `wp3-formal-full-seed-9407-r1` | `wp4-sensitivity-adddelete-balanced-seed-9407-r4` | completed/failed | 60.000/50.000 | -6.000 | -6.000 | 883.973 |
| 9407 | sensitivity-adddelete-delete-heavy | `wp3-formal-full-seed-9407-r1` | `wp4-sensitivity-adddelete-delete-heavy-seed-9407-r1` | completed/completed | 60.000/60.000 | -5.000 | -8.000 | -53.291 |
| 9407 | sensitivity-crossover-light | `wp3-formal-full-seed-9407-r1` | `wp4-sensitivity-crossover-light-seed-9407-r1` | completed/completed | 60.000/60.000 | -4.000 | -6.000 | 57.170 |
| 9407 | sensitivity-crossover-heavy | `wp3-formal-full-seed-9407-r1` | `wp4-sensitivity-crossover-heavy-seed-9407-r1` | completed/completed | 60.000/60.000 | -3.000 | -4.000 | -85.426 |
| 9407 | sensitivity-action-list-heavy | `wp3-formal-full-seed-9407-r1` | `wp4-sensitivity-action-list-heavy-seed-9407-r1` | completed/completed | 60.000/60.000 | -6.000 | -6.000 | 27.371 |
| 9407 | sensitivity-individual-heavy | `wp3-formal-full-seed-9407-r1` | `wp4-sensitivity-individual-heavy-seed-9407-r1` | completed/completed | 60.000/60.000 | 2.000 | -1.000 | -8.865 |
| 9408 | baseline-noga | `wp3-formal-full-seed-9408-r1` | `wp4-baseline-noga-seed-9408-r1` | completed/completed | 60.000/60.000 | -2.000 | -4.000 | -66.263 |
| 9408 | baseline-random-mutation | `wp3-formal-full-seed-9408-r1` | `wp4-baseline-random-mutation-seed-9408-r1` | completed/completed | 60.000/60.000 | -3.000 | -6.000 | -19.280 |
| 9408 | sensitivity-adddelete-balanced | `wp3-formal-full-seed-9408-r1` | `wp4-sensitivity-adddelete-balanced-seed-9408-r1` | completed/completed | 60.000/60.000 | 0.000 | -2.000 | -9.278 |
| 9408 | sensitivity-adddelete-delete-heavy | `wp3-formal-full-seed-9408-r1` | `wp4-sensitivity-adddelete-delete-heavy-seed-9408-r1` | completed/completed | 60.000/60.000 | 0.000 | -3.000 | -41.496 |
| 9408 | sensitivity-crossover-light | `wp3-formal-full-seed-9408-r1` | `wp4-sensitivity-crossover-light-seed-9408-r1` | completed/completed | 60.000/60.000 | 0.000 | -4.000 | 98.395 |
| 9408 | sensitivity-crossover-heavy | `wp3-formal-full-seed-9408-r1` | `wp4-sensitivity-crossover-heavy-seed-9408-r1` | completed/completed | 60.000/60.000 | -2.000 | -5.000 | -51.523 |
| 9408 | sensitivity-action-list-heavy | `wp3-formal-full-seed-9408-r1` | `wp4-sensitivity-action-list-heavy-seed-9408-r1` | completed/completed | 60.000/60.000 | -1.000 | -4.000 | 51.939 |
| 9408 | sensitivity-individual-heavy | `wp3-formal-full-seed-9408-r1` | `wp4-sensitivity-individual-heavy-seed-9408-r1` | completed/completed | 60.000/60.000 | -2.000 | -4.000 | 26.050 |
| 9409 | baseline-noga | `wp3-formal-full-seed-9409-r1` | `wp4-baseline-noga-seed-9409-r1` | completed/completed | 60.000/60.000 | -4.000 | -1.000 | -76.603 |
| 9409 | baseline-random-mutation | `wp3-formal-full-seed-9409-r1` | `wp4-baseline-random-mutation-seed-9409-r1` | completed/completed | 60.000/60.000 | -6.000 | -2.000 | -24.439 |
| 9409 | sensitivity-adddelete-balanced | `wp3-formal-full-seed-9409-r1` | `wp4-sensitivity-adddelete-balanced-seed-9409-r1` | completed/completed | 60.000/60.000 | -5.000 | -2.000 | 21.401 |
| 9409 | sensitivity-adddelete-delete-heavy | `wp3-formal-full-seed-9409-r1` | `wp4-sensitivity-adddelete-delete-heavy-seed-9409-r1` | completed/completed | 60.000/60.000 | -3.000 | 0.000 | -35.202 |
| 9409 | sensitivity-crossover-light | `wp3-formal-full-seed-9409-r1` | `wp4-sensitivity-crossover-light-seed-9409-r1` | completed/completed | 60.000/60.000 | -5.000 | -4.000 | 77.247 |
| 9409 | sensitivity-crossover-heavy | `wp3-formal-full-seed-9409-r1` | `wp4-sensitivity-crossover-heavy-seed-9409-r1` | completed/completed | 60.000/60.000 | -4.000 | 0.000 | -54.289 |
| 9409 | sensitivity-action-list-heavy | `wp3-formal-full-seed-9409-r1` | `wp4-sensitivity-action-list-heavy-seed-9409-r1` | completed/completed | 60.000/60.000 | -4.000 | -2.000 | 69.324 |
| 9409 | sensitivity-individual-heavy | `wp3-formal-full-seed-9409-r1` | `wp4-sensitivity-individual-heavy-seed-9409-r1` | completed/completed | 60.000/60.000 | -5.000 | -3.000 | 35.812 |
| 9410 | baseline-noga | `wp3-formal-full-seed-9410-r1` | `wp4-baseline-noga-seed-9410-r1` | completed/completed | 60.000/60.000 | -2.000 | -5.000 | -81.905 |
| 9410 | baseline-random-mutation | `wp3-formal-full-seed-9410-r1` | `wp4-baseline-random-mutation-seed-9410-r1` | completed/completed | 60.000/60.000 | -4.000 | -7.000 | -21.744 |
| 9410 | sensitivity-adddelete-balanced | `wp3-formal-full-seed-9410-r1` | `wp4-sensitivity-adddelete-balanced-seed-9410-r1` | completed/completed | 60.000/60.000 | -3.000 | -5.000 | -8.619 |
| 9410 | sensitivity-adddelete-delete-heavy | `wp3-formal-full-seed-9410-r1` | `wp4-sensitivity-adddelete-delete-heavy-seed-9410-r1` | completed/completed | 60.000/60.000 | -2.000 | -3.000 | -46.323 |
| 9410 | sensitivity-crossover-light | `wp3-formal-full-seed-9410-r1` | `wp4-sensitivity-crossover-light-seed-9410-r1` | completed/completed | 60.000/60.000 | -2.000 | -3.000 | 53.293 |
| 9410 | sensitivity-crossover-heavy | `wp3-formal-full-seed-9410-r1` | `wp4-sensitivity-crossover-heavy-seed-9410-r1` | completed/completed | 60.000/60.000 | 8.000 | 2.000 | -82.725 |
| 9410 | sensitivity-action-list-heavy | `wp3-formal-full-seed-9410-r1` | `wp4-sensitivity-action-list-heavy-seed-9410-r4` | completed/failed | 60.000/50.000 | -3.000 | -5.000 | 903.409 |
| 9410 | sensitivity-individual-heavy | `wp3-formal-full-seed-9410-r1` | `wp4-sensitivity-individual-heavy-seed-9410-r1` | completed/completed | 60.000/60.000 | -3.000 | -4.000 | -7.403 |

Interpretation boundary: incomplete runs are excluded from aggregate
deltas rather than truncated or imputed. Probability-sensitivity rows
describe this controlled harness only and should not be generalized
as universal parameter optima.
