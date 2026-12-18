# WP4 Baseline and Sensitivity Analysis

This analysis compares WP4 baseline and probability-sensitivity runs
against the same-seed WP3 full DiffController runs under the standard
two-switch/four-host topology. Metrics are candidate differential-signal
and state-delta proxies, not confirmed vulnerability counts.

- Inclusion policy: `r1-wall-clock`
- Wall-clock budget: 2400.000 seconds
- Planned configuration/seed rows: 80

## Configuration aggregates

| Configuration | Completed pairs | Diff mean default/WP4 | Diff delta | State-signature mean default/WP4 | State-signature delta | Duration delta s |
|---|---:|---:|---:|---:|---:|---:|
| baseline-noga | 10/10 | 15.300/7.400 | -7.900 | 15.500/7.800 | -7.700 | -51.313 |
| baseline-random-mutation | 10/10 | 15.300/5.700 | -9.600 | 15.500/6.800 | -8.700 | -4.273 |
| sensitivity-action-list-heavy | 10/10 | 15.300/6.100 | -9.200 | 15.500/7.400 | -8.100 | 330.609 |
| sensitivity-adddelete-balanced | 10/10 | 15.300/5.700 | -9.600 | 15.500/7.400 | -8.100 | 206.247 |
| sensitivity-adddelete-delete-heavy | 10/10 | 15.300/6.800 | -8.500 | 15.500/7.700 | -7.800 | 75.268 |
| sensitivity-crossover-heavy | 10/10 | 15.300/8.300 | -7.000 | 15.500/9.000 | -6.500 | -35.145 |
| sensitivity-crossover-light | 10/10 | 15.300/6.200 | -9.100 | 15.500/6.900 | -8.600 | 182.598 |
| sensitivity-individual-heavy | 10/10 | 15.300/6.500 | -8.800 | 15.500/7.700 | -7.800 | 118.961 |

## Budget-normalized proxies

These normalized measures accompany the raw counts because a
wall-clock-budget-exhausted run may execute fewer than 60 cases.

| Configuration | Differential/case default/WP4 | Delta [95% CI] | State signatures/case default/WP4 | Delta [95% CI] | Differential/hour default/WP4 | Cost/strategy delta s |
|---|---:|---:|---:|---:|---:|---:|
| baseline-noga | 0.255/0.123 | -0.132 [-0.180, -0.087] | 0.258/0.130 | -0.128 [-0.158, -0.093] | 34.774/17.272 | -0.855 |
| baseline-random-mutation | 0.255/0.095 | -0.160 [-0.202, -0.117] | 0.258/0.113 | -0.145 [-0.178, -0.110] | 34.774/12.922 | -0.071 |
| sensitivity-action-list-heavy | 0.255/0.108 | -0.147 [-0.201, -0.088] | 0.258/0.131 | -0.127 [-0.167, -0.085] | 34.774/11.846 | 8.031 |
| sensitivity-adddelete-balanced | 0.255/0.099 | -0.156 [-0.211, -0.100] | 0.258/0.129 | -0.130 [-0.168, -0.091] | 34.774/11.696 | 5.118 |
| sensitivity-adddelete-delete-heavy | 0.255/0.115 | -0.140 [-0.197, -0.083] | 0.258/0.130 | -0.128 [-0.168, -0.085] | 34.774/15.129 | 2.095 |
| sensitivity-crossover-heavy | 0.255/0.138 | -0.117 [-0.177, -0.045] | 0.258/0.150 | -0.108 [-0.157, -0.058] | 34.774/19.206 | -0.586 |
| sensitivity-crossover-light | 0.255/0.106 | -0.149 [-0.207, -0.090] | 0.258/0.118 | -0.141 [-0.186, -0.098] | 34.774/12.618 | 3.883 |
| sensitivity-individual-heavy | 0.255/0.111 | -0.144 [-0.201, -0.083] | 0.258/0.131 | -0.128 [-0.173, -0.083] | 34.774/13.828 | 2.823 |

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
| sensitivity-action-list-heavy | 0.491/0.470 | -0.021 [-0.050, 0.011] | 10/10 | 89.200/275.100 | 185.900 [96.000, 295.000] |
| sensitivity-adddelete-balanced | 0.491/0.596 | 0.104 [0.049, 0.175] | 10/10 | 89.200/361.200 | 272.000 [195.800, 341.000] |
| sensitivity-adddelete-delete-heavy | 0.491/0.619 | 0.128 [0.095, 0.162] | 10/10 | 89.200/258.100 | 168.900 [94.600, 252.300] |
| sensitivity-crossover-heavy | 0.491/0.583 | 0.092 [0.044, 0.140] | 10/10 | 89.200/219.800 | 130.600 [67.800, 204.400] |
| sensitivity-crossover-light | 0.491/0.522 | 0.031 [0.003, 0.058] | 10/10 | 89.200/322.500 | 233.300 [159.000, 309.300] |
| sensitivity-individual-heavy | 0.491/0.616 | 0.125 [0.096, 0.156] | 10/10 | 89.200/262.000 | 172.800 [103.600, 245.200] |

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
| sensitivity-action-list-heavy | -9.200 [-12.500, -5.700] | 0.152 | -8.100 [-10.500, -5.600] | 0.152 | 330.609 [84.503, 590.102] | 0.152 |
| sensitivity-adddelete-balanced | -9.600 [-13.000, -6.100] | 0.164 | -8.100 [-10.400, -5.700] | 0.152 | 206.247 [19.822, 468.444] | 0.186 |
| sensitivity-adddelete-delete-heavy | -8.500 [-12.000, -5.000] | 0.164 | -7.800 [-10.200, -5.100] | 0.164 | 75.268 [-32.526, 271.093] | 1.000 |
| sensitivity-crossover-heavy | -7.000 [-10.600, -2.700] | 0.186 | -6.500 [-9.400, -3.500] | 0.180 | -35.145 [-55.813, -13.990] | 0.195 |
| sensitivity-crossover-light | -9.100 [-12.500, -5.600] | 0.164 | -8.600 [-11.200, -6.100] | 0.152 | 182.598 [83.468, 357.044] | 0.152 |
| sensitivity-individual-heavy | -8.800 [-12.300, -5.000] | 0.164 | -7.800 [-10.500, -5.100] | 0.152 | 118.961 [18.779, 304.524] | 0.186 |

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
| 9403 | sensitivity-adddelete-delete-heavy | `wp3-formal-full-seed-9403-r1` | `wp4-sensitivity-adddelete-delete-heavy-seed-9403-r1` | completed/launcher_timeout_at_wall_clock_envelope | 60.000/50.000 | -14.000 | -10.000 | 931.864 |
| 9403 | sensitivity-crossover-light | `wp3-formal-full-seed-9403-r1` | `wp4-sensitivity-crossover-light-seed-9403-r1` | completed/launcher_timeout_at_wall_clock_envelope | 60.000/50.000 | -11.000 | -8.000 | 931.749 |
| 9403 | sensitivity-crossover-heavy | `wp3-formal-full-seed-9403-r1` | `wp4-sensitivity-crossover-heavy-seed-9403-r1` | completed/completed | 60.000/60.000 | -8.000 | -5.000 | -22.017 |
| 9403 | sensitivity-action-list-heavy | `wp3-formal-full-seed-9403-r1` | `wp4-sensitivity-action-list-heavy-seed-9403-r1` | completed/launcher_timeout_at_wall_clock_envelope | 60.000/50.000 | -15.000 | -10.000 | 931.834 |
| 9403 | sensitivity-individual-heavy | `wp3-formal-full-seed-9403-r1` | `wp4-sensitivity-individual-heavy-seed-9403-r1` | completed/launcher_timeout_at_wall_clock_envelope | 60.000/50.000 | -11.000 | -9.000 | 931.720 |
| 9404 | baseline-noga | `wp3-formal-full-seed-9404-r1` | `wp4-baseline-noga-seed-9404-r1` | completed/completed | 60.000/60.000 | -16.000 | -11.000 | -13.461 |
| 9404 | baseline-random-mutation | `wp3-formal-full-seed-9404-r1` | `wp4-baseline-random-mutation-seed-9404-r1` | completed/completed | 60.000/60.000 | -14.000 | -11.000 | 18.187 |
| 9404 | sensitivity-adddelete-balanced | `wp3-formal-full-seed-9404-r1` | `wp4-sensitivity-adddelete-balanced-seed-9404-r1` | completed/launcher_timeout_at_wall_clock_envelope | 60.000/50.000 | -16.000 | -11.000 | 961.787 |
| 9404 | sensitivity-adddelete-delete-heavy | `wp3-formal-full-seed-9404-r1` | `wp4-sensitivity-adddelete-delete-heavy-seed-9404-r1` | completed/completed | 60.000/60.000 | -16.000 | -13.000 | 24.804 |
| 9404 | sensitivity-crossover-light | `wp3-formal-full-seed-9404-r1` | `wp4-sensitivity-crossover-light-seed-9404-r1` | completed/completed | 60.000/60.000 | -16.000 | -13.000 | 150.370 |
| 9404 | sensitivity-crossover-heavy | `wp3-formal-full-seed-9404-r1` | `wp4-sensitivity-crossover-heavy-seed-9404-r1` | completed/completed | 60.000/60.000 | -13.000 | -10.000 | 3.759 |
| 9404 | sensitivity-action-list-heavy | `wp3-formal-full-seed-9404-r1` | `wp4-sensitivity-action-list-heavy-seed-9404-r1` | completed/launcher_timeout_at_wall_clock_envelope | 60.000/50.000 | -17.000 | -13.000 | 961.784 |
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
| 9407 | sensitivity-adddelete-balanced | `wp3-formal-full-seed-9407-r1` | `wp4-sensitivity-adddelete-balanced-seed-9407-r1` | completed/launcher_timeout_at_wall_clock_envelope | 60.000/50.000 | -6.000 | -7.000 | 883.938 |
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
| 9410 | sensitivity-action-list-heavy | `wp3-formal-full-seed-9410-r1` | `wp4-sensitivity-action-list-heavy-seed-9410-r1` | completed/launcher_timeout_at_wall_clock_envelope | 60.000/50.000 | -1.000 | -3.000 | 903.411 |
| 9410 | sensitivity-individual-heavy | `wp3-formal-full-seed-9410-r1` | `wp4-sensitivity-individual-heavy-seed-9410-r1` | completed/completed | 60.000/60.000 | -3.000 | -4.000 | -7.403 |

Interpretation boundary: incomplete runs are excluded from aggregate
deltas rather than truncated or imputed. Probability-sensitivity rows
describe this controlled harness only and should not be generalized
as universal parameter optima.
